"""
Phase 6: self-contained HTML dashboard.
Reads the CSV outputs of phases 1-5 and 7, fills src/dashboard_template.html,
and writes outputs/phase6/dashboard.html (Leaflet and map tiles load from the internet).
Nothing is hard-coded except display labels. The dashboard shows reach, not lives saved.
"""
import json
import os

import pandas as pd

TEMPLATE = os.path.join("src", "dashboard_template.html")
OUT_DIR = os.path.join("outputs", "phase6")
os.makedirs(OUT_DIR, exist_ok=True)

# OSM names this point "Sarojini Nyadu Emergency Hospital"; shown under its usual name.
DISPLAY_NAME = {"Sarojini Nyadu Emergency Hospital": "SN Medical College Emergency (Sarojini Naidu Hospital)"}
nm = lambda s: DISPLAY_NAME.get(s, s)

cells = pd.read_csv("outputs/phase2/hotspot_grid_cells.csv").sort_values("severity_rank")
bases = pd.read_csv("data/ambulance_bases.csv")
corridor = pd.read_csv("data/nh19_corridor_geometry.csv")
ba = pd.read_csv("outputs/phase4/before_after_coverage.csv")
rec = pd.read_csv("outputs/phase4/recommended_stations_k4_k5_k6.csv")
bt = pd.read_csv("outputs/phase5/results.csv")
sites = pd.read_csv("outputs/phase7/new_sites_coverage.csv")
trauma = pd.read_csv("outputs/phase7/trauma_gap_scenarios.csv")
tod = pd.read_csv("outputs/phase7/up_time_of_day_shares_2022_24.csv")

# every 26th point, ordered west to east so the line follows the road
corr = sorted(corridor[["lat", "lon"]].iloc[::26].values.tolist(), key=lambda p: p[1])

STRAT = {
    "Current 4 NHAI Toll Bases": "Current 4 NHAI Toll Bases",
    "Severity-Optimised (k=4, train only)": "StreetSafe Plan (4 ambulances, past years only)",
    "Count-Only Optimised (k=4, train only)": "Crash-Count Plan (4 ambulances, past years only)",
}
SPLIT = {
    "Split A: Train 2011 -> Test 2012-2013": "Built on 2011 \u2192 Checked on 2012\u20132013",
    "Split B: Train 2011-2012 -> Test 2013": "Built on 2011\u20132012 \u2192 Checked on 2013",
}

payload = {
    "corridor": corr,
    "cells": [dict(cell_id=r.cell_id, district=r.district, locations=r.locations,
                   lat=round(r.cell_lat, 5), lon=round(r.cell_lon, 5), killed=int(r.killed),
                   sev_rank=int(r.severity_rank), cnt_rank=int(r.count_rank))
              for r in cells.head(20).itertuples()],
    "bases": [dict(name=r.name, district=r.district, lat=round(r.lat, 5), lon=round(r.lon, 5))
              for r in bases.itertuples()],
    "rec": {str(k): [dict(step=int(r.step), name=nm(r.name), district=r.district, cand_type=r.cand_type,
                          lat=round(r.lat, 5), lon=round(r.lon, 5), cum_pct=float(r.cumulative_weight_pct))
                     for r in g.itertuples()]
            for k, g in rec.groupby("k_fleet")},
    "ba": {f"{int(r.k_fleet)}_{int(r.target_min)}": dict(
               base_pct=float(r.current_4bases_cov_pct), base_killed=int(r.current_4bases_killed),
               rec_pct=float(r.recommended_cov_pct), rec_killed=int(r.recommended_killed),
               gain_pp=float(r.gain_pct_points), extra_killed=int(r.extra_killed_covered))
           for r in ba.itertuples()},
    "bt": [dict(split=SPLIT[r.split], target=int(r.target_min), strategy=STRAT[r.strategy],
                covered=int(r.test_killed_covered), total=int(r.test_killed_total),
                pct=float(r.test_coverage_pct))
           for r in bt.itertuples() if r.strategy in STRAT],
    "new_sites": [dict(location=r.location, lat=round(r.lat, 5), lon=round(r.lon, 5),
                       toll_min=float(r.toll_plaza_min), k4_min=float(r.recommended_k4_min),
                       w20_toll=bool(r.within20_toll), w20_k4=bool(r.within20_k4))
                  for r in sites.itertuples()],
    "trauma_scen": [dict(scenario=r.scenario, cells=int(r.cells_over_60), deaths=int(r.deaths_over_60),
                         amin=float(r.auraiya_min_transport), amax=float(r.auraiya_max_transport))
                    for r in trauma.itertuples()],
    "tod": [dict(band=r.hour_band, pct=float(r.crashes)) for r in tod.itertuples()],
}

html = open(TEMPLATE, encoding="utf-8").read().replace("__DATA__", json.dumps(payload))
out = os.path.join(OUT_DIR, "dashboard.html")
open(out, "w", encoding="utf-8").write(html)
print("wrote", out)
root_out = "index.html"
open(root_out, "w", encoding="utf-8").write(html)
print("wrote", root_out)
