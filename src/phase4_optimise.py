"""
Phase 4: Greedy Maximum-Coverage Ambulance Optimisation & Sensitivity Analysis
Project: StreetSafe (NH-19 Agra-Kanpur Corridor, UP)

What this script does (in plain language):
1. Builds a realistic candidate list for stationing ambulances:
   - Existing 4 NHAI toll-plaza bases
   - Official verified Trauma Centres (6) & govt District Hospitals/CHCs near NH-19
   - All 20 ~1 km hotspot cell centres
2. Runs Greedy Maximum-Coverage Optimisation:
   At each step (1..k), pick the candidate site that covers the largest amount
   of UNCOVERED fatal severity within the target response time (default 20 min
   at 40 km/h straight-line x 1.3 approximation).
3. Evaluates k = 4 (same fleet size as current 4 NHAI toll plazas — pure
   relocation!), plus k = 5 and k = 6 (adding 1-2 units).
4. Runs full sensitivity checks (Hard Rule 3):
   - Target times: 15, 20, 30 min
   - Speeds: 40 km/h (baseline) vs 50 km/h (highway cruising)
   - Weights: Observed fatalities (5*killed) vs UP 2023 injury proxy vs Count-only
5. Saves an interactive before/after Folium map with 20-min coverage circles.
"""

import os
import math
import pandas as pd
import numpy as np
import folium

DATA_DIR = "data"
P1_DIR = os.path.join("outputs", "phase1")
P2_DIR = os.path.join("outputs", "phase2")
OUT_DIR = os.path.join("outputs", "phase4")
os.makedirs(OUT_DIR, exist_ok=True)

DETOUR_FACTOR = 1.3
BASELINE_SPEED_KMH = 40.0
TARGETS_MIN = [15, 20, 30]
K_VALUES = [4, 5, 6]


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * R * math.asin(math.sqrt(a))


def travel_min(lat1, lon1, lat2, lon2, speed_kmh=BASELINE_SPEED_KMH):
    return (haversine_km(lat1, lon1, lat2, lon2) * DETOUR_FACTOR / speed_kmh) * 60.0


def build_candidates(bases, hospitals, cells):
    """Combine existing bases, govt/trauma hospitals near NH-19, and hotspot centres."""
    cands = []
    for _, r in bases.iterrows():
        cands.append({
            "cand_id": f"BASE_{len(cands)+1}",
            "name": r["name"],
            "cand_type": "existing_toll_base",
            "district": r["district"],
            "lat": float(r["lat"]),
            "lon": float(r["lon"]),
        })
    # Include official trauma centres & govt CHC/PHC/DH within 15 km of NH-19
    govt_mask = (
        (hospitals["official_trauma_verified"] == "yes")
        | (hospitals["facility_type"].isin(["Trauma Centre", "CHC", "PHC / CHC"]))
    ) & (hospitals["dist_to_nh19_km"] <= 15.0)
    for _, r in hospitals[govt_mask].iterrows():
        cands.append({
            "cand_id": f"HOSP_{len(cands)+1}",
            "name": r["name"],
            "cand_type": "hospital_or_trauma",
            "district": str(r.get("addr_city_or_district", "")),
            "lat": float(r["lat"]),
            "lon": float(r["lon"]),
        })
    for _, r in cells.iterrows():
        cands.append({
            "cand_id": f"HOT_{r['cell_id']}",
            "name": f"Hotspot: {r['locations']} ({r['district']})",
            "cand_type": "hotspot_centre",
            "district": r["district"],
            "lat": float(r["cell_lat"]),
            "lon": float(r["cell_lon"]),
        })
    return pd.DataFrame(cands)


def greedy_max_coverage(cands_df, cells_df, weight_col, k, target_min, speed_kmh=BASELINE_SPEED_KMH):
    """
    Greedy Maximum-Coverage algorithm:
    At each step, choose the candidate that covers the most currently UNCOVERED
    weight within target_min minutes.
    """
    n_cells = len(cells_df)
    weights = cells_df[weight_col].values.astype(float)
    cell_lats = cells_df["cell_lat"].values
    cell_lons = cells_df["cell_lon"].values

    # Precompute coverage bitsets for every candidate
    cov_sets = []
    for _, cand in cands_df.iterrows():
        covered_idx = set()
        for j in range(n_cells):
            if travel_min(cand["lat"], cand["lon"], cell_lats[j], cell_lons[j], speed_kmh) <= target_min:
                covered_idx.add(j)
        cov_sets.append(covered_idx)

    covered = set()
    chosen = []
    for step in range(1, k + 1):
        best_i = None
        best_gain = -1.0
        for i in range(len(cands_df)):
            if any(c["idx"] == i for c in chosen):
                continue
            new_cells = cov_sets[i] - covered
            gain = sum(weights[j] for j in new_cells)
            if gain > best_gain:
                best_gain = gain
                best_i = i
        if best_i is None or best_gain <= 0:
            break
        newly = cov_sets[best_i] - covered
        covered |= newly
        row = cands_df.iloc[best_i]
        chosen.append({
            "idx": best_i,
            "step": step,
            "cand_id": row["cand_id"],
            "name": row["name"],
            "cand_type": row["cand_type"],
            "district": row["district"],
            "lat": row["lat"],
            "lon": row["lon"],
            "marginal_weight_added": round(best_gain, 2),
            "marginal_cells_added": len(newly),
            "cumulative_weight_pct": round(100.0 * sum(weights[j] for j in covered) / weights.sum(), 2),
        })
    return chosen, covered


def eval_station_set(stations_df, cells_df, weight_col, target_min, speed_kmh=BASELINE_SPEED_KMH):
    """Evaluate % of weight and # of cells covered by a given list of stations."""
    weights = cells_df[weight_col].values.astype(float)
    killed = cells_df["killed"].values.astype(float)
    covered = set()
    for j, c in cells_df.iterrows():
        for _, s in stations_df.iterrows():
            if travel_min(s["lat"], s["lon"], c["cell_lat"], c["cell_lon"], speed_kmh) <= target_min:
                covered.add(j)
                break
    cov_w = sum(weights[j] for j in covered)
    cov_k = sum(killed[j] for j in covered)
    return {
        "cells_covered": len(covered),
        "total_cells": len(cells_df),
        "killed_covered": int(cov_k),
        "total_killed": int(killed.sum()),
        "severity_covered_pct": round(100.0 * cov_w / weights.sum(), 2),
    }


print("=" * 65)
print("PHASE 4: GREEDY MAXIMUM-COVERAGE OPTIMISATION & SENSITIVITY")
print("=" * 65)

cells = pd.read_csv(os.path.join(P2_DIR, "hotspot_grid_cells.csv"))
bases = pd.read_csv(os.path.join(DATA_DIR, "ambulance_bases.csv"))
hospitals = pd.read_csv(os.path.join(P1_DIR, "hospitals_clean.csv"))
trauma = pd.read_csv(os.path.join(DATA_DIR, "official_trauma_centres_verified.csv"))
corridor = pd.read_csv(os.path.join(DATA_DIR, "nh19_corridor_geometry.csv"))
time_bands = pd.read_csv(os.path.join(P1_DIR, "time_band_weights.csv"))

cands = build_candidates(bases, hospitals, cells)
print(f"\n[1] Candidate pool built: {len(cands)} locations ({(cands['cand_type']=='existing_toll_base').sum()} existing bases, {(cands['cand_type']=='hospital_or_trauma').sum()} govt/trauma hospitals, {(cands['cand_type']=='hotspot_centre').sum()} hotspot centres)")

# Main recommendations for k = 4, 5, 6 at baseline 20 min / 40 km/h
rec_rows = []
before_after_rows = []

for k in K_VALUES:
    chosen, _ = greedy_max_coverage(cands, cells, "severity_fatal_only", k=k, target_min=20, speed_kmh=40.0)
    chosen_df = pd.DataFrame(chosen)
    for r in chosen:
        r_copy = dict(r)
        r_copy["k_fleet"] = k
        r_copy["target_min"] = 20
        r_copy["speed_kmh"] = 40.0
        rec_rows.append(r_copy)

    for tgt in TARGETS_MIN:
        curr_eval = eval_station_set(bases, cells, "severity_fatal_only", tgt, 40.0)
        opt_eval = eval_station_set(chosen_df, cells, "severity_fatal_only", tgt, 40.0)
        before_after_rows.append({
            "k_fleet": k,
            "target_min": tgt,
            "current_4bases_cov_pct": curr_eval["severity_covered_pct"],
            "current_4bases_killed": curr_eval["killed_covered"],
            "recommended_cov_pct": opt_eval["severity_covered_pct"],
            "recommended_killed": opt_eval["killed_covered"],
            "gain_pct_points": round(opt_eval["severity_covered_pct"] - curr_eval["severity_covered_pct"], 2),
            "extra_killed_covered": opt_eval["killed_covered"] - curr_eval["killed_covered"],
        })

rec_df = pd.DataFrame(rec_rows).drop(columns=["idx"])
rec_df.to_csv(os.path.join(OUT_DIR, "recommended_stations_k4_k5_k6.csv"), index=False)

ba_df = pd.DataFrame(before_after_rows)
ba_df.to_csv(os.path.join(OUT_DIR, "before_after_coverage.csv"), index=False)

# Sensitivity Analysis (k=4): target 15/20/30, speed 40/50, weights fatal vs UP2023 proxy vs count-only
sens_rows = []
for speed in [40.0, 50.0]:
    for tgt in TARGETS_MIN:
        for w_label, w_col in [
            ("Observed Fatalities (5*killed)", "severity_fatal_only"),
            ("UP 2023 Injury Proxy (7.83*killed)", "severity_up2023_proxy"),
            ("Count-Only (active_site_years)", "active_site_years"),
        ]:
            chosen, _ = greedy_max_coverage(cands, cells, w_col, k=4, target_min=tgt, speed_kmh=speed)
            chosen_df = pd.DataFrame(chosen)
            # Always evaluate on true fatal severity so we compare apples-to-apples!
            eval_sev = eval_station_set(chosen_df, cells, "severity_fatal_only", tgt, speed)
            curr_sev = eval_station_set(bases, cells, "severity_fatal_only", tgt, speed)
            sens_rows.append({
                "speed_kmh": speed,
                "target_min": tgt,
                "optimisation_objective": w_label,
                "current_4bases_sev_pct": curr_sev["severity_covered_pct"],
                "optimised_k4_sev_pct": eval_sev["severity_covered_pct"],
                "gain_pct_points": round(eval_sev["severity_covered_pct"] - curr_sev["severity_covered_pct"], 2),
                "stations_selected": " | ".join(chosen_df["name"].tolist()),
            })

sens_df = pd.DataFrame(sens_rows)
sens_df.to_csv(os.path.join(OUT_DIR, "sensitivity_analysis.csv"), index=False)

print("\n[2] Recommended Stations for k=4 (20-min target, 40 km/h approx):")
print(rec_df[rec_df["k_fleet"] == 4][["step", "district", "name", "marginal_cells_added", "cumulative_weight_pct"]].to_string(index=False))

print("\n[3] Before vs. After Coverage Summary (40 km/h baseline approx):")
print(ba_df.to_string(index=False))

print("\n[4] Sensitivity Analysis (k=4, evaluated on true fatal severity %):")
print(sens_df[["speed_kmh", "target_min", "optimisation_objective", "current_4bases_sev_pct", "optimised_k4_sev_pct", "gain_pct_points"]].to_string(index=False))

# ------------------------------------------------------------------
# BUILD INTERACTIVE BEFORE / AFTER FOLIUM MAP (k=4 at 20 min)
# ------------------------------------------------------------------
# 20 min at 40 km/h with 1.3 detour -> straight-line radius = (40 * 20/60) / 1.3 = 10.256 km
RADIUS_M_20MIN = ((BASELINE_SPEED_KMH * (20.0 / 60.0)) / DETOUR_FACTOR) * 1000.0

m = folium.Map(location=[cells["cell_lat"].mean(), cells["cell_lon"].mean()], zoom_start=8, tiles="OpenStreetMap")

# Corridor
fg_c = folium.FeatureGroup(name="NH-19 Corridor", show=True)
pts = sorted(corridor[["lat", "lon"]].iloc[::15].values.tolist(), key=lambda p: p[1])
folium.PolyLine(pts, color="#2563eb", weight=3, opacity=0.6).add_to(fg_c)
fg_c.add_to(m)

# Hotspots
fg_h = folium.FeatureGroup(name="Severity Hotspots (20 cells)", show=True)
for _, r in cells.iterrows():
    folium.CircleMarker(
        location=[r["cell_lat"], r["cell_lon"]],
        radius=5 + math.sqrt(r["killed"]) * 1.3,
        color="#dc2626", fill=True, fill_color="#dc2626", fill_opacity=0.75,
        tooltip=f"#{int(r['severity_rank'])} {r['locations']} ({r['district']}): {int(r['killed'])} killed",
    ).add_to(fg_h)
fg_h.add_to(m)

# Current 4 NHAI bases + 20-min circles
fg_curr = folium.FeatureGroup(name="Current 4 NHAI Bases (20-min reach)", show=True)
for _, b in bases.iterrows():
    folium.Circle(
        location=[b["lat"], b["lon"]], radius=RADIUS_M_20MIN,
        color="#64748b", fill=True, fill_opacity=0.12, weight=1.5, dash_array="5,5",
    ).add_to(fg_curr)
    folium.Marker(
        location=[b["lat"], b["lon"]],
        icon=folium.Icon(color="gray", icon="ambulance", prefix="fa"),
        tooltip=f"Current Base: {b['name']}",
    ).add_to(fg_curr)
fg_curr.add_to(m)

# Recommended k=4 bases + 20-min circles
rec4 = rec_df[rec_df["k_fleet"] == 4]
fg_opt = folium.FeatureGroup(name="Recommended k=4 Bases (20-min reach)", show=True)
for _, s in rec4.iterrows():
    folium.Circle(
        location=[s["lat"], s["lon"]], radius=RADIUS_M_20MIN,
        color="#16a34a", fill=True, fill_opacity=0.18, weight=2,
    ).add_to(fg_opt)
    folium.Marker(
        location=[s["lat"], s["lon"]],
        icon=folium.Icon(color="green", icon="star"),
        popup=f"<b>Recommended Station #{int(s['step'])}</b><br>{s['name']}<br>District: {s['district']}<br>Cumulative coverage: {s['cumulative_weight_pct']}%",
        tooltip=f"Recommended #{int(s['step'])}: {s['name']}",
    ).add_to(fg_opt)
fg_opt.add_to(m)

# Official Trauma Centres
fg_t = folium.FeatureGroup(name="Official Trauma Centres (6)", show=True)
for _, t in trauma.iterrows():
    folium.Marker(
        location=[t["lat"], t["lon"]],
        icon=folium.Icon(color="blue", icon="plus-sign"),
        tooltip=f"Trauma Centre: {t['facility_name']}",
    ).add_to(fg_t)
fg_t.add_to(m)

folium.LayerControl(collapsed=False).add_to(m)
map_path = os.path.join(OUT_DIR, "map_current_vs_recommended.html")
m.save(map_path)
print(f"\n[5] Saved before/after coverage map: {map_path}")
