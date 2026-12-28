# Fallujah — railway design and city programme

**IQ · Calculated outline complete · Class C estimates · Physical verification pending**

[City index](../../../README.md) · [National programme](../NATIONAL-BRIEF.md) · [Interactive map](../../../../../docs/workbench/current/index.html?outlineCity=fallujah) · [Planning workspace](../../../../../docs/workbench/planning/index.html?city=fallujah) · [Methods and assumptions](../../../../../docs/design-engine/city-dossiers/README.md)

![Fallujah current calculated railway network with operational platforms and geographic context](engineering/outline/network.svg)

[Open full-size map](engineering/outline/network.svg) · [Download GIS bundle](engineering/outline/gis.zip) · [Complete dossier data](engineering/outline/summary.json)

## Private railway concession

[Fallujah investment proposal (PDF)](../../../../Iraq/Iraqi-Railway-Company/Proposals/Fallujah.pdf) · [National comparison](../NATIONAL-BRIEF.md) · [Operating assumptions](../../../../Iraq/Iraqi-Railway-Company/README.md#driverless-service-after-2030)

![Fallujah concession map](engineering/metropolitan/network.svg)

The [current proposal](engineering/metropolitan/README.md) has 3 services on 81.3 km. Of 55.6 suburban km, 24.2 km could run on fenced ground. The full line includes 5.0 km of ramps and 52.0 km of viaduct. Survey 48 crossing groups and confirm access for the 245,859 residents within a 1,300 m street walk.

At six-minute intervals, this layout saves an estimated $69.3m against the same service fully elevated at base prices. [Stops](engineering/metropolitan/stations.csv) · [Towns and changes](engineering/metropolitan/settlements.csv) · [Civil works](engineering/metropolitan/guideway.csv) · [GIS](engineering/metropolitan/network.geojson)

Build the trains locally, with six 400 kWh traction batteries per set, embedded controllers and bus components where their duty can be verified. Charge through isolated contacts at stations. At the proposed frequency, 87.8 MWp of solar and stationary storage provide 58.0% of 150.8 GWh a year. Buy 63.3 GWh from the grid. Seek 70.2 ha of equivalent solar sites. Allow for pack replacement every 3 years. [Review parts, charger limits and verification](../../../../Iraq/BATTERY.md) · [Equipment order](../../../../Iraq/Iraqi-Railway-Company/equipment.csv).

The proposed Iraqi Railway Company would open driverless service in 2032 under a 35-year concession including construction. Electronic gates and help points support one security officer at each of 35 stations during 18 hours of service. The roster allows 128 full-time security roles with relief. Each station shop has one attendant for eight hours and monitored vending afterwards. AI would help 5 office staff prepare orders, schedules and accounts. People approve payments and supervise operations.

Test 405,418 residents by opening and 21% rail use for accessible journeys before distance pricing. The [service study](../../../../Iraq/Iraqi-Railway-Company/service.csv) sizes 48 trains including spares against 48 at six-minute intervals. The busiest line needs 10 departures an hour in each direction. Validate loads, junctions, power and depot capacity.

Opening annual operating cost is estimated at **$16.64m**, compared with $19.40m for more staff on the same timetable, a **14.2%** reduction. Both cases include automation. The private bid requires $205.6m of shareholder cash and models a nominal pre-tax equity IRR of 18.53% with fares and operating prices rising 3% annually after opening. The bid assumes no public operating payment. Test 128,382 paid trips daily against a minimum of 118,157.

Test 128,382 paid journeys per day. A $1 entry fee plus $0.20 per stop and $0.10 per km gives a modelled average of $2.86. The bid allows $729.4m for construction and opening works, a 53.3% reduction against the central $1,562.8m budget. Minimum debt cover without public service payments is 1.44×. Confirm passenger and shop demand, supplier prices, land rights and approvals.

The full bid assumes construction interest is added to debt and lower payments to the second bank for two years. With 10% fewer journeys, interest paid during construction and full repayment starting at opening, test $507.6m in shareholder funds through opening. This gives 1.30× cover and 13.0% equity IRR. [Review the borrowing conditions](../../../../Iraq/FUNDING.md) and [alternative loans](../../../../Iraq/Iraqi-Railway-Company/financing.csv).

The following outline retains its original route and estimate for comparison. Use the concession map above for the current investment proposal.

## City and network

This city programme uses its exact selected mapped alignment, vehicle reference, service calculation and cost ledger. Demand, site and unit-rate assumptions support a complete outline for comparison; they do not substitute for surveys, detailed engineering or operational approval.

| Network measure | Current outline |
|---|---|
| Population context | 360,000 — retained planning input; not a demand survey |
| Selected alignment | Anchor preserving chord research |
| Route length / trackways | 58.08 km / 2 trackways |
| Lines / operational platform groups | 5 / 21 |
| Original access markers / separately costed access sites | 23 / 16 |
| Explicit interchange references | 5 |
| Fleet including reserve | 71 six-car trainsets |
| Train distance | 37,634 train-km/day; 13,736,375 /year |
| Service span | 18 h/day, 365 days/year; clock timetable not yet assigned |
| Peak demand brief | 4,000 passengers/h/direction per line — assumed, not additive network ridership |
| Planning occupancy / availability | 85% / 99% — assumptions |

Operational platform groups are counted per line. Interchange access sites and original markers are separate quantities; none is silently treated as a unique city-wide station count. Catchment and access scenarios are described below; authenticated population coverage and demand forecasts remain open.

### Lines, service and fleet

| Line | Route km | Platform groups | Headway s | One-way / circuit min | Active + reserve | Usable pphpd | Mapped termini |
|---|---|---|---|---|---|---|---|
| line-1 | 16.87 | 5 | 200 | 21.2 | 15 + 3 | 4,181 | NW terminal ↔ SE terminal |
| line-2 | 15.74 | 5 | 200 | 20.8 | 15 + 3 | 4,181 | W terminal ↔ E terminal |
| line-3 | 13.89 | 6 | 200 | 21.7 | 15 + 3 | 4,181 | SE terminal ↔ W terminal |
| line-4 | 6.94 | 3 | 200 | 10.2 | 8 + 2 | 4,181 | NW terminal ↔ NE terminal |
| line-5 | 4.63 | 2 | 200 | 6.6 | 6 + 1 | 4,181 | W terminal ↔ SW terminal |

Compass termini describe mapped endpoint positions relative to the network centre; official station names require local planning. The six-car reference provides 276 normal passenger places, including wheelchair places, with no planned standing. Headway is a calculated service choice. Journey times are conditional calculations; protected signalling timetables and actual available thrust remain separate work.

[Line details and energy](engineering/outline/lines.csv) · [Station and access register](engineering/outline/stations.csv)

### Connections and access

Declared transfer graph: 1 connected line group(s): line-1, line-2, line-3, line-4, line-5. These are explicit planned connections; walking paths and accessible interchange layouts are not yet surveyed.

<details><summary>Access and catchment assumptions</summary>

Geometric access scenarios are separate from measured population coverage. Full assumptions and outputs are in the dossier data.

| Radius m | Straight line walk minutes | Station circle area sum km2 | Overlaps removed | Population coverage |
|---|---|---|---|---|
| 400.00 | 6.67 | 10.56 | False | Unestablished |
| 800.00 | 13.33 | 42.22 | False | Unestablished |

</details>

## Energy and propulsion

| Energy measure | Daily | Annual |
|---|---|---|
| Mechanical traction work | 128,337 kWh mechanical | 46.84 GWh mechanical |
| Nominal auxiliary load | 223,020 kWh | 81.40 GWh |
| Auxiliary supply including scenario charging losses | 234,758 kWh | 85.69 GWh |
| Reserve-fleet auxiliary supply scenario | See annual budget | 1.74 GWh |
| Total priced grid-supply scenario | See annual budget | 148.96 GWh |
| Physically supported total grid demand | Unestablished | Unestablished |

| Annual electricity budget | Low | Base | High |
|---|---|---|---|
| Priced supply/efficiency scenario | $9.55m | $24.66m | $73.83m |

Mechanical work is distinct from electricity purchased. The monetary electricity scenarios include declared efficiency and site-load assumptions; they do not establish a measured motor map, solar plant, storage installation or self-sufficient energy supply. Each line retains its candidate-specific launch, braking and recovery requirements in the complete record.

| Line | Propulsion research concept | Additional traction mass / car | Additional reserve / car |
|---|---|---|---|
| line-1 | Powered axle continuous research | 1,000 kg | 250 kg |
| line-2 | Powered axle continuous research | 1,000 kg | 250 kg |
| line-3 | Station launch reference | 0 kg | 250 kg |
| line-4 | Station launch reference | 0 kg | 250 kg |
| line-5 | Station launch reference | 0 kg | 250 kg |

The city research configuration is separate from the selected passive reference vehicle. Onboard-traction comparisons carry their own additional mass and cost assumptions; they do not silently change that reference or establish complete installed equipment.

| Line | Motors/car / rated kW per car | Continuous feed | Required train force | Required mechanical peak | Station-fin comparison envelope | Actual force map |
|---|---|---|---|---|---|---|
| line-1 | 4 / 749.2 kW | 16.87 km | 162.9 kN | 3.26 MW | Other interface | Unestablished |
| line-2 | 4 / 749.2 kW | 15.74 km | 162.9 kN | 3.26 MW | Other interface | Unestablished |
| line-3 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |
| line-4 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |
| line-5 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |

These are declared requirements and equipment hypotheses, not measured motor capability. A station-launch row retains an unselected wayside mechanism and priced equipment provision. The station-fin comparison envelope does not prescribe installed motor length or apply to an onboard-traction interface. Independent friction braking, collector/electrical protection and protected recovery remain required for every concept.

### Why some lines use a research alternative

The table retains the rejected station-only reference screen. An alternative is selected for conditional outline calculation where that reference cannot meet the declared leg; this does not prove every station-powered design impossible or qualify the replacement hardware.

| Line | Affected reference legs | Necessary-bound failure | Longest affected leg | Reference flat coast reach |
|---|---|---|---|---|
| line-1 | 1 | Coast stops before receiving zone | 5,689.6 m | 5,554.5 m |
| line-2 | 1 | Coast stops before receiving zone | 6,067.9 m | 5,554.5 m |

## Civil works, depot and manufacture

| Quantity / resource | Calculated requirement |
|---|---|
| At grade route | 6.73 km |
| Bridge route | 4.80 km |
| Elevated route | 46.55 km |
| Tunnel route | 0.00 km |
| Precast span stock | 5,148 spans |
| Independent supports | 5,208 |
| Running rail | 232.31 rail-km / 13,987 t |
| Complete fastening sets | 406,540 |
| Protected at-grade crossing packages | 22 |
| Bridge runs / tunnel portals | 5 / 0 |
| Additional station track | 0 m |
| Access connector allowance | 173.1 m; actual accessible paths require survey |
| Pooled depot area | 50,596 m²; location and line connections require a site plan |
| Factory / civil working pattern | 2 / 2 shifts/day |

Civil classes and quantities follow the mapped scenario. Foundation capacities, bearings, erection stability, river crossings, utilities and ground conditions require site-specific design. The depot allowance includes pooled storage/workshop scope and budgeted connections; it does not identify an acquired or physically connected depot site.

### Factory capacity and make/buy

| Factory investment | Low | Base | High |
|---|---|---|---|
| Vehicle equipment, tooling and premises | $636,311 | $1.90m | $8.19m |
| Civil production campaign | $2.00m | $8.79m | $50.53m |

Factory capital is already included in the city capital ledger. It must not be added a second time. Make/buy comparisons use committed city volume, equipment/tooling, material, labour, yield and productive capacity; no speculative future-city discount is assumed.

| Component / process | Provisional route |
|---|---|
| located-stock/passive-bogie-pair/steel | buy |
| located-stock/passive-secondary/aluminium | buy |
| located-stock/retained-comfort/body/composite | buy |
| located-stock/retained-comfort/body/generic | make |
| located-stock/retained-comfort/doors/generic | Unestablished |
| located-stock/retained-comfort/glazing/generic | Unestablished |
| located-stock/retained-comfort/seating/generic | Unestablished |
| located-stock/wheel-underframe/aluminium | make |
| unlocated-account/attachments | Unestablished |
| unlocated-account/passive-bogie-pair | Unestablished |
| unlocated-account/retained-comfort/HVAC | Unestablished |
| unlocated-account/retained-comfort/body | buy |
| unlocated-account/retained-comfort/doors | Unestablished |
| unlocated-account/retained-comfort/frame-joints | Unestablished |
| unlocated-account/retained-comfort/glazing | Unestablished |
| unlocated-account/retained-comfort/seating | Unestablished |
| unlocated-account/roof-thermal | Unestablished |
| unlocated-account/services | Unestablished |
| six-car-final-vehicle-assembly | Unestablished |
| reference-factory-to-assembly-delivery | Unestablished |

| Precast case | Selected route | Parallel cells | Required cell-hours | Productive person-hours | Paid person-hours |
|---|---|---|---|---|---|
| low | make | 3 | 18,018 | 133,848 | 178,464 |
| base | make | 5 | 43,758 | 350,064 | 466,752 |
| high | make | 14 | 118,404 | 967,824 | 1,290,432 |

[Complete manufacturing routes and comparisons](engineering/outline/make_buy.csv) · [Quantities and delivery requirements](engineering/outline/delivery_requirements.csv) · [Vehicle, station and civil 3D models](../../../../../docs/engineering-models/README.md)

## Workforce and construction programme

Production and civil works use two shifts. The operating case uses 18 service hours/day and a 2-shift planning convention; named-worker rosters, shift lengths, relief and local employment requirements need an approved calendar. Extended operation can require three shifts.

| Domain / case | Covered positions per shift | Two-shift people floor | Paid person-hours | Paid FTE equivalent |
|---|---|---|---|---|
| Control room and access-site coverage / low | 18 | Unestablished | 130,086 | 65.0 |
| Vehicle production / low | 10 | 20 | Unestablished | Unestablished |
| Civil field / low | 19 | 38 | 192,832 | Unestablished |
| Civil other installation / low | 157 | 314 | 1,632,459 | Unestablished |
| Civil precast / low | 24 | 48 | 178,464 | Unestablished |
| Control room and access-site coverage / base | 36 | Unestablished | 295,650 | 147.8 |
| Vehicle production / base | 29 | 58 | Unestablished | Unestablished |
| Civil field / base | 69 | 138 | 605,952 | Unestablished |
| Civil other installation / base | 1,157 | 2,314 | 10,173,291 | Unestablished |
| Civil precast / base | 40 | 80 | 466,752 | Unestablished |
| Control room and access-site coverage / high | 72 | Unestablished | 709,560 | 354.8 |
| Vehicle production / high | 78 | 156 | Unestablished | Unestablished |
| Civil field / high | 300 | 600 | 1,679,936 | Unestablished |
| Civil other installation / high | 11,878 | 23,756 | 66,515,572 | Unestablished |
| Civil precast / high | 112 | 224 | 1,290,432 | Unestablished |

Paid FTE is a budgeting convention, distinct from simultaneous posts and named employees. Source labour and relief are already in the priced model; this staffing view does not add another payroll charge.

| Function / skills | Base coverage posts | Paid FTE | Authority / staffing boundary |
|---|---|---|---|
| Control room / dispatch / response | 4 | 16.4 | Source control/access coverage; operations authority requires separate assurance |
| Station and access-site service | 32 | 131.4 | Source access coverage; accessible assistance and local duties require roster design |
| Vehicle workshop / electrical / brakes | Unestablished | Unestablished | Maintenance budget envelope exists; detailed roles, competence and productive hours require routing |
| Civil infrastructure / track / inspections | Unestablished | Unestablished | Maintenance scope exists; inspection tasks and geographic workload require a site plan |
| Station power / propulsion / controls | Unestablished | Unestablished | Qualified equipment-specific maintenance and protection work |
| Cleaning / security / passenger emergencies | Unestablished | Unestablished | Site/service responsibilities and employee/contractor allocation remain to be sized |
| Programme management / procurement / finance / HR | Unestablished | Unestablished | Business entity, reporting lines and operating overhead allocation require review |
| Training / competence / independent assurance | Unestablished | Unestablished | Independent release authority and competence records remain mandatory |

**Staffing boundary:** the operations rows size control-room and access-site coverage only. They are not the complete operating company. Unallocated maintenance/support functions have budget envelopes or open allocation; their unknown FTE is not zero. No recruitment or complete-organisation claim follows from this table.

The provisional delivery sequence is: Survey and site investigation → Detailed design and independent review → Factory setup and procurement → Foundation and civil production → Transport and installation → Power controls and access installation → Integration testing and release. Factories, field crews and access must be checked together. Aggregate resource envelopes are distinct from resource-levelled, site-approved construction schedules.

[Workforce cases](engineering/outline/workforce.csv) · [Production and construction requirements](engineering/outline/delivery_requirements.csv)

## Capital, operating costs and whole-life economics

| Programme estimate | Low | Base | High |
|---|---|---|---|
| Installed capital | $284.03m | $1.059bn | $6.600bn |
| Installed capital / route-km | $4.89m | $18.23m | $113.64m |
| 30-year whole-life NPV | $562.06m | $2.044bn | $12.231bn |
| Annual operating provision | $13.07m | $43.75m | $230.53m |

US dollars, 4% real discount rate, 30-year horizon. Low/base/high are assumption cases, not statistical confidence intervals. Transferred sourcing and construction rates require local calibration.

| Scope | Installed capital · base | Whole-life NPV · base |
|---|---|---|
| Rolling stock | $206.27m | $206.27m |
| Guideway | $78.79m | $78.79m |
| Stations power | $160.90m | $160.90m |
| Factory tooling | $10.68m | $10.68m |
| Construction | $514.12m | $514.12m |
| Land utilities depot | $62.19m | $62.19m |
| Fleet | $19.43m | $19.43m |
| Energy | $0 | $426.45m |
| Operations | $0 | $39.99m |
| Maintenance | $0 | $263.61m |
| Renewals | $0 | $218.95m |
| Recovery | $6.62m | $13.49m |
| Reliability | $0 | $19.66m |
| Disposal | $0 | $9.80m |

[Full capital and lifecycle ledger](engineering/outline/costs.csv)

### Price inputs and confidence

These are calculated v0.6-derived outline prices. Country-specific demand, ground conditions, local contracts and supplier quotations are not established by this calculation. The price includes the declared mixed propulsion research configurations shown above; it is not a quotation for an already proven station-powered railway.

| Operating input | Low | Base | High |
|---|---|---|---|
| Electricity · US$/kWh | 0.066 | 0.166 | 0.464 |
| Loaded operating wage · US$/paid hour | 6.21 | 7.82 | 10.93 |

Input status: transferred-reference-estimates. Scoped local tariff/wage overrides can replace those accounts; they do not apply a blanket discount to imported equipment or civil quantities. Reserve-fleet auxiliary consumption and charging losses are included in the electricity budget.

| Largest capital allowance | Base estimate | Share of capital |
|---|---|---|
| City project risk contingency | $211.80m | 20.0% |
| Network delivered assembled fleet | $172.99m | 16.3% |
| Bridge special foundations deck temporary | $110.60m | 10.4% |
| Design prototypes independent review | $62.61m | 5.9% |
| Shared access and transfer complexes | $48.44m | 4.6% |

[Annual energy budget](engineering/outline/energy_budget.csv) · [Local operating inputs](engineering/outline/local_cost_inputs.csv)

### Civil classification comparison

The headline retains the mapped civil allowances. A separate alternative uses the retained WorldCover/OSM water evidence to distinguish water crossings from other bridge allowances. Dry land does not establish that a bridge is unnecessary: roads, utilities, clearances and ground conditions remain unsurveyed.

| Same-route, same-service estimate | Low | Base | High |
|---|---|---|---|
| Headline installed capital | $284.03m | $1.059bn | $6.600bn |
| Water-evidence alternative capital | $263.40m | $939.19m | $5.626bn |
| Alternative capital / route-km | $4.54m | $16.17m | $96.87m |
| Alternative whole-life NPV | $541.38m | $1.923bn | $11.233bn |
| Included non-water obstruction reserve | $327,134 | $2.18m | $15.27m |

4.36 km of legacy bridge allowance is represented as elevated construction plus an explicit obstruction reserve in this alternative. 0 water/civil interface holds require investigation. The reserve is a provisional estimate, not evidence that the crossing work is fully sized. Historical evidence revision: `a0389044828f`. This comparison does not select a new alignment, civil design or physical baseline.

### Passenger receipts and funding scenarios

The following sensitivities use explicitly assumed daily demand profiles, average trip length, transfers, paid-trip collection and fares. They are calculated planning scenarios, not surveyed ridership or an approved financing plan. Import origin and financing source are distinct: no local/import share or foreign-turnkey saving is asserted without an evidenced procurement allocation.

| Demand sensitivity | Assumed annual paid trips | Fare US$ | Annual receipts | Operating balance | 30-year receipts less costs NPV | Post-grace DSCR |
|---|---|---|---|---|---|---|
| 50% | 53.89m | 0.25 | $13.47m | $-30.28m | $-1.811bn | -0.44 |
| 50% | 53.89m | 0.50 | $26.95m | $-16.81m | $-1.578bn | -0.25 |
| 50% | 53.89m | 1.00 | $53.89m | $10.14m | $-1.112bn | 0.15 |
| 75% | 80.84m | 0.25 | $20.21m | $-23.54m | $-1.695bn | -0.34 |
| 75% | 80.84m | 0.50 | $40.42m | $-3.33m | $-1.345bn | -0.05 |
| 75% | 80.84m | 1.00 | $80.84m | $37.09m | $-646.42m | 0.54 |
| 100% | 107.79m | 0.25 | $26.95m | $-16.81m | $-1.578bn | -0.25 |
| 100% | 107.79m | 0.50 | $53.89m | $10.14m | $-1.112bn | 0.15 |
| 100% | 107.79m | 1.00 | $107.79m | $64.04m | $-180.44m | 0.93 |

This table holds the engineering cost case at **base** and varies demand and fare. A negative balance is retained as a financing/design warning. Operating balance excludes scheduled renewal capital and debt service; the whole-life NPV column uses the complete unfinanced cost.

| Demand hypothesis | Value |
|---|---|
| Counter-direction peak fraction | 60% |
| Mean section / peak section loading | 50% |
| Average trip / line length | 35% |
| Boardings per linked trip | 1.25 |
| Paid collection fraction | 95% |
| Daily profile | 22.2% of hours at 100% peak flow; 44.4% of hours at 45% peak flow; 33.3% of hours at 15% peak flow |

**Illustrative funding overlay:** 70% financed, 4% real annual interest, 20 years including 3 years without payments and with capitalised interest. The model draws the entire loan at year zero; a real construction draw schedule requires its own dated plan. DSCR compares annual receipts less operating provision with level post-grace debt service; no lender acceptance is implied.

| Cost case | Illustrative loan principal | Equity / grant requirement | Post-grace annual debt service |
|---|---|---|---|
| low | $198.82m | $85.21m | $18.38m |
| base | $741.31m | $317.70m | $68.54m |
| high | $4.620bn | $1.980bn | $427.18m |

[All demand, fare and funding sensitivities](engineering/outline/finance.csv). Assumptions, cost-covering fares and financing treatment are in [the complete dossier](engineering/outline/summary.json). Funding charges are separate from the canonical unfinanced engineering cost; a loan scenario does not change the railway capital ledger.

## Site, engineering and delivery evidence

| Work package | Current basis | Next evidence / action |
|---|---|---|
| Network and alignment | Mapped selected proposal and explicit interchange references | Survey alignment, land/access, gradients, clearances and crossing interfaces |
| Demand and accessibility | Declared peak-flow brief and outline passenger configuration | Local OD/demand validation, station naming, accessible walking and evacuation layouts |
| Ground, flood and utilities | Mapped civil classes and bounded site allowances | Survey control, utility records, geotechnical investigation, flood/drainage and foundation design |
| Vehicle and civil structure | Identified reference parts, mass allowances and priced quantities | Installed mass/CG, joints, fatigue, stability, bearings, moving loads and erection checks |
| Propulsion, energy and braking | Conditional force/energy/service model | Achievable force/thermal maps, independent braking, protected recovery and degraded journeys |
| Manufacturing and workforce | Calculated make/buy, tooling, shifts and resource envelopes | Detailed routing, QA, crew/workstation calendar, supplier confirmation and trial production |
| Business execution | Candidate-bound disabled procurement/BOM/HR drafts | Target-system schema validation, reviewed masters, permissions and approved release |

Outline completion is recorded positively. Physical engineering, prototype validation, procurement approval, manufacturing release and movement authority remain separate. [Candidate-bound physical evidence record](engineering/current/README.md).

## Files and reproduction

| File | Contents |
|---|---|
| [Summary](engineering/outline/summary.json) | Complete calculation-linked dossier and scenario policy |
| [Map](engineering/outline/network.svg) | Selected network over verified geographic context |
| [Lines](engineering/outline/lines.csv) / [stations](engineering/outline/stations.csv) | Service, fleet, section/stop/access references |
| [GIS bundle](engineering/outline/gis.zip) | Eight GeoJSON layers: routes, platforms, stations, original markers, interchanges, connectors, civil classes and unlocated requirements |
| [Costs](engineering/outline/costs.csv) / [finance](engineering/outline/finance.csv) | Canonical budgets and separate passenger/funding sensitivities |
| [Workforce](engineering/outline/workforce.csv) / [make-buy](engineering/outline/make_buy.csv) | Shift, resource and production comparisons |
| [Delivery requirements](engineering/outline/delivery_requirements.csv) | Provisional phase/resource and site tasks |
| [Delivery and business drafts](engineering/outline/delivery-draft.json.gz) | Source-bound procurement packages, provisional BOM/routing and disabled ERPNext/Frappe HR records |
| [Source identities](engineering/outline/manifest.json) | Presentation, atlas, outline, physical candidate and output hashes |
| [Current outline record](../../../../../docs/design-engine/city-atlas/cities/fallujah.json.gz) | Same-candidate service, costs and selected geometry |
| [Geographic source](city.json) / [context](map-context.json.gz) | Planning inputs and attribution |

```sh
python -m engineering.city_reports.publication publish
python -m engineering.city_reports.publication verify
```

A recalculated local study can be opened, edited and exported in the Workbench. The published city page remains bound to the selected published outline until regenerated.

[Earlier city source dossier](https://github.com/modernecotech/OpenSourceRail/tree/205e8dc158c83fcdc2dca9ceb8bad0a7e8b3f61e/cities/catalogue/west-asia/Iraq/Fallujah) preserves the former reports and downloads under their own vehicle, energy and finance assumptions. Those results are not used as current evidence.

<details><summary>Candidate and calculation identities</summary>

| Identity | Value |
|---|---|
| city_input_id | `e45813558e25b2211aa10443dc8e5da83af1a6295b3a78c5acf713ec84b64147` |
| cost_evaluation_id | `00f6f876949b89d30e5bd663e2e031ac28f08fd0d9a9ebf8adf41a40e4e5c2ac` |
| outline_evaluation_id | `1aa55913c317b8bb01c0305922ac9a44c539c04fa2979ab29d16c691c95f55e3` |
| research_configuration_id | `b2a9fe096ad36d5c2feca1362a0e37d35dc9a094d047f7b261f8161a196c08fd` |
| seed_id | `af93a4a585914e309248f34e3bb2bdc9ecfb54a7dbb5b1fecccbf563abab5034` |
| selected_alignment_id | `4f7ce2e00b736ac50a284665e5f1b6b48db258d221670090fc484ae7db97fd4d` |
| selected_alignment_kind | `anchor-preserving-chord-research` |
| selection_id | `e56fd43277b64a1c40a30bc2f6c04b74498263b6e3945a6889b01af6f4394803` |
| service_evaluation_id | `86ce56f5181600015c6a539fd0397bdbb39903f13e5f4d4e13df834fed1d2d68` |
| source_result_sha256 | `3d698a1c640dbd1ec986ea525f968b9785a7116c4c9977bd5ccb6e0fe4b49595` |

Atlas packet `493d3a2fdfe9a78ec32d5a10aa255adaaa48d3ec4eb65cf5643dad52e94080be`. Physical reference `756a68870162f7559b052b05c9b201728c9f448e3bb61114f287848c02f2d3a3`.

</details>

[Project introduction](../../../../../README.md) · [Current engineering](../../../../../docs/design-engine/current/README.md)
