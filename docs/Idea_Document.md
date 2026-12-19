---
title: "StreetSafe"
subtitle: "Placing highway ambulances where crashes kill. NH-19, Agra to Kanpur, Uttar Pradesh"
---

**Road Safety Hackathon 2027, IIT Madras.** Team: [Name 1] and [Name 2]

# 1. Theme

Emergency Care that Saves Crash Victims (ambulance routing and trauma-care readiness).

# 2. Problem definition

Crash deaths per 100 accidents rose from 21.6 in 2005 to 36.3 in 2024 (MoRTH). Highway ambulances are commonly parked at fixed points such as toll plazas, not near the stretches where people die. On NH-19 between Agra and Kanpur, four toll plazas reach only **227 of 593 recorded blackspot deaths (38.28%)** within 20 minutes. This is a *toll-plaza-only baseline*: we found no public record of where ambulances actually stand.

# 3. Road users and place

All crash victims on NH-19 across six districts (Agra, Firozabad, Etawah, Auraiya, Kanpur Dehat, Kanpur Nagar). 402 of the 593 deaths are in Auraiya. Our data does not say which road-user types were killed. Across Uttar Pradesh in 2022-24, 17.8% of crashes fell between 18:00 and 21:00, the busiest band (MoRTH Annexure 42); this is state-level, not NH-19.

# 4. Proposed solution

StreetSafe is a transparent planner. It snaps 21 MoRTH blackspots into 20 cells of about 1 km, estimates road time as straight line x 1.3 / 40 km/h, and picks ambulance posts greedily from 36 candidates (toll plazas, hospitals within 15 km, hotspot centres) to cover the most deaths in 20 minutes. Officers open one HTML dashboard, choose a fleet size and see before-and-after coverage on a map.

# 5. Novelty

Many road-safety tools map where crashes happen. StreetSafe asks where a fixed fleet should stand to reach recorded deaths in time. It uses public data, is simple enough for a district officer to audit, and reports its weak points, including a check against 2025 data. We have not found an identical ambulance-placement tool for this corridor, but we have not done a full survey of existing tools.

# 6. Road safety impact

**Target outcome:** a larger share of recorded deaths within 20 minutes of an ambulance. **Measure:** coverage share now; real dispatch-to-scene time in a 90-day pilot. This measures reach, not lives saved, and we do not estimate lives saved.

| 4 ambulances, 20 min, 40 km/h | Toll-plaza-only baseline | StreetSafe posts |
|---|---:|---:|
| Deaths within reach (of 593) | 227 (38.28%) | 546 (92.07%) |
| 15-minute / 30-minute target | 36.26% / 54.13% | 71.33% / 95.78% |

Posts: Ajitmal CHC, Khanpur Chauraha (Auraiya), Nobasta Chauraha (Kanpur Nagar), SN Medical College (Agra). A 5th unit at Barahan Tiraha reaches 97.98%; a 6th reaches 100%, which is unsurprising with 20 cells. The 92% figure is in-sample.

# 7. Evidence

- **Crash data:** MoRTH blackspot list 2011-13 (28 rows cleaned to 21 sites, 593 deaths). Locations were geocoded by us from MoRTH place names; some are village centres. Deaths only. This is the only public crash set we could find.
- **Hold-out check (20 min):** training on 2011 and testing on 2012-13 gives 34.26% (toll plazas) against 78.47%; training on 2011-12 and testing on 2013 gives 40.34% against 84.66%. The site list was chosen using all three years, so this is optimistic.
- **2025 check:** five GPS-located NH-19 spot-speed survey sites in Agra (SaveLIFE Foundation, Jan 2025). Three of five are within 20 minutes of the recommended posts, against one of five for toll plazas. The two eastern sites are covered only after a 5th unit at Barahan Tiraha. These sites carry no casualty counts, so this tests reach, not deaths.
- **Trauma gap:** 15 of 20 cells (537 deaths) exceed 60 minutes from toll-plaza dispatch to a listed trauma centre. Adding the Rama Devi trauma centre from the 2026 list does not change this. If Auraiya's medical college were counted as trauma-capable (it is not designated), the figure is 14 of 20. Auraiya has a 6-bed state trauma centre at Bhagautipur that began operating in Feb 2026; we found no map pin for it.
- **Where it fails:** severity weighting ties with plain death counts because only deaths are recorded. Day and night plans cannot differ without timestamped data. Travel times ignore live traffic and U-turns. Coverage is not availability: the model ignores that one ambulance can serve only one crash at a time. The 20-minute target is an assumption, the optimiser is greedy (not guaranteed optimal), and recommended posts have not been site-surveyed. Selected posts change at 50 km/h.

# 8. Feasibility

Intended users are NHAI project units, UP 108 / EMRI and district health officers; none has been approached or has committed. It needs no new hardware or licences, only a laptop and a browser (map tiles need internet). Rough cost: the 90-day pilot moves 2 to 4 existing units, so no vehicles are bought and the extra vehicle cost is zero; a 5th or 6th unit would have to come from existing district fleets. Staffing, fuel and post-site costs are not costed and need UP 108 / NHAI input. UP NHM minutes list 108 units as Agra 35 (Jan 2024), Firozabad 28 basic plus 4 advanced (Jan 2025), Auraiya 19 (Apr 2025) and Kanpur Dehat 24 (Aug 2025); Etawah and Kanpur Nagar counts were not found. Pilot: move 2 to 4 existing units for 90 days and compare response times. Scaling: other corridors need geocoded crash rows and some adapting of the scripts; e-DAR exports with date, time, lat, lon and injury counts would replace the 2011-13 data and enable time-banded staging.
