# Planning and costing the Iraqi concessions

[Baghdad Phase 1](Baghdad-stages/README.md) · [Iraqi Railway Company](Iraqi-Railway-Company/README.md) · [National comparison](../catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) · [Systems review](../../docs/SYSTEM-REVIEW.md)

**30 December 2026 · Concept studies for field investigation.** The [investment](FUNDING.md) would finance four complete lines. M09 joins T01 (airport and Nahrawan), T02 (Basmaya) and T03 (Abu Ghraib). Phase 1 covers 262.0 km and 171 stations within the [eight-line Baghdad vision](Baghdad-stages/network.svg) of 455.9 km and 291 stations. Retain both other rings, T04 and U01 for later decisions. Size shareholder commitments from the installed cost, finance and reserves after the two proposed loans. The initial decision funds investigation. It grants no land rights, purchase authority, finance, certification or permission to operate.

## Three decisions with separate numbers

| Question | Evidence to use |
|---|---|
| Can trains reach their depots? | Survey [three outer sites on T01, T02 and T03](Baghdad-stages/README.md), their ground approaches and the two connecting curves to M09. The [inner sections](First-lines/README.md) are places to count trips. They cannot operate on their own. |
| How much of the enlarged route could descend to ground? | [Guideway quantities](data/guideway.csv), [Baghdad](../Baghdad/concession/README.md) and [Central Euphrates](Mid-Euphrates/README.md). Compare an identical service at six-minute intervals. |
| Could a whole network pay its way? | [Independent proposals](data/independent.csv) under project-specific demand, frequency, supplier and financing conditions |

The six-minute comparison isolates infrastructure and the basic service. The financial case pays for any additional trains, infrastructure and commercial fit-out. A dense short opening needs more trains per km, a complete depot and the first set of tooling. Multiplying a citywide average by a few kilometres will not reproduce that budget.

## Where the maps come from

[metro.toml](metro.toml) pins the geography, source URLs and SHA-256 checksums. [OpenStreetMap](https://www.openstreetmap.org/copyright) data © OpenStreetMap contributors under ODbL, Iraq extract of 26 December 2026 from [Geofabrik](https://download.geofabrik.de/asia/iraq.html). Map-derived geographic records retain attribution and the applicable database terms. Population cells use the [WorldPop constrained 2026 Iraq grid, R2025A](https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2026/IRQ/v1/100m/constrained/irq_pop_2026_CN_100m_R2025A_v1.tif) at about 100 m resolution. These cells estimate residents. They do not measure trips. The PDF maps also draw the retained city layers, with roads, land use and water from OpenStreetMap, Protomaps and Natural Earth.

[Street extraction](survey.py) uses a 48 km radius in Baghdad, 58 km for the integrated region and 28 km elsewhere. The [walk model](geography.py) joins mapped ways only at shared network nodes. It samples links at up to 60 m, allows a 150 m join at each end and includes both offsets. Each catchment is a union. Compare 800 and **1300 metres on foot** separately. Station access to an amenity is distinct from the distance to a nearby neighbourhood label. An absent point, entrance or mapped path calls for a visit. Streets, private access rights and safe wheelchair paths need field checks. New access paths appear in cost before they receive any walking credit.

## How the lines were assembled

Run Baghdad first. The [350.25 km Baghdad design](../Baghdad/METROPOLITAN-NETWORK.md) remains the published engineering reference for its own programme. Its cost and service belong to that scope. [The concession](../Baghdad/concession/README.md) retains cross-river, airport, interchange and orbital access, compares fewer rings and a shorter core, and tests six outward extensions of three through corridors. The common outer-ring contour and the inner approaches are checked separately. There are no tunnels.

The [shared search](urban.py) uses candidate catchments, through services, ring alternatives and targeted gap services. The [corridor library](corridors.py) includes empty-network assembly, shared stations and a comparison with existing geometry. City IDs are inputs to test. Keep earlier city outlines as comparisons. Measure access and costs for each complete candidate, with the same walking grid and financial boundary. Compare the core with longer through trains to named neighbourhoods and towns. The stop schedule, settlement register, crossings, individual line sections, map and GeoJSON under each city show the resulting proposal. A geometric crossing alone gives no transfer.

[Restricted land checks](avoidance.py) and [horizontal alignment](curves.py) use mapped runways, aprons, taxiways, cemeteries and military sites. Seek at least 750 m between stops and flag gaps over 3.5 km. The provisional 180 m radius target, sampled chords, straight platform approaches, 0.8 m/s² lateral acceleration allowance and stopping envelope are planning checks. Preserve constrained or incomplete trials with their reasons. Confirm alignment, track transitions, grades, cant, braking, dwell, junctions, clearances and turnback capacity with an independent engineer.


## One local railway across the Central Euphrates

The [regional design](Mid-Euphrates/design.toml) gives the three cities 1 fare zone. E1 combines K1 and H1, E2 combines H2 and N1, and E3 combines K2 and N2. Keep the urban platforms, exact urban geometry, order of calls and city-centre connections. The remaining city lines work as local services. [Region checks](metropolitan.py) reject a changed parent, a missing village, a broken through service or a disconnected line. E3 reaches the public approaches to the two airports. The named points and reserved paths require airport consent.

The initial connector with named stops reached about 7,800 fewer residents than the direct-link comparison. [A second search](regional_access.py) measures the full street catchment after moving intermediate stations or adding a stop. Keep the set of places already reached when shifting a platform. For the targeted option test 3000 additional walkers, or 1000 in gaps at least 6 km long. Retain a denser 1200-resident trial alongside it. These thresholds follow exploratory runs. They are provisional and need local review.

The [regional comparison](Mid-Euphrates/README.md) records access, times, trains and budget impact. Check long gaps even if a direct street connection is scarce. Neither accessibility nor commercial feasibility follows from a line on a map. Two village paths and the airport connections are charged separately. Even with identical urban platforms, projection, bounded street extracts and point sampling near the 1.3 km threshold can change which places count. For example, check Hay al Muallimeen near Najaf in both registers. Do not silently combine their populations.

## Where the railway can run at ground level

Screen dense road networks independently of prices. Retain a viaduct above **11.5 crossing packages per km** of candidate approach and ground track. The earlier cost screen implied this same density. It remains a planning assumption. Map the actual access routes, test road closures and survey local conditions before accepting any layout. A cheaper crossing quote changes the bill and leaves this physical screen intact.

[Profile each section](profile.py) against the same outer boundary for core and extension. Keep the built-up centre, loops, shared stations, congested sites, major water crossings, conflicting alignments and long stretches along roads elevated. Seek 1200 m of clear ground after transitions. For the screen, allow 8 m of rise at 2% plus 100 m of easing, or 500 m per transition. Protect 90 m on either side of platforms. A surface terminal needs no onward ramp beyond its end. A profile with many conflicts may save very little.

Use an 18 m preliminary fenced strip. The [construction calculation](construction.py) includes formation, reinforced concrete, fences, drainage, intrusion protection, recovery access, crossing structures, utilities and maintenance. No public level crossings are proposed. Group adjacent mapped conflicts within 35 m. Test one protection package for a pedestrian connection, two for a local street, five for a major road and seven for rail. Carry a minimum crossing provision where mapping is sparse. Keep minor culverts separate. A bridge, a safe diversion or an accessible separated route must be engineered for each crossing. Water, flood, access and soil evidence remains incomplete.

Charge each ramp as a full deck equivalent plus a transition interface. Restart deck delivery after a break, price the shorter sections and include crossings between services. Retain shared track, train and systems costs across the route. Test reduced civil finishes at ground stations while keeping equipment, protection and accessibility. The comparator keeps full station and common costs. Use the same [optimised unit rates](COSTS.md) for both physical designs. Show the effect of removing the station credit or both credits, and check the 30-year present cost including maintenance and renewals. Price Iraq-made girders and supports, stock, precast stations, protected ground works and locally assembled equipment from [work orders](construction.py), [area and unit costs](local_cost.py) and [provisional prices](local-production.toml). The shared structural data contribute concrete mix, ground and material quantities. The scope carries no finished metro order, turnkey package or flat price per station. Obtain matched supplier offers and a geotechnical survey.

## Building the deck

[Check the section orders](data/deck-orders.csv) against the [girder and delivery calculation](girder_delivery.py). Use the 270 t train envelope and the 20 m U girder for handling. Count each paired span, both end diaphragms, eight bearings and every support. A closed ring shares the end support and needs four rail welds there. On shorter pieces measure the concrete, steel, stressing length and variable fabrication separately. Add the appropriate short or curved premium once. Retain full handling capacity and the shared mould length.

Use a common geometry for the timetable and the girder order. The initial 180 m target refers to sampled points on the map. Fit each circular turn separately, aiming for a 400 m centreline radius where it fits. Allow 4.5 m between tracks. Limit both directions by the inside radius and check the running time on both tracks. Retain the mapped bends as a second limit. Review every inside radius below 120 m in the [turn register](data/turn-limits.csv). A lower speed cannot resolve a clearance or manufacturing conflict.

The [route screen](../Baghdad/engineering/mechanical/civil/alignment_beams.py) marks unresolved platform, bridge, junction and curve interfaces. Reserve a pair per started 20 m in each held reach. Check bridge envelopes against the exact water chainage. Reserve road haul and crane work at every hold and include special bridge and foundation allowances. Verify access, stock changes and the resumption of deck delivery. Count mould changeovers and on-site assembly hours separately. A yard release is provisional until the casting batches, curing time and buffer have been proven.

The programme allows three launcher pairs and two sets of road plant. Test two-end erection on suitable sections of at least 12 km. For a continuous orbital of at least 20 km, test separate morning and afternoon crews from 06:00 to 22:00. Allow a 10% premium on the share of road lifting and transport in the second shift. To deliver four girders in eight hours with four driver-hours per trip, provide two haul vehicles and drivers per active road front. This affects the number of people needed at once. The rates already pay for every loaded trip.

Hold rail-fed erection until there is evidence for the loaded flatbed, axle groups, a cradle over the channel, deck strength at release and emergency recovery. Confirm that the longer shifts are permissible and that the access plan works by site. Confirm loaded vehicle access, crane charts, recovery and traffic windows. The deck finish is an early scheduling bound. Commissioning, utility work and property settlement can add years. The [land exercise](data/land-concession.csv) provides 14 working days per car, 250 workdays a year at 80% utilisation and two non-production years. Floors, maintenance bays and active precast yards need separate plots and utilities. No off-site lease is charged where the land grant replaces it. No discount on acquisition disputes or relocation is assumed.

The [speed and curve study](COSTS.md#a-few-seconds-can-change-where-a-line-fits) illustrates a second design choice. In an illustrative bend the tighter curve takes 7.1 seconds longer and substitutes 20 standard straight girders for curved ones. The extra bill for producing curves halves. The direct cost of the bend falls by 1.9%. At a real site, remeasure the protected crossings and accesses on both alignments. The [operating trials](data/speed-tests.csv) keep the route fixed and change speed alone. They earn no civil discount.

## Trains, people and money

The [commercial design](Baghdad-stages/PRODUCTION.md) prices delivery, installation, a retention allowance, equipment reserves, expanded industrial space and a check on overlapping orders. The minimum, resilient and expansion studies change physical provision at the same local prices. The [stage account](Baghdad-stages/README.md) pays for concurrent site teams. T03 must connect to its depots before the rings can operate. Price the two connecting curves, two depot leads, six main-line turnouts and empty running separately from passenger service. The earlier [engineering comparison](Baghdad-stages/reference/README.md) retains the unaccelerated controls.

Budget one daily feeder contract per site in the [19 independent plans](data/FEEDERS.md). Check the two-way pedestrian and minibus access separately from the demand target. The complete Baghdad midpoint is 2.5 million paid linked journeys including suburban and feeder users. It requires an independent count. The directional diagram accounts for train assignment, load bands, distances and time to turn around. Check junctions, depot moves and the operating margins in a detailed timetable.

The service case uses the [Baghdad 700-place configuration](../Baghdad/system.toml) and [residential comparison](../Baghdad/residential-access.toml). It does not change the [276-place development baseline](../../engineering/development-baseline.toml). The linked [survey comparison](First-lines/README.md) tests both capacities. The lower-capacity check does not authorize changing a train without repricing the fleet, depots, platforms, doors, egress and energy. Prove the peak timetable, rescue access and safe control independently. Use the [standards register](../../docs/certification/README.md) and the [IEC automated urban guided transport safety overview](https://webstore.iec.ch/en/publication/6681) to plan the applicable review.

The [battery and industry plan](BATTERY.md) follows the same steel train through shop operations, electric bus component comparisons, rail protection, on-board energy and stationary charging. Extend dwell when needed for heat, late connection, recovery time and the loss of a charge. Recalculate fleet, charging plant, solar generation, purchased energy, maintenance and replacement intervals. Compare ground and elevated layouts at the same frequency, dwell and charge sites. Count the actual powered climbs separately.

The [operating case](Iraqi-Railway-Company/README.md) uses daily journey assumptions, a destination adjustment, an hourly loading profile and finite train capacity. The [opening study](opening.toml) uses only the measured catchment estimate, with no growth allowance. In each case include incremental trains, terminal and control allowances, service power, maintenance, renewal and handback. The frequency provision is a planning allowance. Confirm power peaks, dwell, terminal occupation and the actual layout before borrowing.

- All dollar cash flows are preliminary US dollars, generally in millions. Use 2026 unit costs held to the assumed service start. Model post-opening escalation, passenger ramp-up and both loans separately. Operating costs rise with tickets. Interest on an outstanding balance can exceed early instalments. Require terms in writing.
- The [earlier short-section comparisons](First-lines/README.md) pay interest during construction, then model equal buyer principal and level commercial debt service. Test 90% and 75% of paid volume, an unhedged conversion loss and a fare freeze. An indicative site-rent sensitivity uses $10 per square metre per year on the depot, assembly, casting and ground strip areas only. The site stress excludes the remainder of the route and station sites. One commissioning trial assumes a $4.0m annual fixed cost for a shared workshop, with no forward orders.
- The [Iraqi household survey](https://mop.gov.iq/archives/29726) reports average spending of IQD 1,467,000 per household per month. Compare that historical context with fares converted at the [project exchange rate](https://cbi.iq/news/view/3355). Establish current affordability locally. Compare bus priority, dedicated lanes and rail using the same demand, safety and time horizon. Publish the public cost of land, support, disruption and guarantees separately from shareholder cash. See the [World Bank urban rail handbook](https://ppp.worldbank.org/library/urban-rail-development-handbook).
- [Site screening](estate.py) measures eligible elevated blocks only. Exclude station buffers, water, building and transport conflicts before applying the development fraction. Validate ownership, trading rights, footfall, leasing and emergency access. Property income can disappear. Review the no-trading and half-orders cases.
- [UK sourcing](origin.toml) is an enquiry. Buyer credit and a second loan are separate. See [official buyer-credit terms](https://www.gov.uk/guidance/buyer-credit-facility) and [UK content policy](https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content). Do not treat a possible guarantee as funding for every project cost.

## Reproducing a study

Run `python3 -m cities.Iraq.feeder_geography --check` with the pinned street and population inputs and the GIS environment. Rebuild the catchment snapshot without the flag after changing the active geometry. The normal investor build checks all 23 geometry identities and reuses the verified snapshot. Run `python3 -m cities.Iraq.publish --check` and `node cities/Iraq/test-feeders.mjs` for the investment books and interactive results.

Run from the repository root. The [metropolitan replay](metropolitan.py) checks the stored geometry and recomputes the construction, service, energy and economic comparison. The [finance publisher](publish.py) rebuilds the independent cases, first lines, books and their input and output hashes. Use Python 3.13 with the engineering environment for routing and the publication environment with ReportLab, CairoSVG and Poppler for the books. PDF byte identity is sensitive to library and font versions.

```sh
.venv/bin/python -m cities.Iraq.metropolitan replay
python3 -m cities.Iraq.metropolitan check
python3 -m cities.Iraq.publish --check
```

For a fresh run, place the two files in [the geography manifest](metro.toml) under `build/iraq-metro/data` with the exact names specified by their URLs. Use the pinned inputs or treat a change of source as a new evaluation. The street extraction needs Python bindings for Osmium. The weather command checks the separate [hourly sample](sun-hours.json.gz) using the NASA responses in the local cache, fetching missing files as needed. A changed upstream response requires inspection.

```sh
.venv/bin/python -m cities.Iraq.survey
python3 -m cities.Iraq.weather --check
.venv/bin/python -m cities.Iraq.metropolitan calculate
python3 -m cities.Iraq.metropolitan publish
.venv/bin/python -m cities.Iraq.first_routes
python3 -m cities.Iraq.publish
python3 -m engineering.station_rail.concessions
./osr coherence
```

The calculation runs Baghdad first and builds the regional alternative after its three parent cities. It records the route, service and cost identity separately. The [city station CSV](../Baghdad/concession/stations.csv) gives a row per call, including stops and charge locations. Use the distinct site count for land and staffing. Access paths proposed for new construction receive no additional catchment credit until their effect can be measured.
