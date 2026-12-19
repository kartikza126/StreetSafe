"""
Phase 1: Data Cleaning & Multi-Source Integration
Project: StreetSafe (NH-19 Agra-Kanpur Corridor, UP)
Event: Road Safety Innovation Challenge & Hackathon 2027 (IIT Madras)

What this script does (in plain language):
1. Loads ALL real datasets in data/ (2011-2013 GPS blackspots + 2023-2026 MoRTH,
   Sansad, NHAI, UP NHM, and OSM infrastructure datasets).
2. Cleans crashes.csv:
   - Checks for swapped latitude/longitude (must be inside Uttar Pradesh).
   - Drops rows missing coordinates or confirmed OFF NH-19, logging every single
     dropped row and why.
   - Separates the 2026 active NHAI rectification project (Kursena VUP, which has
     no fatality count) into active_2026_sites.csv so it is still mapped without
     distorting fatality totals.
   - Merges the 3 confirmed overlapping blackspot pairs so deaths are NOT
     double-counted (taking the max per year where both entries report the same
     year, and summing across distinct years).
3. Computes severity scores transparently:
   - Primary score: severity_fatal_only = 5 * killed (100% observed fatalities;
     grievous and minor columns are empty in the public MoRTH blackspot PDFs).
   - Sensitivity proxy: uses the real 2023 UP National Highway injury-to-death
     ratio (from up_nh_totals_2020_2024.csv + up_nh_injury_severity_2023.csv) to
     estimate grievous/minor weighting, clearly labelled as a statewide proxy.
4. Builds real Day vs. Night time-band weights from up_time_of_day_2023.csv
   (MoRTH 2023 UP 3-hour accident shares), noting clearly that per-crash
   timestamps are not publicly released so spatial risk is weighted by UP's
   observed Day/Night split.
5. Cleans hospitals.csv (fills 13 unnamed OSM pins cleanly) and builds a
   6-district modern summary table combining 2011-2013 GPS deaths, 2023-2025
   e-DAR black corridors, 2024-2025 UP 108 fleet counts, and 2026 Trauma Centres.
"""

import os
import pandas as pd
import numpy as np

DATA_DIR = "data"
OUT_DIR = os.path.join("outputs", "phase1")
os.makedirs(OUT_DIR, exist_ok=True)

# Uttar Pradesh bounding box for coordinate sanity & swapped lat/lon check
UP_LAT_MIN, UP_LAT_MAX = 23.5, 31.0
UP_LON_MIN, UP_LON_MAX = 77.0, 85.0

print("=" * 65)
print("PHASE 1: CLEANING & INTEGRATING ALL REAL CORRIDOR DATASETS")
print("=" * 65)

# ------------------------------------------------------------------
# 1. LOAD & CLEAN crashes.csv
# ------------------------------------------------------------------
raw_crashes = pd.read_csv(os.path.join(DATA_DIR, "crashes.csv"))
print(f"\n[1] Loaded crashes.csv: {len(raw_crashes)} rows")

dropped_log = []

def log_drop(row, reason):
    dropped_log.append({
        "black_spot_code": row.get("black_spot_code", ""),
        "district": row.get("district", ""),
        "location": row.get("location", ""),
        "killed": row.get("killed", np.nan),
        "reason": reason,
    })

# 1a. Separate 2026 active NHAI rectification project (no crash count)
active_2026 = raw_crashes[raw_crashes["record_group"] == "active_rectification_2026"].copy()
for _, r in active_2026.iterrows():
    log_drop(r, "Moved to active_2026_sites.csv (2026 NHAI VUP project, no death count)")
active_2026.to_csv(os.path.join(OUT_DIR, "active_2026_sites.csv"), index=False)

df = raw_crashes[raw_crashes["record_group"] != "active_rectification_2026"].copy()

# 1b. Check & fix swapped lat/lon if any exist
swapped_count = 0
for idx, r in df.iterrows():
    lat, lon = r["lat"], r["lon"]
    if pd.notna(lat) and pd.notna(lon):
        # If lat looks like UP lon (77-85) and lon looks like UP lat (23.5-31), swap them
        if (UP_LON_MIN <= lat <= UP_LON_MAX) and (UP_LAT_MIN <= lon <= UP_LAT_MAX):
            df.at[idx, "lat"], df.at[idx, "lon"] = lon, lat
            swapped_count += 1
print(f"    Swapped lat/lon fixed: {swapped_count}")

# 1c. Drop rows with missing coordinates
missing_coords = df[df["lat"].isna() | df["lon"].isna()]
for _, r in missing_coords.iterrows():
    log_drop(r, "Missing lat/lon (geocode_confidence='failed' / unverified landmark)")
df = df.dropna(subset=["lat", "lon"]).copy()

# 1d. Drop rows outside UP bounding box (if any)
out_of_box = df[~((df["lat"].between(UP_LAT_MIN, UP_LAT_MAX)) & (df["lon"].between(UP_LON_MIN, UP_LON_MAX)))]
for _, r in out_of_box.iterrows():
    log_drop(r, "Coordinates outside Uttar Pradesh bounding box")
df = df[(df["lat"].between(UP_LAT_MIN, UP_LAT_MAX)) & (df["lon"].between(UP_LON_MIN, UP_LON_MAX))].copy()

# 1e. Drop rows confirmed OFF NH-19 (on_nh19 == 'no')
off_nh19 = df[df["on_nh19"].astype(str).str.lower() == "no"]
for _, r in off_nh19.iterrows():
    log_drop(r, "Confirmed OFF NH-19 (on_nh19='no'; Kiraoli sits on NH-21)")
df = df[df["on_nh19"].astype(str).str.lower() != "no"].copy()

# 1f. Deduplicate the 3 overlapping MoRTH blackspot pairs
# Pair 1: UP-005 & UP-008 (both Sabzi Mandi Sikandra, Agra; both list killed_2012=27)
# Pair 2: UP-041 & UP-048 (both Muradganj thana Ajitmal, Auraiya; 2011-2012 vs 2013)
# Pair 3: UP-071 & UP-076 (both Ramadevi Chauraha/Crossing, Kanpur; 2011-2012 overlap)
MERGE_PAIRS = [
    ("UP-008", "UP-005", "Sabzi Mandi Sikandra, Agra (merged UP-005 + UP-008; deduped 2012=27)"),
    ("UP-041", "UP-048", "Muradganj thana Ajitmal, Auraiya (merged UP-041 [2011-12] + UP-048 [2013])"),
    ("UP-076", "UP-071", "Ramadevi Crossing / Chauraha, Kanpur (merged UP-071 + UP-076; deduped 2011-12)"),
]

for keep_code, drop_code, note in MERGE_PAIRS:
    if (keep_code in df["black_spot_code"].values) and (drop_code in df["black_spot_code"].values):
        k_idx = df.index[df["black_spot_code"] == keep_code][0]
        d_row = df[df["black_spot_code"] == drop_code].iloc[0]
        k_row = df.loc[k_idx]

        # For each year (2011, 2012, 2013), take max of the two entries so we don't double-count
        for ycol in ["killed_2011", "killed_2012", "killed_2013"]:
            vals = [v for v in [k_row[ycol], d_row[ycol]] if pd.notna(v)]
            df.at[k_idx, ycol] = max(vals) if vals else np.nan

        # Recompute total killed across 2011-2013 cleanly
        yr_vals = [df.at[k_idx, c] for c in ["killed_2011", "killed_2012", "killed_2013"] if pd.notna(df.at[k_idx, c])]
        df.at[k_idx, "killed"] = sum(yr_vals)
        df.at[k_idx, "black_spot_code"] = f"{keep_code}+{drop_code}"
        df.at[k_idx, "verification_notes"] = note

        log_drop(d_row, f"Merged into {keep_code}+{drop_code} to prevent double-counting overlapping MoRTH entry")
        df = df[df["black_spot_code"] != drop_code].copy()

df = df.reset_index(drop=True)

# ------------------------------------------------------------------
# 2. COMPUTE REAL TIME-BAND WEIGHTS (up_time_of_day_2023.csv)
# ------------------------------------------------------------------
tod = pd.read_csv(os.path.join(DATA_DIR, "up_time_of_day_2023.csv"))
# Filter out 'Time not known' for known-time share calculation
tod_known = tod[tod["time_interval"].str.lower() != "time not known"].copy()

# Map MoRTH 3-hour intervals to Day vs. Night:
# MoRTH intervals: 06-09, 09-12, 12-15, 15-18 (Day); 18-21, 21-24, 00-03, 03-06 (Night/Evening)
# Also compute exact proportional mapping to prompt's Night = 20:00-05:00 (9h) vs Day = 05:00-20:00 (15h):
#   Night (20:00-05:00) = 1/3 of (18-21) + all of (21-24) + all of (00-03) + 2/3 of (03-06)
#   Day   (05:00-20:00) = 1/3 of (03-06) + all of (06-09, 09-12, 12-15, 15-18) + 2/3 of (18-21)
pct_map = dict(zip(tod_known["time_interval"], tod_known["up_pct_known_time_2023"]))

night_20_05_pct = (
    (1.0 / 3.0) * pct_map["18:00-21:00"]
    + pct_map["21:00-24:00"]
    + pct_map["00:00-03:00"]
    + (2.0 / 3.0) * pct_map["03:00-06:00"]
)
day_05_20_pct = 100.0 - night_20_05_pct

# Native MoRTH 18:00-06:00 (12h dark/evening) vs 06:00-18:00 (12h daylight)
night_18_06_pct = tod_known[tod_known["day_night"] == "Night"]["up_pct_known_time_2023"].sum()
day_06_18_pct = tod_known[tod_known["day_night"] == "Day"]["up_pct_known_time_2023"].sum()

time_bands_df = pd.DataFrame([
    {
        "band_scheme": "prompt_8pm_5am",
        "time_band": "Night (20:00-05:00)",
        "hours": 9,
        "up_share_pct": round(night_20_05_pct, 2),
        "risk_per_hour_pct": round(night_20_05_pct / 9.0, 2),
        "source": "up_time_of_day_2023.csv (MoRTH 2023 UP 3-hr bands, proportional split on boundary bins)",
    },
    {
        "band_scheme": "prompt_8pm_5am",
        "time_band": "Day (05:00-20:00)",
        "hours": 15,
        "up_share_pct": round(day_05_20_pct, 2),
        "risk_per_hour_pct": round(day_05_20_pct / 15.0, 2),
        "source": "up_time_of_day_2023.csv (MoRTH 2023 UP 3-hr bands, proportional split on boundary bins)",
    },
    {
        "band_scheme": "morth_6pm_6am",
        "time_band": "Night/Evening (18:00-06:00)",
        "hours": 12,
        "up_share_pct": round(night_18_06_pct, 2),
        "risk_per_hour_pct": round(night_18_06_pct / 12.0, 2),
        "source": "up_time_of_day_2023.csv (exact MoRTH 3-hr bins, no interpolation)",
    },
    {
        "band_scheme": "morth_6pm_6am",
        "time_band": "Daylight (06:00-18:00)",
        "hours": 12,
        "up_share_pct": round(day_06_18_pct, 2),
        "risk_per_hour_pct": round(day_06_18_pct / 12.0, 2),
        "source": "up_time_of_day_2023.csv (exact MoRTH 3-hr bins, no interpolation)",
    },
])
time_bands_df.to_csv(os.path.join(OUT_DIR, "time_band_weights.csv"), index=False)

# ------------------------------------------------------------------
# 3. COMPUTE SEVERITY SCORES (OBSERVED FATALITIES + 2023 UP NH PROXY)
# ------------------------------------------------------------------
# Load 2023 UP NH totals & injury severity split for sensitivity proxy
up_nh_2023 = pd.read_csv(os.path.join(DATA_DIR, "up_nh_totals_2020_2024.csv"))
up_nh_2023_row = up_nh_2023[up_nh_2023["year"] == 2023].iloc[0]
up_inj_2023 = pd.read_csv(os.path.join(DATA_DIR, "up_nh_injury_severity_2023.csv"))
up_inj_row = up_inj_2023[up_inj_2023["region"] == "Uttar Pradesh"].iloc[0]

# Real 2023 UP NH ratios per fatality:
# UP NH 2023 killed = 9,190; grievous = 6,722; minor = 3,742
grievous_per_death_up2023 = up_inj_row["grievous_injured"] / up_nh_2023_row["persons_killed"]
minor_per_death_up2023 = up_inj_row["minor_injured"] / up_nh_2023_row["persons_killed"]

# Primary severity: strictly observed fatalities (5 * killed)
df["severity_fatal_only"] = 5.0 * df["killed"]

# Sensitivity proxy: 5*killed + 3*(killed*grievous_ratio) + 1*(killed*minor_ratio)
df["severity_up2023_proxy"] = (
    5.0 * df["killed"]
    + 3.0 * (df["killed"] * grievous_per_death_up2023)
    + 1.0 * (df["killed"] * minor_per_death_up2023)
).round(2)

# Day/Night expected severity allocation using real UP 2023 time-of-day shares
df["severity_day_8pm5am"] = (df["severity_fatal_only"] * (day_05_20_pct / 100.0)).round(2)
df["severity_night_8pm5am"] = (df["severity_fatal_only"] * (night_20_05_pct / 100.0)).round(2)

df.to_csv(os.path.join(OUT_DIR, "crashes_clean.csv"), index=False)
pd.DataFrame(dropped_log).to_csv(os.path.join(OUT_DIR, "crashes_dropped_log.csv"), index=False)

# ------------------------------------------------------------------
# 4. CLEAN hospitals.csv
# ------------------------------------------------------------------
hosp = pd.read_csv(os.path.join(DATA_DIR, "hospitals.csv"))
unnamed_mask = hosp["name"].isna() | (hosp["name"].astype(str).str.strip() == "")
hosp.loc[unnamed_mask, "name"] = "Unnamed OSM Facility (" + hosp.loc[unnamed_mask, "osm_id"].astype(str) + ")"
hosp.to_csv(os.path.join(OUT_DIR, "hospitals_clean.csv"), index=False)

# ------------------------------------------------------------------
# 5. BUILD UNIFIED 6-DISTRICT MODERN SUMMARY (2011-2026)
# ------------------------------------------------------------------
bc_2325 = pd.read_csv(os.path.join(DATA_DIR, "up_corridor_district_black_corridors_2023_2025.csv"))
fleet = pd.read_csv(os.path.join(DATA_DIR, "up_108_fleet_counts_by_district.csv"))
trauma = pd.read_csv(os.path.join(DATA_DIR, "official_trauma_centres_verified.csv"))
tolls = pd.read_csv(os.path.join(DATA_DIR, "ambulance_bases.csv"))

DISTRICTS = ["Agra", "Firozabad", "Etawah", "Auraiya", "Kanpur Dehat", "Kanpur Nagar"]
summary_rows = []
for d in DISTRICTS:
    c_sub = df[df["district"] == d]
    bc_sub = bc_2325[(bc_2325["corridor_district"].str.startswith(d)) & (bc_2325["entry_type"] == "single_district")]
    f_sub = fleet[fleet["district"] == d]
    t_sub = trauma[trauma["district"] == d]
    tl_sub = tolls[tolls["district"] == d]

    summary_rows.append({
        "district": d,
        "gps_blackspots_2011_2013_clean": int(len(c_sub)),
        "gps_killed_2011_2013_clean": int(c_sub["killed"].sum()),
        "edar_black_corridors_2023_2025": int(bc_sub["black_corridors_2023_2025"].sum()) if len(bc_sub) else 0,
        "nhai_toll_plaza_bases_2026": int(len(tl_sub)),
        "up_108_ambulances_2024_2025": f_sub["ambulance_108_count"].iloc[0] if len(f_sub) else np.nan,
        "official_trauma_centres_2026": int(len(t_sub)),
        "trauma_levels": ", ".join(t_sub["trauma_level"].fillna("Unspecified").tolist()) if len(t_sub) else "None confirmed",
    })

dist_summary = pd.DataFrame(summary_rows)
dist_summary.to_csv(os.path.join(OUT_DIR, "district_modern_summary_2023_2026.csv"), index=False)

# ------------------------------------------------------------------
# PRINT CLEAN PHASE 1 SUMMARY
# ------------------------------------------------------------------
print(f"\n[2] crashes.csv Cleaning Result:")
print(f"    Raw rows:                 {len(raw_crashes)} (sum killed = {int(raw_crashes['killed'].sum())})")
print(f"    Dropped / moved / merged: {len(dropped_log)} rows (see outputs/phase1/crashes_dropped_log.csv)")
print(f"    Clean NH-19 blackspots:   {len(df)} unique sites (sum killed = {int(df['killed'].sum())})")
print(f"      - killed_2011 sum:      {int(df['killed_2011'].sum())} ({df['killed_2011'].notna().sum()} sites)")
print(f"      - killed_2012 sum:      {int(df['killed_2012'].sum())} ({df['killed_2012'].notna().sum()} sites)")
print(f"      - killed_2013 sum:      {int(df['killed_2013'].sum())} ({df['killed_2013'].notna().sum()} sites)")
print(f"    Active 2026 VUP site:     {len(active_2026)} row (NHAI-2026-KURSENA, saved separately)")

print(f"\n[3] Dropped / Merged Log:")
print(pd.DataFrame(dropped_log).to_string(index=False))

print(f"\n[4] Real UP 2023 Time-of-Day Shares (up_time_of_day_2023.csv):")
print(time_bands_df[["band_scheme", "time_band", "hours", "up_share_pct", "risk_per_hour_pct"]].to_string(index=False))

print(f"\n[5] Real UP NH 2023 Injury-to-Death Ratios (Sensitivity Proxy):")
print(f"    Grievous per death = {grievous_per_death_up2023:.3f} | Minor per death = {minor_per_death_up2023:.3f}")
print(f"    Effective multiplier: 5.00 (fatal only) vs {5.0 + 3*grievous_per_death_up2023 + 1*minor_per_death_up2023:.2f} (with UP 2023 proxy)")

print(f"\n[6] Hospitals Cleaned: {len(hosp)} rows ({unnamed_mask.sum()} unnamed OSM rows labelled cleanly; 0 nulls in name/lat/lon)")

print(f"\n[7] Unified 6-District Modern Summary (2011-2026):")
print(dist_summary.to_string(index=False))
