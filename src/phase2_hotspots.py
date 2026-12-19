"""
Phase 2: ~1 km Grid Hotspots & Severity-vs-Count Comparison
Project: StreetSafe (NH-19 Agra-Kanpur Corridor, UP)

What this script does (in plain language):
1. Snaps the 21 cleaned NH-19 blackspots into ~1 km x ~1 km grid cells
   (0.009 deg latitude x 0.010 deg longitude at ~26.8 N).
2. Aggregates per cell:
   - killed (total 2011-2013 deaths)
   - severity_fatal_only = 5 * killed
   - severity_up2023_proxy (using real 2023 UP NH injury-to-death ratios)
   - severity_day_8pm5am and severity_night_8pm5am (using real UP 2023 3-hr shares)
   - blackspot_records (number of active blackspot-year entries in that cell, used
     for count-based ranking)
3. Compares Severity Ranking vs. Count Ranking side-by-side so we can see exactly
   which cells jump up or drop down when we rank by WHERE CRASHES KILL instead of
   just counting records.
4. Builds an interactive Folium map (outputs/phase2/map_hotspots_severity_vs_count.html)
   showing NH-19 geometry, Severity-ranked hotspots, Count-ranked hotspots,
   current 4 NHAI toll-plaza bases, 6 verified Trauma Centres, and the 2026
   Kursena NHAI rectification site.
"""

import os
import math
import pandas as pd
import numpy as np
import folium

DATA_DIR = "data"
P1_DIR = os.path.join("outputs", "phase1")
OUT_DIR = os.path.join("outputs", "phase2")
os.makedirs(OUT_DIR, exist_ok=True)

# ~1 km grid cell resolution at ~26.8 deg N (1 deg lat ~ 111 km; 1 deg lon ~ 99 km)
CELL_LAT_DEG = 0.009   # ~1.00 km
CELL_LON_DEG = 0.010   # ~0.99 km

print("=" * 65)
print("PHASE 2: ~1 KM HOTSPOT GRID & SEVERITY VS. COUNT RANKINGS")
print("=" * 65)

crashes = pd.read_csv(os.path.join(P1_DIR, "crashes_clean.csv"))
active_2026 = pd.read_csv(os.path.join(P1_DIR, "active_2026_sites.csv"))
bases = pd.read_csv(os.path.join(DATA_DIR, "ambulance_bases.csv"))
trauma = pd.read_csv(os.path.join(DATA_DIR, "official_trauma_centres_verified.csv"))
corridor = pd.read_csv(os.path.join(DATA_DIR, "nh19_corridor_geometry.csv"))
dist_modern = pd.read_csv(os.path.join(P1_DIR, "district_modern_summary_2023_2026.csv"))

# Snap each blackspot to its ~1 km grid cell
crashes["grid_row"] = np.floor(crashes["lat"] / CELL_LAT_DEG).astype(int)
crashes["grid_col"] = np.floor(crashes["lon"] / CELL_LON_DEG).astype(int)
crashes["cell_id"] = crashes["grid_row"].astype(str) + "_" + crashes["grid_col"].astype(str)

# Count how many distinct years (2011, 2012, 2013) each site reported deaths
crashes["years_reported"] = (
    crashes[["killed_2011", "killed_2012", "killed_2013"]].notna().sum(axis=1)
)

# Aggregate to ~1 km cells
cells = crashes.groupby("cell_id", as_index=False).agg(
    district=("district", "first"),
    locations=("location", lambda s: "; ".join(s.astype(str))),
    black_spot_codes=("black_spot_code", lambda s: ", ".join(s.astype(str))),
    cell_lat=("lat", "mean"),
    cell_lon=("lon", "mean"),
    site_count=("black_spot_code", "count"),
    active_site_years=("years_reported", "sum"),
    killed=("killed", "sum"),
    killed_2011=("killed_2011", lambda s: s.fillna(0).sum()),
    killed_2012=("killed_2012", lambda s: s.fillna(0).sum()),
    killed_2013=("killed_2013", lambda s: s.fillna(0).sum()),
    severity_fatal_only=("severity_fatal_only", "sum"),
    severity_up2023_proxy=("severity_up2023_proxy", "sum"),
    severity_day_8pm5am=("severity_day_8pm5am", "sum"),
    severity_night_8pm5am=("severity_night_8pm5am", "sum"),
)

# Severity rank (1 = deadliest cell)
cells = cells.sort_values(["severity_fatal_only", "active_site_years"], ascending=[False, False]).reset_index(drop=True)
cells["severity_rank"] = np.arange(1, len(cells) + 1)

# Count rank (1 = most active site-year records in cell; ties broken alphabetically for transparency,
# NOT by severity, to show what happens when an agency ignores lethality!)
cells_count_sorted = cells.sort_values(
    ["active_site_years", "site_count", "locations"], ascending=[False, False, True]
).reset_index(drop=True)
count_rank_map = dict(zip(cells_count_sorted["cell_id"], np.arange(1, len(cells_count_sorted) + 1)))
cells["count_rank"] = cells["cell_id"].map(count_rank_map)
cells["rank_shift_count_minus_sev"] = cells["count_rank"] - cells["severity_rank"]

cells.to_csv(os.path.join(OUT_DIR, "hotspot_grid_cells.csv"), index=False)

# Save focused comparison table where rankings differ
diff_table = cells[[
    "severity_rank", "count_rank", "rank_shift_count_minus_sev",
    "district", "locations", "killed", "active_site_years",
    "severity_fatal_only", "severity_day_8pm5am", "severity_night_8pm5am"
]].copy()
diff_table.to_csv(os.path.join(OUT_DIR, "severity_vs_count_comparison.csv"), index=False)

# Save modern 2023-2026 corridor risk index alongside historical GPS totals
dist_modern.to_csv(os.path.join(OUT_DIR, "modern_corridor_risk_index.csv"), index=False)

print(f"\n[1] 21 cleaned NH-19 blackspots snapped into {len(cells)} unique ~1 km grid cells.")
print(f"    (Note: UP-040 Babarpur + UP-050 Kasba Ajitmal fall in the SAME ~1 km cell -> 148 deaths!)")
print("\n[2] Top 10 Hotspot Cells — Severity Rank vs. Count Rank:")
print(diff_table.head(10).to_string(index=False))

moved_up = diff_table[diff_table["rank_shift_count_minus_sev"] >= 3]
print(f"\n[3] Cells promoted by >=3 ranks under Severity Ranking ({len(moved_up)} cells):")
print(moved_up[["severity_rank", "count_rank", "district", "locations", "killed", "active_site_years"]].to_string(index=False))

# ------------------------------------------------------------------
# BUILD INTERACTIVE FOLIUM MAP (Severity vs Count + Live Infrastructure)
# ------------------------------------------------------------------
center_lat = cells["cell_lat"].mean()
center_lon = cells["cell_lon"].mean()
m = folium.Map(location=[center_lat, center_lon], zoom_start=8, tiles="OpenStreetMap")

# Layer 1: NH-19 Corridor Polyline (subsampled every 15th point for fast rendering)
fg_corridor = folium.FeatureGroup(name="NH-19 Corridor (Agra-Kanpur)", show=True)
pts = corridor[["lat", "lon"]].iloc[::15].values.tolist()
# Sort west-to-east by longitude to avoid stray cross-lines in raw OSM geometry
pts_sorted = sorted(pts, key=lambda p: p[1])
folium.PolyLine(pts_sorted, color="#2563eb", weight=3, opacity=0.65, tooltip="NH-19 (Agra-Kanpur)").add_to(fg_corridor)
fg_corridor.add_to(m)

# Layer 2: Severity-Ranked Hotspots
fg_sev = folium.FeatureGroup(name="Hotspots: Severity-Ranked (Fatalities)", show=True)
for _, r in cells.iterrows():
    radius = 6 + math.sqrt(r["killed"]) * 1.4
    color = "#dc2626" if r["severity_rank"] <= 5 else ("#f97316" if r["severity_rank"] <= 10 else "#eab308")
    popup_html = (
        f"<b>#{int(r['severity_rank'])} Severity Rank</b> (Count Rank: #{int(r['count_rank'])})<br>"
        f"<b>{r['locations']}</b> ({r['district']})<br>"
        f"Deaths (2011-13): <b>{int(r['killed'])}</b> | Active site-years: {int(r['active_site_years'])}<br>"
        f"Severity (5*killed): {r['severity_fatal_only']:.0f} | Day: {r['severity_day_8pm5am']:.1f} | Night: {r['severity_night_8pm5am']:.1f}"
    )
    folium.CircleMarker(
        location=[r["cell_lat"], r["cell_lon"]],
        radius=radius,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.75,
        popup=folium.Popup(popup_html, max_width=320),
        tooltip=f"Sev #{int(r['severity_rank'])}: {r['locations']} ({int(r['killed'])} killed)",
    ).add_to(fg_sev)
fg_sev.add_to(m)

# Layer 3: Count-Ranked Top 8 Cells (toggleable overlay)
fg_cnt = folium.FeatureGroup(name="Hotspots: Count-Ranked (Site-Years)", show=False)
for _, r in cells.iterrows():
    radius = 5 + r["active_site_years"] * 3.5
    folium.CircleMarker(
        location=[r["cell_lat"], r["cell_lon"]],
        radius=radius,
        color="#7c3aed",
        fill=True,
        fill_color="#7c3aed",
        fill_opacity=0.55,
        tooltip=f"Count #{int(r['count_rank'])} (Sev #{int(r['severity_rank'])}): {r['locations']} ({int(r['active_site_years'])} site-yrs)",
    ).add_to(fg_cnt)
fg_cnt.add_to(m)

# Layer 4: Current NHAI Toll-Plaza Ambulance Bases
fg_bases = folium.FeatureGroup(name="Current NHAI Toll-Plaza Bases (4)", show=True)
for _, r in bases.iterrows():
    folium.Marker(
        location=[r["lat"], r["lon"]],
        icon=folium.Icon(color="blue", icon="ambulance", prefix="fa"),
        popup=f"<b>Current Base:</b> {r['name']}<br>District: {r['district']}<br>{r['notes'][:140]}",
        tooltip=f"Current Base: {r['name']}",
    ).add_to(fg_bases)
fg_bases.add_to(m)

# Layer 5: Official Verified Trauma Centres (6)
fg_trauma = folium.FeatureGroup(name="Official Trauma Centres (6)", show=True)
for _, r in trauma.iterrows():
    lvl = r["trauma_level"] if pd.notna(r["trauma_level"]) and str(r["trauma_level"]).strip() else "Level unspecified"
    folium.Marker(
        location=[r["lat"], r["lon"]],
        icon=folium.Icon(color="green", icon="plus-sign"),
        popup=f"<b>Trauma Centre:</b> {r['facility_name']}<br>District: {r['district']} | {lvl}",
        tooltip=f"Trauma Centre: {r['facility_name']} ({lvl})",
    ).add_to(fg_trauma)
fg_trauma.add_to(m)

# Layer 6: Active 2026 NHAI Rectification Site (Kursena)
fg_2026 = folium.FeatureGroup(name="Active 2026 NHAI Project (Kursena VUP)", show=True)
for _, r in active_2026.iterrows():
    folium.Marker(
        location=[r["lat"], r["lon"]],
        icon=folium.Icon(color="purple", icon="wrench", prefix="fa"),
        popup=f"<b>2026 Active NHAI Project:</b> {r['location']} ({r['district']})<br>VUP + capacity augmentation awarded Mar 2026 (no death count in MIS)",
        tooltip="2026 NHAI VUP: Kursena, Etawah",
    ).add_to(fg_2026)
fg_2026.add_to(m)

folium.LayerControl(collapsed=False).add_to(m)
map_path = os.path.join(OUT_DIR, "map_hotspots_severity_vs_count.html")
m.save(map_path)
print(f"\n[4] Saved interactive hotspot map: {map_path}")
