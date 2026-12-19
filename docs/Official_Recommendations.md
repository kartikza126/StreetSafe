# Plain-Language Recommendations for Officials (NH-19 Agra–Kanpur)

**Intended for (not yet shared with them):** NHAI Project Implementation Units (Agra & Kanpur), UP 108 / EMRI Green Health Services, District Health Officers (DHOs), and the UP State Road Safety Council.  
**Basis:** Computed strictly from official MoRTH, NHAI, Digital Sansad, and OpenStreetMap records in this repository (model estimates and assumptions are labelled in the README).

---

## 1. Reposition 4 Highway Ambulances Off Toll Plazas (Suggested Pilot, No New Vehicles)

Currently, parking NH-19's 4 highway ambulances at toll plazas (Tundla, Gurau, Anantram, Barajod) leaves **61.72% of fatal crash severity outside a 20-minute response window** (only **38.28%** covered; 227/593 deaths). Worst-case dispatch times reach **71.66 minutes** at Ramadevi Crossing (Kanpur Nagar), **62.23 minutes** at Sabzimandi (Agra), and **55.23 minutes** at Khanpur Chauraha (Auraiya).

**Suggested staging to test for 4 ambulances (`k = 4`, 20-min target at 40 km/h):**
1. **Ajitmal (Block HWC PHC / CHC), Auraiya** — covers 5 hotspot cells (**48.23%** of corridor fatal severity by itself).
2. **Khanpur Chauraha, Auraiya** — adds 3 cells (cumulative **67.79%**).
3. **Nobasta Chauraha, Kanpur Nagar** — adds 4 cells (cumulative **81.28%**).
4. **SN Medical College Emergency (Sarojini Naidu Hospital), Agra** — adds 4 cells (cumulative **92.07%**, +319 deaths covered vs. toll plazas).

*If 1 or 2 additional units can be allocated from existing UP 108 district fleets (Agra has 35 units; Firozabad 28 + 4 ALS; Auraiya 19; Kanpur Dehat 24):*
- **5th unit at Barahan Tiraha (Agra)** → **97.98%** 20-min coverage.
- **6th unit at Bhoti Chauraha (Kanpur Nagar)** → **100.00%** 20-min coverage (593/593 deaths).

---

## 2. Prioritise Auraiya for a Level III Trauma Centre Upgrade

Auraiya is the largest Golden-Hour bottleneck in our model on NH-19:
- It accounts for **402 of 593 geocoded from MoRTH location names deaths (67.8%)**, including the #1 deadliest cell on the corridor (Babarpur / Kasba Ajitmal, **148 deaths**).
- It has no centrally sanctioned trauma centre (Digital Sansad LS UQ 3373, Aug 2026); a 6-bed state centre at Bhagautipur began operating only in Feb 2026.
- Every Auraiya hotspot is **41 to 62 km (61 to 93 minutes)** away from the nearest verified Trauma Centre, pushing **15 of 20 corridor hotspots (90.6% of deaths)** past the 60-minute Golden Hour.

**Action:** Assess the case for strengthening trauma capacity at **District Hospital Auraiya** or **CHC Ajitmal** (right on NH-19) so critical patients need not travel over an hour; designation level is for health authorities to decide.

---

## 3. Align Shift Staffing with Real UP Time-of-Day Crash Patterns

MoRTH's 2023 Uttar Pradesh time-of-day records show crashes are concentrated heavily across both daytime/evening peaks and late-night freight hours:
- Under the **Day (`05:00–20:00`) vs. Night (`20:00–05:00`)** split: **67.80%** occur during Day (`4.52%/hr`) and **32.20%** during Night (`3.58%/hr`).
- Under MoRTH's exact 12-hour bins: **53.13%** occur in Daylight (`06:00–18:00`) and **46.87%** in Evening/Night (`18:00–06:00`).

**Action:** Keep all 4 recommended NH-19 staging posts staffed 24×7, and consider evening cover, since 18:00-21:00 is the busiest band for UP crashes in MoRTH data (state-level, not NH-19).

---

## 4. Pair GPS Re-Optimisation with 2023–2026 e-DAR Black Corridors

While public GPS pins cover 2011–2013, modern 2023–2025 e-DAR records show **124 active black corridors** across the 6 districts — led by **Kanpur Nagar (48)**, **Kanpur Dehat (23)**, and **Agra (20)** — plus active 2026 NHAI blackspot work at **Kursena VUP (Etawah)**.

**Action:** Export the latest 3 years of geolocated, timestamped iRAD/e-DAR crash records (7 columns: `date, time, lat, lon, killed, grievous, minor`) plus actual UP 108 base GPS pins, and re-run `src/phase1_clean.py` through `src/phase6_dashboard.py` quarterly. Our hold-out back-test showed **+44 percentage points** on older blackspot data (optimistic, see limitations), running the same pipeline on live iRAD logs will immediately capture recent shifts in Kanpur Nagar, Kanpur Dehat, and Etawah.
