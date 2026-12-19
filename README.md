# StreetSafe: NH-19 (Agra to Kanpur) ambulance coverage planner

Road Safety Hackathon 2027, IIT Madras. Pitch deck: `docs/StreetSafe_Pitch_Deck.pptx` ([Drive link](https://docs.google.com/presentation/d/1wRPCGAGkDPA3nQ7e7X0tEpKcjSJlPg1Q/edit?usp=sharing&ouid=100673566630084406052&rtpof=true&sd=true)). Idea document: `docs/StreetSafe_Idea_Document.pdf`.

> **Read this first**
> - **Data vintage:** crash locations are MoRTH blackspots from **2011-13**, the only public set we could geocode. The 2025-26 package in `data/new_2025_26/` is used for checks, not for the optimiser (it has no casualty counts or timestamps).
> - **Geocoding:** coordinates were assigned by us from MoRTH place names (some are approximate village centres).
> - **Baseline:** "toll-plaza-only baseline" (`nhai_toll_plaza_policy_proxy`). We found no public record of where ambulances stand.
> - **Severity:** only deaths are recorded, so severity = 5 x deaths and cannot separate "where crashes kill" from "where they happen".
> - **Time of day:** there is no day/night staging, because NH-19 records carry no timestamps. The dashboard shows UP state-level time-of-day shares (`outputs/phase7/`) as context only. Time-banded staging for NH-19 is not built.
> - **Back-test:** a temporal hold-out on a list chosen with all three years, so optimistic. The 92% headline is in-sample on 20 cells.
> - **Dashboard:** one HTML file, built by `src/phase6_dashboard.py` from `src/dashboard_template.html` and the output CSVs; Leaflet and map tiles load from the internet.
> - **Cost:** no hardware and no licences; the pilot relocates existing ambulances. Staffing, fuel and post-site costs are not costed.

## 1. Theme and problem
Theme: **Emergency Care that Saves Crash Victims.** Highway ambulances are commonly parked at toll plazas. On NH-19, four toll plazas reach 227 of 593 recorded blackspot deaths (38.28%) within 20 minutes.

## 2. Solution overview
StreetSafe picks where a fixed number of ambulances should stand to reach the most recorded deaths in 15, 20 or 30 minutes. Users: NHAI project units, UP 108 / EMRI planners, district health officers. They open `outputs/phase6/dashboard.html`, choose a fleet size and compare coverage on a map. Crash victims on the corridor, 402 of 593 deaths in Auraiya. The data does not give road-user types. Intended users have not been approached.

## 3. How it works
1. `phase1_clean.py` audits and deduplicates the data (28 rows to 21 sites, drop log kept).
2. `phase2_hotspots.py` snaps sites to 20 cells of about 1 km, ranks by deaths.
3. `phase3_response_times.py` road time = straight line x 1.3 / 40 km/h (50 km/h sensitivity); toll-plaza coverage and trauma-centre gaps.
4. `phase4_optimise.py` greedy max-coverage over 36 candidate posts for k = 4, 5, 6; sensitivity table.
5. `phase5_backtest.py` trains on earlier years, tests on later years.
6. `phase7_new_data_check.py` checks the plan against the 2025-26 package.
7. `phase6_dashboard.py` fills `dashboard_template.html` from the phase 1-5 and 7 outputs, so it runs last.

## 4. Setup and run
```bash
pip install -r requirements.txt     # Python 3.10+
for i in 1 2 3 4 5; do python3 src/phase${i}_*.py; done
python3 src/phase7_new_data_check.py
python3 src/phase6_dashboard.py     # reads phase 7 outputs, so run it after phase 7
# open outputs/phase6/dashboard.html in a browser
```
`src/make_sample_data.py` writes synthetic test files to `data_sample/` only. It is never read by phases 1 to 7.

## 5. Data
| Data | Use | Source |
|---|---|---|
| MoRTH blackspot list 2011-13 (`crashes.csv`) | optimiser and hold-out | MoRTH OM, Oct 2015 |
| NHAI toll plazas | baseline | NHAI / Digital Sansad RS UQ 430 |
| 576 OSM facilities, 6 listed trauma centres | candidates, trauma gap | OpenStreetMap, Digital Sansad LS UQ 3373 |
| `new_2025_26/trauma_and_hospitals_new.csv` | updated trauma list | Parliament, MoHFW, press (see its README) |
| `new_2025_26/crashes_new.csv` | 2025 reach check (5 GPS sites) | SaveLIFE Foundation, Jan 2025; NHAI MIS |
| `new_2025_26/time_of_day_new.csv` | real UP time-of-day shares | MoRTH Annexure 42, NCRB |
| `new_2025_26/fleet_counts_new.csv`, `up_108_fleet_counts_by_district.csv` | fleet feasibility (Agra 35 Jan 2024, Firozabad 28 + 4 ALS Jan 2025, Auraiya 19 Apr 2025, Kanpur Dehat 24 Aug 2025; Etawah and Kanpur Nagar not found) | UP NHM district health society minutes |
| Software | pandas, numpy, folium, matplotlib; Leaflet and OSM tiles in the dashboard. All free. No hardware, so no components cost. | requirements.txt |

## 6. Results (4 ambulances, 20 min, 40 km/h)
| | Toll-plaza-only | StreetSafe |
|---|---:|---:|
| Deaths within reach | 227/593 (38.28%) | 546/593 (92.07%) |
| Hold-out A (train 2011, test 2012-13) | 34.26% | 78.47% |
| Hold-out B (train 2011-12, test 2013) | 40.34% | 84.66% |
| 2025 Agra spot-speed sites in reach | 1 of 5 | 3 of 5 (5 of 5 with 5th unit) |
| Cells over 60 min to trauma care | 15 of 20 (537 deaths) | n/a (14 of 20 if Auraiya's medical college counted) |

**Where it fails:** the two eastern Agra sites fall outside until a 5th unit; severity ties with plain counts; the 2025 sites have no casualty data; travel times ignore traffic and U-turns; Auraiya's Bhagautipur trauma centre has no map pin. Coverage is not availability: the model ignores that one ambulance can serve only one crash at a time. The 20-minute target is an assumption, the optimiser is greedy (not guaranteed optimal), and recommended posts have not been site-surveyed. Selected posts change at 50 km/h. The 20-minute and 40 km/h figures are assumptions.

## 7. Team
- **Atharv Revat Shukla** — Data & Optimisation Lead. Directed the data cleaning, 1 km grid, response-time model and ambulance optimiser (phases 1–4).
- **Kartik Chaturvedi** — Validation & Product Lead. Directed the back-test, 2025 check, dashboard, deck and write-up (phases 5–7).

*Built with AI assistance: Claude (Anthropic) was used for code, analysis and drafting.*