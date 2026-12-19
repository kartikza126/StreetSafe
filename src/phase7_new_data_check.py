"""Phase 7: what the 2025-26 data package can and cannot change.
Reads data/new_2025_26/ and the Phase 2/4 outputs. Nothing here alters the Phase 1-6 numbers.
1. Do the recommended posts also cover the 5 GPS-located 2025 SaveLIFE spot-speed sites in Agra?
2. Re-run the trauma-centre gap with the new facility list (Rama Devi trauma centre added).
3. Real UP time-of-day shares (MoRTH Annexure 42, 3-hour bands)."""
import math, pandas as pd
R, CIRC, V = 6371.0, 1.3, 40.0
def km(a, b, c, d):
    p = math.pi/180; x = math.sin((c-a)*p/2)**2 + math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
    return 2*R*math.asin(math.sqrt(x))
mins = lambda la, lo, S: min(km(la, lo, s[0], s[1])*CIRC/V*60 for s in S)
import os; os.makedirs('outputs/phase7', exist_ok=True)
cells = pd.read_csv('outputs/phase2/hotspot_grid_cells.csv')
base = pd.read_csv('data/ambulance_bases.csv'); rec = pd.read_csv('outputs/phase4/recommended_stations_k4_k5_k6.csv')
B = list(zip(base.lat, base.lon)); R4 = [(r.lat, r.lon) for r in rec[rec.k_fleet == 4].itertuples()]
# 1. SaveLIFE Agra sites
new = pd.read_csv('data/new_2025_26/crashes_new.csv'); g = new[new.lat.notna()].copy()
g['toll_plaza_min'] = [round(mins(r.lat, r.lon, B), 1) for r in g.itertuples()]
g['recommended_k4_min'] = [round(mins(r.lat, r.lon, R4), 1) for r in g.itertuples()]
g['within20_toll'] = g.toll_plaza_min <= 20; g['within20_k4'] = g.recommended_k4_min <= 20
g[['location', 'lat', 'lon', 'toll_plaza_min', 'recommended_k4_min', 'within20_toll', 'within20_k4']].to_csv('outputs/phase7/new_sites_coverage.csv', index=False)
print(g[['toll_plaza_min', 'recommended_k4_min']].to_string())
# 2. trauma gap
old = pd.read_csv('data/official_trauma_centres_verified.csv')[['facility_name', 'lat', 'lon']]
h = pd.read_csv('data/new_2025_26/trauma_and_hospitals_new.csv')
rama = h[h.facility_name.str.contains('Manyawar')][['facility_name', 'lat', 'lon']]
asmc = h[h.facility_name.str.contains('Holkar')][['facility_name', 'lat', 'lon']]
def gap(T, label):
    tot = 0; n = 0; d = 0; au = []
    for c in cells.itertuples():
        disp = mins(c.cell_lat, c.cell_lon, B); tr = mins(c.cell_lat, c.cell_lon, list(zip(T.lat, T.lon)))
        if disp + tr > 60: n += 1; d += c.killed
        if c.district == 'Auraiya': au.append(tr)
    return dict(scenario=label, cells_over_60=n, deaths_over_60=int(d), auraiya_min_transport=round(min(au), 1), auraiya_max_transport=round(max(au), 1))
rows = [gap(old, 'Original 6 listed trauma centres'), gap(pd.concat([old, rama]), 'Plus Rama Devi trauma centre (new list)'),
        gap(pd.concat([old, rama, asmc]), 'What-if: also treat Auraiya ASMC as trauma-capable (not designated)')]
pd.DataFrame(rows).to_csv('outputs/phase7/trauma_gap_scenarios.csv', index=False); print(pd.DataFrame(rows).to_string())
# 3. real time-of-day, UP 2022-24
t = pd.read_csv('data/new_2025_26/time_of_day_new.csv'); u = t[(t.geography == 'Uttar Pradesh') & (t.year.isin([2022, 2023, 2024])) & (t.hour_band != 'Unknown Time')]
s = u.groupby('hour_band').crashes.sum(); s = (s/s.sum()*100).round(1); s.to_csv('outputs/phase7/up_time_of_day_shares_2022_24.csv'); print(s.to_string())
