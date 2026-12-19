"""
Phase 3: Ambulance Response Times, Current Coverage & Nearest-Hospital Access
Project: StreetSafe (NH-19 Agra-Kanpur Corridor, UP)

What this script does (in plain language):
1. Computes estimated road travel time from every current NHAI toll-plaza base
   to every ~1 km hotspot cell.
   METHOD NOTE (Approximation clearly labelled per Hard Rule 3):
   Because downloading a full 300-km multi-district OSMnx road graph is heavy
   and fragile during live demos, we use the standard documented approximation:
     road_distance_km = haversine_km * 1.3  (circuity / detour factor)
     travel_time_min  = (road_distance_km / speed_kmh) * 60
   Baseline speed = 40 km/h (conservative urban/highway mix), with a sensitivity
   check at 50 km/h (faster 6-lane NH-19 highway cruising speed).
2. Measures CURRENT coverage of the 4 NHAI toll-plaza bases at target response
   times of 15, 20, and 30 minutes (both Day and Night time bands, and both
   % of severity covered and % of hotspots covered).
3. Computes the distance and estimated travel time from every hotspot cell to:
   - Its nearest mapped hospital/facility (from all 576 cleaned facilities), AND
   - Its nearest OFFICIALLY VERIFIED Trauma Centre (from the 6 verified centres),
     exposing the Golden-Hour trauma-care gap in Auraiya!
"""

import os
import math
import pandas as pd
import numpy as np

DATA_DIR = "data"
P1_DIR = os.path.join("outputs", "phase1")
P2_DIR = os.path.join("outputs", "phase2")
OUT_DIR = os.path.join("outputs", "phase3")
os.makedirs(OUT_DIR, exist_ok=True)

DETOUR_FACTOR = 1.3
BASELINE_SPEED_KMH = 40.0
HIGHWAY_SPEED_KMH = 50.0
TARGETS_MIN = [15, 20, 30]


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle straight-line distance in kilometers between two GPS points."""
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * R * math.asin(math.sqrt(a))


def est_travel_min(lat1, lon1, lat2, lon2, speed_kmh=BASELINE_SPEED_KMH):
    """Approximation: straight-line * 1.3 detour factor / speed_kmh * 60."""
    road_km = haversine_km(lat1, lon1, lat2, lon2) * DETOUR_FACTOR
    return road_km, (road_km / speed_kmh) * 60.0


print("=" * 65)
print("PHASE 3: RESPONSE TIMES, CURRENT COVERAGE & HOSPITAL ACCESS")
print("Method: Straight-line x 1.3 detour / 40 km/h (approximation)")
print("=" * 65)

cells = pd.read_csv(os.path.join(P2_DIR, "hotspot_grid_cells.csv"))
bases = pd.read_csv(os.path.join(DATA_DIR, "ambulance_bases.csv"))
hospitals = pd.read_csv(os.path.join(P1_DIR, "hospitals_clean.csv"))
trauma = pd.read_csv(os.path.join(DATA_DIR, "official_trauma_centres_verified.csv"))
time_bands = pd.read_csv(os.path.join(P1_DIR, "time_band_weights.csv"))

# ------------------------------------------------------------------
# 1. BASE-TO-HOTSPOT TRAVEL TIME MATRIX
# ------------------------------------------------------------------
pair_rows = []
for _, c in cells.iterrows():
    best_time_40 = float("inf")
    best_time_50 = float("inf")
    best_road_km = float("inf")
    best_base = ""
    for _, b in bases.iterrows():
        r_km, t_40 = est_travel_min(b["lat"], b["lon"], c["cell_lat"], c["cell_lon"], BASELINE_SPEED_KMH)
        _, t_50 = est_travel_min(b["lat"], b["lon"], c["cell_lat"], c["cell_lon"], HIGHWAY_SPEED_KMH)
        pair_rows.append({
            "cell_id": c["cell_id"],
            "district": c["district"],
            "locations": c["locations"],
            "base_name": b["name"],
            "approx_road_km": round(r_km, 2),
            "approx_time_min_40kmh": round(t_40, 2),
            "approx_time_min_50kmh": round(t_50, 2),
            "method_note": "straight_line_x1.3_approx",
        })
        if t_40 < best_time_40:
            best_time_40 = t_40
            best_time_50 = t_50
            best_road_km = r_km
            best_base = b["name"]

    cells.loc[cells["cell_id"] == c["cell_id"], "nearest_base"] = best_base
    cells.loc[cells["cell_id"] == c["cell_id"], "nearest_base_road_km"] = round(best_road_km, 2)
    cells.loc[cells["cell_id"] == c["cell_id"], "nearest_base_min_40kmh"] = round(best_time_40, 2)
    cells.loc[cells["cell_id"] == c["cell_id"], "nearest_base_min_50kmh"] = round(best_time_50, 2)

pd.DataFrame(pair_rows).to_csv(os.path.join(OUT_DIR, "base_to_hotspot_times.csv"), index=False)

# ------------------------------------------------------------------
# 2. CURRENT COVERAGE SUMMARY (15, 20, 30 MIN | DAY & NIGHT | 40 & 50 KM/H)
# ------------------------------------------------------------------
total_sev = cells["severity_fatal_only"].sum()
total_killed = cells["killed"].sum()
total_cells = len(cells)

day_share = time_bands.loc[time_bands["time_band"] == "Day (05:00-20:00)", "up_share_pct"].iloc[0] / 100.0
night_share = time_bands.loc[time_bands["time_band"] == "Night (20:00-05:00)", "up_share_pct"].iloc[0] / 100.0

cov_rows = []
for speed_label, col in [("40 km/h (baseline approx)", "nearest_base_min_40kmh"),
                         ("50 km/h (highway sensitivity)", "nearest_base_min_50kmh")]:
    for tgt in TARGETS_MIN:
        covered = cells[cells[col] <= tgt]
        sev_cov_pct = 100.0 * covered["severity_fatal_only"].sum() / total_sev
        cell_cov_pct = 100.0 * len(covered) / total_cells
        killed_cov = int(covered["killed"].sum())
        cov_rows.append({
            "speed_assumption": speed_label,
            "target_min": tgt,
            "cells_covered": len(covered),
            "total_cells": total_cells,
            "cells_covered_pct": round(cell_cov_pct, 2),
            "killed_covered": killed_cov,
            "total_killed": int(total_killed),
            "severity_covered_pct": round(sev_cov_pct, 2),
            "day_weighted_sev_covered": round(covered["severity_fatal_only"].sum() * day_share, 1),
            "night_weighted_sev_covered": round(covered["severity_fatal_only"].sum() * night_share, 1),
        })

cov_df = pd.DataFrame(cov_rows)
cov_df.to_csv(os.path.join(OUT_DIR, "current_coverage_summary.csv"), index=False)

# ------------------------------------------------------------------
# 3. NEAREST HOSPITAL & NEAREST OFFICIAL TRAUMA CENTRE PER HOTSPOT
# ------------------------------------------------------------------
hosp_access = []
for _, c in cells.iterrows():
    # Nearest among all 576 mapped hospitals/facilities
    best_h_km = float("inf")
    best_h_name = ""
    best_h_type = ""
    for _, h in hospitals.iterrows():
        d_km = haversine_km(c["cell_lat"], c["cell_lon"], h["lat"], h["lon"]) * DETOUR_FACTOR
        if d_km < best_h_km:
            best_h_km = d_km
            best_h_name = h["name"]
            best_h_type = h["facility_type"]

    # Nearest among 6 officially verified Trauma Centres
    best_t_km = float("inf")
    best_t_name = ""
    best_t_lvl = ""
    for _, t in trauma.iterrows():
        d_km = haversine_km(c["cell_lat"], c["cell_lon"], t["lat"], t["lon"]) * DETOUR_FACTOR
        if d_km < best_t_km:
            best_t_km = d_km
            best_t_name = t["facility_name"]
            best_t_lvl = t["trauma_level"] if pd.notna(t["trauma_level"]) else "Unspecified"

    hosp_access.append({
        "severity_rank": int(c["severity_rank"]),
        "cell_id": c["cell_id"],
        "district": c["district"],
        "locations": c["locations"],
        "killed": int(c["killed"]),
        "nearest_base": c["nearest_base"],
        "nearest_base_min_40kmh": c["nearest_base_min_40kmh"],
        "nearest_any_facility": best_h_name,
        "nearest_any_type": best_h_type,
        "nearest_any_road_km": round(best_h_km, 2),
        "nearest_trauma_centre": best_t_name,
        "nearest_trauma_level": best_t_lvl,
        "nearest_trauma_road_km": round(best_t_km, 2),
        "nearest_trauma_min_40kmh": round((best_t_km / BASELINE_SPEED_KMH) * 60.0, 1),
        "total_golden_hour_min_40kmh": round(c["nearest_base_min_40kmh"] + (best_t_km / BASELINE_SPEED_KMH) * 60.0, 1),
    })

hosp_access_df = pd.DataFrame(hosp_access).sort_values("severity_rank")
hosp_access_df.to_csv(os.path.join(OUT_DIR, "hotspot_nearest_hospitals.csv"), index=False)

print("\n[1] Current Coverage of 4 NHAI Toll-Plaza Bases:")
print(cov_df[["speed_assumption", "target_min", "cells_covered", "total_cells", "killed_covered", "severity_covered_pct"]].to_string(index=False))

print("\n[2] Top 8 Deadliest Hotspot Cells — Base Response vs. Nearest Official Trauma Centre (40 km/h approx):")
print(hosp_access_df.head(8)[[
    "severity_rank", "district", "locations", "killed",
    "nearest_base_min_40kmh", "nearest_trauma_road_km", "nearest_trauma_min_40kmh", "total_golden_hour_min_40kmh"
]].to_string(index=False))

worst_gh = hosp_access_df[hosp_access_df["total_golden_hour_min_40kmh"] > 60.0]
print(f"\n[3] Cells where Dispatch + Trauma-Transport exceeds 60 min (Golden Hour): {len(worst_gh)} of {len(hosp_access_df)} cells ({int(worst_gh['killed'].sum())}/{int(total_killed)} deaths = {100*worst_gh['killed'].sum()/total_killed:.1f}%)!")
