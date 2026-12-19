<!-- Slide number: 1 -->
1  NOVELTY
Many road-safety tools map where crashes happen. StreetSafe asks where a fixed fleet of ambulances should stand to reach recorded deaths in time.
StreetSafe is a simple, auditable coverage planner for NH-19, Agra to Kanpur. In our model, it reaches far more recorded deaths within 20 minutes than a toll-plaza-only layout. It is a planning aid and has not been field-tested.
Theme: Emergency Care that Saves Crash Victims   |   Road Safety Hackathon 2027, IIT Madras
Crash locations are MoRTH blackspots from 2011–13, the only public set we could find with usable place names. We checked it against 2025 data and say where it falls short.

<!-- Slide number: 2 -->
PROBLEM AND EVIDENCE
Fixed ambulance posts may not match where people die
36.3
593
402
38%
deaths per 100 crashes in 2024, up from 21.6 in 2005
deaths at 21 MoRTH blackspots on NH-19 (20 cells of 1 km)
of them in Auraiya (67.8%), a district with no centrally sanctioned trauma centre
within 20 min of the 4 toll plazas (a toll-plaza-only baseline)
Honest limits: deaths only, no injuries. Pins were geocoded by us from MoRTH place names. We found no public record of where ambulances actually stand, so toll plazas are a policy proxy.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  2

<!-- Slide number: 3 -->
THE SOLUTION
Four plain steps, no black box
1
2
3
4
Grid
Time
Place
Check
Snap 21 sites into 20 cells of about 1 km, weighted by deaths.
Road time = straight line × 1.3 ÷ 40 km/h. 50 km/h as sensitivity.
Greedy max-coverage over 36 candidate posts. Fast, but not guaranteed optimal.
Hold out later years, then test on 2025 sites. Compare with toll plazas.
Intended users (not yet approached): NHAI project units, UP 108 / EMRI planners and district health officers. They would open one HTML dashboard, pick a fleet size and see before-and-after coverage.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  3

<!-- Slide number: 4 -->
CURRENT STAGE
A working proof of concept that reruns from the repository
Runs today
7 Python scripts from cleaning to a self-contained HTML dashboard. Every result number here comes from an output file in the repo.
Data in the repo
MoRTH 2011–13 blackspots, NHAI toll plazas, 576 OSM health facilities, trauma centres, and a 2025–26 package of new sources.
Not built yet
Time-of-day staging for NH-19, live routing, real ambulance base positions. Each needs data we could not find public.
Dashboard: self-contained HTML. Map tiles need internet.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  4

<!-- Slide number: 5 -->
ROAD SAFETY IMPACT
In our model, the same 4 ambulances reach 92% of recorded deaths in 20 min, not 38%
Today: 4 toll plazas (227 of 593 deaths)
Recommended: Ajitmal, Khanpur, Nobasta, SN Medical Agra (546 of 593)
Dot size = deaths   Teal = reachable in 20 min   Red = not   Amber square = ambulance post   Agra left, Kanpur right
Measures reach, not lives saved; we do not estimate lives saved. In-sample on 20 cells. Real test: dispatch-to-scene times in a pilot.

<!-- Slide number: 6 -->
RESULTS AND WHERE IT FAILS
Two checks, both with limits

### Chart: Within 20 min of a post

| Category | Toll plazas | StreetSafe posts |
| --- | --- | --- |
| Hold-out A | 34.3 | 78.5 |
| Hold-out B | 40.3 | 84.7 |
| 2025 Agra sites | 20.0 | 60.0 |

Hold-outs A and B (train 2011 or 2011–12, test later years): about +44 points. Optimistic, because sites were chosen using all three years.
2025 check: 5 GPS-located NH-19 speed-survey sites in Agra. 3 of 5 are within 20 min of the recommended posts, against 1 of 5 for toll plazas. The two eastern sites near Etmadpur fall outside until the 5th unit at Barahan Tiraha, which covers all 5.
These sites carry no casualty counts, so this tests reach, not deaths. Severity weighting ties with plain counts.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  6

<!-- Slide number: 7 -->
BEYOND THE AMBULANCE
The trauma gap holds up against the new facility list
15 of 20
14 of 20
hotspot cells (537 deaths) take over 60 min from toll-plaza dispatch to a listed trauma centre. Adding the Rama Devi trauma centre in Kanpur from the 2026 list changes nothing.
if Auraiya's medical college were counted as trauma-capable. It is not designated as one. Auraiya has a 6-bed state trauma centre at Bhagautipur that began operating only in Feb 2026; we found no map pin for it.
Sources: Digital Sansad LS UQ 3373 (Aug 2026), press reports of Jan–Feb 2026. Status not independently verified.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  7

<!-- Slide number: 8 -->
FEASIBILITY, ADOPTION AND SCALE
Light to run, and reusable where crash data exists
Intended deployers
Cost and pilot
NHAI project units (Agra, Kanpur), UP 108 / EMRI, district health officers. No agency has committed.
Pilot moves 2 to 4 existing units, so no new vehicles or licences. Staffing, fuel and post-site costs are not yet costed. Time dispatch-to-scene for 90 days.
Fleet check
Scale
UP NHM minutes: Agra 35, Firozabad 28 + 4 ALS, Auraiya 19, Kanpur Dehat 24 (108 units, 2024-25). Etawah, Kanpur Nagar not found.
Other corridors need geocoded crash rows. The scripts are corridor-specific today and need adapting.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  8

<!-- Slide number: 9 -->
TEAM
Who built what
[Name 1]
[Name 2]
[Role: what you built, e.g. data cleaning and optimiser / dashboard, deck and write-up]
[Role: what you built, e.g. data cleaning and optimiser / dashboard, deck and write-up]
Replace the bracketed fields before submitting.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  9

<!-- Slide number: 10 -->
ROADMAP AND SUPPORT NEEDED
What we will do next, and what we need
Next 30 days
Get e-DAR or iRAD exports with date, time, lat, lon and injury counts for NH-19.
Next 90 days
Pilot with 2 to 4 existing ambulances and measure real response times.
Then
Time-banded staging, live road routing, and the Auraiya trauma centre pinned and assessed.
Support needed
Access to UP 108 base positions and NHAI crash records; a district partner for the pilot.
Limits: 2011–13 locations, approximate pins, straight-line×1.3 times, toll-plaza baseline, no ambulance availability or queuing, posts not site-surveyed.
StreetSafe  ·  NH-19 Agra–Kanpur  ·  10
