"""
Phase 5: Temporal Back-Test (Out-of-Sample Evaluation)
Project: StreetSafe (NH-19 Agra-Kanpur Corridor, UP)

What this script does (in plain language):
To prove our placement strategy actually works on FUTURE crashes (not just
memorising past data), we split the 3 yearly columns (2011, 2012, 2013) in time:
  - Split A (prompt's exact rule — all years except last 2):
      Train on 2011 -> Test on 2012-2013
  - Split B (2-year train -> 1-year test):
      Train on 2011-2012 -> Test on 2013

For EACH split and target time (15, 20, 30 min at 40 km/h approx), we compare
THREE strategies using the exact same fleet size (k = 4):
  (a) Current 4 NHAI toll-plaza bases
  (b) Severity-optimised stations (built ONLY on train years' fatalities)
  (c) Count-only stations (built ONLY on train years' active site counts)

Every number is reported honestly — including ties or cases where a method
only slightly helps. Results are saved to outputs/phase5/results.csv.
"""

import os
import math
import pandas as pd
import numpy as np

DATA_DIR = "data"
P1_DIR = os.path.join("outputs", "phase1")
P2_DIR = os.path.join("outputs", "phase2")
OUT_DIR = os.path.join("outputs", "phase5")
os.makedirs(OUT_DIR, exist_ok=True)

DETOUR_FACTOR = 1.3
SPEED_KMH = 40.0
TARGETS_MIN = [15, 20, 30]
K = 4


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * R * math.asin(math.sqrt(a))


def travel_min(lat1, lon1, lat2, lon2):
    return (haversine_km(lat1, lon1, lat2, lon2) * DETOUR_FACTOR / SPEED_KMH) * 60.0


def greedy_select(cands_df, train_cells, weight_col, k, target_min):
    n = len(train_cells)
    w = train_cells[weight_col].values.astype(float)
    lats = train_cells["cell_lat"].values
    lons = train_cells["cell_lon"].values
    cov_sets = []
    for _, cand in cands_df.iterrows():
        s = {j for j in range(n) if travel_min(cand["lat"], cand["lon"], lats[j], lons[j]) <= target_min}
        cov_sets.append(s)
    covered = set()
    chosen_idx = []
    for _ in range(k):
        best_i, best_gain = None, -1.0
        for i in range(len(cands_df)):
            if i in chosen_idx:
                continue
            gain = sum(w[j] for j in (cov_sets[i] - covered))
            if gain > best_gain:
                best_gain = gain
                best_i = i
        if best_i is None or best_gain <= 0:
            break
        chosen_idx.append(best_i)
        covered |= cov_sets[best_i]
    return cands_df.iloc[chosen_idx].copy()


def eval_on_test(stations_df, test_cells, test_killed_col, target_min):
    tot = test_cells[test_killed_col].sum()
    cov_killed = 0.0
    cov_cells = 0
    for _, c in test_cells.iterrows():
        if c[test_killed_col] <= 0:
            continue
        for _, s in stations_df.iterrows():
            if travel_min(s["lat"], s["lon"], c["cell_lat"], c["cell_lon"]) <= target_min:
                cov_killed += c[test_killed_col]
                cov_cells += 1
                break
    return int(cov_killed), int(tot), round(100.0 * cov_killed / tot, 2), cov_cells


print("=" * 65)
print("PHASE 5: OUT-OF-SAMPLE TEMPORAL BACK-TEST (k = 4)")
print("=" * 65)

cells = pd.read_csv(os.path.join(P2_DIR, "hotspot_grid_cells.csv"))
bases = pd.read_csv(os.path.join(DATA_DIR, "ambulance_bases.csv"))
hospitals = pd.read_csv(os.path.join(P1_DIR, "hospitals_clean.csv"))

# Build candidate pool (same rules as Phase 4, using only fixed infrastructure + train-active cells)
base_cands = []
for _, r in bases.iterrows():
    base_cands.append({"name": r["name"], "lat": float(r["lat"]), "lon": float(r["lon"])})
govt_mask = (
    (hospitals["official_trauma_verified"] == "yes")
    | (hospitals["facility_type"].isin(["Trauma Centre", "CHC", "PHC / CHC"]))
) & (hospitals["dist_to_nh19_km"] <= 15.0)
for _, r in hospitals[govt_mask].iterrows():
    base_cands.append({"name": r["name"], "lat": float(r["lat"]), "lon": float(r["lon"])})

# Prepare train/test columns on the 20 grid cells
cells["trainA_killed"] = cells["killed_2011"]
cells["trainA_count"] = (cells["killed_2011"] > 0).astype(int)
cells["testA_killed"] = cells["killed_2012"] + cells["killed_2013"]

cells["trainB_killed"] = cells["killed_2011"] + cells["killed_2012"]
cells["trainB_count"] = (cells["killed_2011"] > 0).astype(int) + (cells["killed_2012"] > 0).astype(int)
cells["testB_killed"] = cells["killed_2013"]

SPLITS = [
    ("Split A: Train 2011 -> Test 2012-2013", "trainA_killed", "trainA_count", "testA_killed"),
    ("Split B: Train 2011-2012 -> Test 2013", "trainB_killed", "trainB_count", "testB_killed"),
]

rows = []
for split_name, tr_k, tr_c, te_k in SPLITS:
    train_active = cells[cells[tr_k] > 0].reset_index(drop=True)
    # Candidate pool uses ONLY train-active hotspot centres + fixed bases/hospitals (zero data leakage!)
    cands_list = list(base_cands)
    for _, r in train_active.iterrows():
        cands_list.append({"name": f"Hotspot: {r['locations']}", "lat": float(r["cell_lat"]), "lon": float(r["cell_lon"])})
    cands_df = pd.DataFrame(cands_list)

    test_active = cells[cells[te_k] > 0].reset_index(drop=True)

    for tgt in TARGETS_MIN:
        sev_stations = greedy_select(cands_df, train_active, tr_k, K, tgt)
        cnt_stations = greedy_select(cands_df, train_active, tr_c, K, tgt)

        for strat_label, st_df in [
            ("Current 4 NHAI Toll Bases", bases),
            ("Severity-Optimised (k=4, train only)", sev_stations),
            ("Count-Only Optimised (k=4, train only)", cnt_stations),
        ]:
            ck, tk, pct, cc = eval_on_test(st_df, test_active, te_k, tgt)
            rows.append({
                "split": split_name,
                "target_min": tgt,
                "k_fleet": K,
                "strategy": strat_label,
                "test_killed_covered": ck,
                "test_killed_total": tk,
                "test_coverage_pct": pct,
                "test_cells_covered": cc,
                "test_cells_total": len(test_active),
                "stations": " | ".join(st_df["name"].tolist()),
            })

res_df = pd.DataFrame(rows)
res_df.to_csv(os.path.join(OUT_DIR, "results.csv"), index=False)

print("\n[1] Full Back-Test Results (k=4, 40 km/h approx, temporal hold-out on a pre-selected blackspot list):")
print(res_df[["split", "target_min", "strategy", "test_killed_covered", "test_killed_total", "test_coverage_pct"]].to_string(index=False))
