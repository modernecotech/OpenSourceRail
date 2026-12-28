# Samawah — railway design and city programme

**IQ · Calculated outline complete · Class C estimates · Physical verification pending**

[City index](../../../README.md) · [National programme](../NATIONAL-BRIEF.md) · [Interactive map](../../../../../docs/workbench/current/index.html?outlineCity=samawah) · [Planning workspace](../../../../../docs/workbench/planning/index.html?city=samawah) · [Methods and assumptions](../../../../../docs/design-engine/city-dossiers/README.md)

![Samawah current calculated railway network with operational platforms and geographic context](engineering/outline/network.svg)

[Open full-size map](engineering/outline/network.svg) · [Download GIS bundle](engineering/outline/gis.zip) · [Complete dossier data](engineering/outline/summary.json)

## Private railway concession

[Samawah investment proposal (PDF)](../../../../Iraq/Iraqi-Railway-Company/Proposals/Samawah.pdf) · [National comparison](../NATIONAL-BRIEF.md) · [Operating assumptions](../../../../Iraq/Iraqi-Railway-Company/README.md#driverless-service-after-2030)

![Samawah concession map](engineering/metropolitan/network.svg)

The [current proposal](engineering/metropolitan/README.md) has 3 services on 81.1 km. Of 54.4 suburban km, 39.6 km could run on fenced ground. The full line includes 4.5 km of ramps and 37.0 km of viaduct. Survey 57 crossing groups and confirm access for the 280,698 residents within a 1,300 m street walk.

At six-minute intervals, this layout saves an estimated $152.8m against the same service fully elevated at base prices. [Stops](engineering/metropolitan/stations.csv) · [Towns and changes](engineering/metropolitan/settlements.csv) · [Civil works](engineering/metropolitan/guideway.csv) · [GIS](engineering/metropolitan/network.geojson)

Build the trains locally, with six 400 kWh traction batteries per set, embedded controllers and bus components where their duty can be verified. Charge through isolated contacts at stations. At the proposed frequency, 83.9 MWp of solar and stationary storage provide 57.6% of 144.2 GWh a year. Buy 61.1 GWh from the grid. Seek 67.1 ha of equivalent solar sites. Allow for pack replacement every 3 years. [Review parts, charger limits and verification](../../../../Iraq/BATTERY.md) · [Equipment order](../../../../Iraq/Iraqi-Railway-Company/equipment.csv).

The proposed Iraqi Railway Company would open driverless service in 2032 under a 35-year concession including construction. Electronic gates and help points support one security officer at each of 32 stations during 18 hours of service. The roster allows 117 full-time security roles with relief. Each station shop has one attendant for eight hours and monitored vending afterwards. AI would help 5 office staff prepare orders, schedules and accounts. People approve payments and supervise operations.

Test 420,926 residents by opening and 21% rail use for accessible journeys before distance pricing. The [service study](../../../../Iraq/Iraqi-Railway-Company/service.csv) sizes 46 trains including spares against 46 at six-minute intervals. The busiest line needs 10 departures an hour in each direction. Validate loads, junctions, power and depot capacity.

Opening annual operating cost is estimated at **$21.18m**, compared with $23.66m for more staff on the same timetable, a **10.5%** reduction. Both cases include automation. The private bid requires $237.0m of shareholder cash and models a nominal pre-tax equity IRR of 19.46% with fares and operating prices rising 3% annually after opening. The bid assumes no public operating payment. Test 118,933 paid trips daily against a minimum of 106,018.

Test 118,933 paid journeys per day. A $1 entry fee plus $0.20 per stop and $0.20 per km gives a modelled average of $3.78. The bid allows $839.9m for construction and opening works, a 40.9% reduction against the central $1,420.5m budget. Minimum debt cover without public service payments is 1.50×. Confirm passenger and shop demand, supplier prices, land rights and approvals.

The full bid assumes construction interest is added to debt and lower payments to the second bank for two years. With 10% fewer journeys, interest paid during construction and full repayment starting at opening, test $575.6m in shareholder funds through opening. This gives 1.30× cover and 13.5% equity IRR. [Review the borrowing conditions](../../../../Iraq/FUNDING.md) and [alternative loans](../../../../Iraq/Iraqi-Railway-Company/financing.csv).

The following outline retains its original route and estimate for comparison. Use the concession map above for the current investment proposal.

## City and network

This city programme uses its exact selected mapped alignment, vehicle reference, service calculation and cost ledger. Demand, site and unit-rate assumptions support a complete outline for comparison; they do not substitute for surveys, detailed engineering or operational approval.

| Network measure | Current outline |
|---|---|
| Population context | 373,770 — retained planning input; not a demand survey |
| Selected alignment | Original |
| Route length / trackways | 57.87 km / 2 trackways |
| Lines / operational platform groups | 5 / 25 |
| Original access markers / separately costed access sites | 26 / 17 |
| Explicit interchange references | 4 |
| Fleet including reserve | 81 six-car trainsets |
| Train distance | 37,502 train-km/day; 13,688,181 /year |
| Service span | 18 h/day, 365 days/year; clock timetable not yet assigned |
| Peak demand brief | 4,000 passengers/h/direction per line — assumed, not additive network ridership |
| Planning occupancy / availability | 85% / 99% — assumptions |

Operational platform groups are counted per line. Interchange access sites and original markers are separate quantities; none is silently treated as a unique city-wide station count. Catchment and access scenarios are described below; authenticated population coverage and demand forecasts remain open.

### Lines, service and fleet

| Line | Route km | Platform groups | Headway s | One-way / circuit min | Active + reserve | Usable pphpd | Mapped termini |
|---|---|---|---|---|---|---|---|
| line-1 | 26.60 | 9 | 200 | 36.2 | 24 + 4 | 4,181 | NE terminal ↔ SW terminal |
| line-2 | 12.75 | 6 | 200 | 27.1 | 19 + 3 | 4,181 | SE terminal ↔ NW terminal |
| line-3 | 8.79 | 6 | 200 | 15.5 | 12 + 2 | 4,181 | E terminal ↔ W terminal |
| line-4 | 5.44 | 2 | 200 | 9.6 | 8 + 2 | 4,181 | NE terminal ↔ E terminal |
| line-5 | 4.28 | 2 | 200 | 5.9 | 6 + 1 | 4,181 | N terminal ↔ N terminal |

Compass termini describe mapped endpoint positions relative to the network centre; official station names require local planning. The six-car reference provides 276 normal passenger places, including wheelchair places, with no planned standing. Headway is a calculated service choice. Journey times are conditional calculations; protected signalling timetables and actual available thrust remain separate work.

[Line details and energy](engineering/outline/lines.csv) · [Station and access register](engineering/outline/stations.csv)

### Connections and access

Declared transfer graph: 1 connected line group(s): line-1, line-2, line-3, line-4, line-5. These are explicit planned connections; walking paths and accessible interchange layouts are not yet surveyed.

<details><summary>Access and catchment assumptions</summary>

Geometric access scenarios are separate from measured population coverage. Full assumptions and outputs are in the dossier data.

| Radius m | Straight line walk minutes | Station circle area sum km2 | Overlaps removed | Population coverage |
|---|---|---|---|---|
| 400.00 | 6.67 | 12.57 | False | Unestablished |
| 800.00 | 13.33 | 50.27 | False | Unestablished |

</details>

## Energy and propulsion

| Energy measure | Daily | Annual |
|---|---|---|
| Mechanical traction work | 130,002 kWh mechanical | 47.45 GWh mechanical |
| Nominal auxiliary load | 260,820 kWh | 95.20 GWh |
| Auxiliary supply including scenario charging losses | 274,547 kWh | 100.21 GWh |
| Reserve-fleet auxiliary supply scenario | See annual budget | 1.74 GWh |
| Total priced grid-supply scenario | See annual budget | 164.73 GWh |
| Physically supported total grid demand | Unestablished | Unestablished |

| Annual electricity budget | Low | Base | High |
|---|---|---|---|
| Priced supply/efficiency scenario | $10.60m | $27.27m | $80.95m |

Mechanical work is distinct from electricity purchased. The monetary electricity scenarios include declared efficiency and site-load assumptions; they do not establish a measured motor map, solar plant, storage installation or self-sufficient energy supply. Each line retains its candidate-specific launch, braking and recovery requirements in the complete record.

| Line | Propulsion research concept | Additional traction mass / car | Additional reserve / car |
|---|---|---|---|
| line-1 | Powered axle continuous research | 1,000 kg | 250 kg |
| line-2 | Station launch reference | 0 kg | 250 kg |
| line-3 | Station launch reference | 0 kg | 250 kg |
| line-4 | Station launch reference | 0 kg | 250 kg |
| line-5 | Station launch reference | 0 kg | 250 kg |

The city research configuration is separate from the selected passive reference vehicle. Onboard-traction comparisons carry their own additional mass and cost assumptions; they do not silently change that reference or establish complete installed equipment.

| Line | Motors/car / rated kW per car | Continuous feed | Required train force | Required mechanical peak | Station-fin comparison envelope | Actual force map |
|---|---|---|---|---|---|---|
| line-1 | 4 / 749.2 kW | 26.60 km | 162.9 kN | 3.26 MW | Other interface | Unestablished |
| line-2 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |
| line-3 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |
| line-4 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |
| line-5 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |

These are declared requirements and equipment hypotheses, not measured motor capability. A station-launch row retains an unselected wayside mechanism and priced equipment provision. The station-fin comparison envelope does not prescribe installed motor length or apply to an onboard-traction interface. Independent friction braking, collector/electrical protection and protected recovery remain required for every concept.

### Why some lines use a research alternative

The table retains the rejected station-only reference screen. An alternative is selected for conditional outline calculation where that reference cannot meet the declared leg; this does not prove every station-powered design impossible or qualify the replacement hardware.

| Line | Affected reference legs | Necessary-bound failure | Longest affected leg | Reference flat coast reach |
|---|---|---|---|---|
| line-1 | 1 | Coast stops before receiving zone | 5,737.6 m | 5,554.5 m |

## Civil works, depot and manufacture

| Quantity / resource | Calculated requirement |
|---|---|
| At grade route | 8.66 km |
| Bridge route | 4.34 km |
| Elevated route | 44.87 km |
| Tunnel route | 0.00 km |
| Precast span stock | 5,084 spans |
| Independent supports | 5,180 |
| Running rail | 236.77 rail-km / 14,256 t |
| Complete fastening sets | 414,353 |
| Protected at-grade crossing packages | 16 |
| Bridge runs / tunnel portals | 14 / 0 |
| Additional station track | 2,640 m |
| Access connector allowance | 80.0 m; actual accessible paths require survey |
| Pooled depot area | 57,564 m²; location and line connections require a site plan |
| Factory / civil working pattern | 2 / 2 shifts/day |

Civil classes and quantities follow the mapped scenario. Foundation capacities, bearings, erection stability, river crossings, utilities and ground conditions require site-specific design. The depot allowance includes pooled storage/workshop scope and budgeted connections; it does not identify an acquired or physically connected depot site.

### Factory capacity and make/buy

| Factory investment | Low | Base | High |
|---|---|---|---|
| Vehicle equipment, tooling and premises | $636,311 | $2.12m | $9.20m |
| Civil production campaign | $1.95m | $8.76m | $49.68m |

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
| low | make | 2 | 17,794 | 132,184 | 176,245 |
| base | make | 5 | 43,214 | 345,712 | 460,949 |
| high | make | 13 | 116,932 | 955,792 | 1,274,389 |

[Complete manufacturing routes and comparisons](engineering/outline/make_buy.csv) · [Quantities and delivery requirements](engineering/outline/delivery_requirements.csv) · [Vehicle, station and civil 3D models](../../../../../docs/engineering-models/README.md)

## Workforce and construction programme

Production and civil works use two shifts. The operating case uses 18 service hours/day and a 2-shift planning convention; named-worker rosters, shift lengths, relief and local employment requirements need an approved calendar. Extended operation can require three shifts.

| Domain / case | Covered positions per shift | Two-shift people floor | Paid person-hours | Paid FTE equivalent |
|---|---|---|---|---|
| Control room and access-site coverage / low | 19 | Unestablished | 137,313 | 68.7 |
| Vehicle production / low | 12 | 24 | Unestablished | Unestablished |
| Civil field / low | 19 | 38 | 190,827 | Unestablished |
| Civil other installation / low | 191 | 382 | 1,982,477 | Unestablished |
| Civil precast / low | 16 | 32 | 176,245 | Unestablished |
| Control room and access-site coverage / base | 38 | Unestablished | 312,075 | 156.0 |
| Vehicle production / base | 33 | 66 | Unestablished | Unestablished |
| Civil field / base | 69 | 138 | 599,595 | Unestablished |
| Civil other installation / base | 1,277 | 2,554 | 11,230,986 | Unestablished |
| Civil precast / base | 40 | 80 | 460,949 | Unestablished |
| Control room and access-site coverage / high | 76 | Unestablished | 748,980 | 374.5 |
| Vehicle production / high | 89 | 178 | Unestablished | Unestablished |
| Civil field / high | 297 | 594 | 1,662,187 | Unestablished |
| Civil other installation / high | 12,244 | 24,488 | 68,561,240 | Unestablished |
| Civil precast / high | 104 | 208 | 1,274,389 | Unestablished |

Paid FTE is a budgeting convention, distinct from simultaneous posts and named employees. Source labour and relief are already in the priced model; this staffing view does not add another payroll charge.

| Function / skills | Base coverage posts | Paid FTE | Authority / staffing boundary |
|---|---|---|---|
| Control room / dispatch / response | 4 | 16.4 | Source control/access coverage; operations authority requires separate assurance |
| Station and access-site service | 34 | 139.6 | Source access coverage; accessible assistance and local duties require roster design |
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
| Installed capital | $314.61m | $1.141bn | $6.858bn |
| Installed capital / route-km | $5.44m | $19.72m | $118.50m |
| 30-year whole-life NPV | $629.46m | $2.258bn | $13.161bn |
| Annual operating provision | $14.62m | $48.97m | $256.05m |

US dollars, 4% real discount rate, 30-year horizon. Low/base/high are assumption cases, not statistical confidence intervals. Transferred sourcing and construction rates require local calibration.

| Scope | Installed capital · base | Whole-life NPV · base |
|---|---|---|
| Rolling stock | $223.65m | $223.65m |
| Guideway | $78.62m | $78.62m |
| Stations power | $223.23m | $223.23m |
| Factory tooling | $10.88m | $10.88m |
| Construction | $511.57m | $511.57m |
| Land utilities depot | $65.45m | $65.45m |
| Fleet | $21.47m | $21.47m |
| Energy | $0 | $471.62m |
| Operations | $0 | $42.22m |
| Maintenance | $0 | $306.56m |
| Renewals | $0 | $259.52m |
| Recovery | $6.62m | $13.49m |
| Reliability | $0 | $19.59m |
| Disposal | $0 | $10.56m |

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
| City project risk contingency | $228.30m | 20.0% |
| Network delivered assembled fleet | $197.36m | 17.3% |
| Bridge special foundations deck temporary | $114.91m | 10.1% |
| Design prototypes independent review | $67.44m | 5.9% |
| Shared access and transfer complexes | $50.16m | 4.4% |

[Annual energy budget](engineering/outline/energy_budget.csv) · [Local operating inputs](engineering/outline/local_cost_inputs.csv)

### Civil classification comparison

The headline retains the mapped civil allowances. A separate alternative uses the retained WorldCover/OSM water evidence to distinguish water crossings from other bridge allowances. Dry land does not establish that a bridge is unnecessary: roads, utilities, clearances and ground conditions remain unsurveyed.

| Same-route, same-service estimate | Low | Base | High |
|---|---|---|---|
| Headline installed capital | $314.61m | $1.141bn | $6.858bn |
| Water-evidence alternative capital | $302.68m | $1.072bn | $6.293bn |
| Alternative capital / route-km | $5.23m | $18.52m | $108.74m |
| Alternative whole-life NPV | $617.51m | $2.188bn | $12.583bn |
| Included non-water obstruction reserve | $205,681 | $1.37m | $9.60m |

2.74 km of legacy bridge allowance is represented as elevated construction plus an explicit obstruction reserve in this alternative. 1 water/civil interface holds require investigation. The reserve is a provisional estimate, not evidence that the crossing work is fully sized. Historical evidence revision: `a0389044828f`. This comparison does not select a new alignment, civil design or physical baseline.

### Passenger receipts and funding scenarios

The following sensitivities use explicitly assumed daily demand profiles, average trip length, transfers, paid-trip collection and fares. They are calculated planning scenarios, not surveyed ridership or an approved financing plan. Import origin and financing source are distinct: no local/import share or foreign-turnkey saving is asserted without an evidenced procurement allocation.

| Demand sensitivity | Assumed annual paid trips | Fare US$ | Annual receipts | Operating balance | 30-year receipts less costs NPV | Post-grace DSCR |
|---|---|---|---|---|---|---|
| 50% | 53.89m | 0.25 | $13.47m | $-35.50m | $-2.025bn | -0.48 |
| 50% | 53.89m | 0.50 | $26.95m | $-22.03m | $-1.792bn | -0.30 |
| 50% | 53.89m | 1.00 | $53.89m | $4.92m | $-1.326bn | 0.07 |
| 75% | 80.84m | 0.25 | $20.21m | $-28.76m | $-1.909bn | -0.39 |
| 75% | 80.84m | 0.50 | $40.42m | $-8.55m | $-1.559bn | -0.12 |
| 75% | 80.84m | 1.00 | $80.84m | $31.87m | $-860.50m | 0.43 |
| 100% | 107.79m | 0.25 | $26.95m | $-22.03m | $-1.792bn | -0.30 |
| 100% | 107.79m | 0.50 | $53.89m | $4.92m | $-1.326bn | 0.07 |
| 100% | 107.79m | 1.00 | $107.79m | $58.82m | $-394.52m | 0.80 |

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
| low | $220.23m | $94.38m | $20.36m |
| base | $799.04m | $342.45m | $73.88m |
| high | $4.800bn | $2.057bn | $443.86m |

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
| [Current outline record](../../../../../docs/design-engine/city-atlas/cities/samawah.json.gz) | Same-candidate service, costs and selected geometry |
| [Geographic source](city.json) / [context](map-context.json.gz) | Planning inputs and attribution |

```sh
python -m engineering.city_reports.publication publish
python -m engineering.city_reports.publication verify
```

A recalculated local study can be opened, edited and exported in the Workbench. The published city page remains bound to the selected published outline until regenerated.

[Earlier city source dossier](https://github.com/modernecotech/OpenSourceRail/tree/205e8dc158c83fcdc2dca9ceb8bad0a7e8b3f61e/cities/catalogue/west-asia/Iraq/Samawah) preserves the former reports and downloads under their own vehicle, energy and finance assumptions. Those results are not used as current evidence.

<details><summary>Candidate and calculation identities</summary>

| Identity | Value |
|---|---|
| city_input_id | `dd952bf0526a58894757dee67031894cece6cd4fc45c074d711a8c76188405de` |
| cost_evaluation_id | `37d2ac8f1ac1292aa6f1a4bc35becb993742330832887250218a39ffa3cedb83` |
| outline_evaluation_id | `37cb5fc92112ea327fb8b4d5201c76395ea1a73900c788997681f5149169c301` |
| research_configuration_id | `64dca7e285e4ff67d02ae6ce01f0e9bd0636b449446366c80ec24afdda8b2346` |
| seed_id | `8d343ef7ec8aac7d82104e8cdd97935713d3c19dd8d041efcefcf57b0f460e09` |
| selected_alignment_id | `317f7bae29b3ff764ce52c34ce1637ea426327ba465424ef8dc7738e3783fc35` |
| selected_alignment_kind | `original` |
| selection_id | `e56fd43277b64a1c40a30bc2f6c04b74498263b6e3945a6889b01af6f4394803` |
| service_evaluation_id | `0c2f876fd840cb2eb11692cbd0dad8be7c4829584cbb3d7c5505646bd0241439` |
| source_result_sha256 | `bee707267aa25890dd3500507f5861da710a8e6f74a14b1cce0d8b2df306787c` |

Atlas packet `0d4e9e2197cb6127aa4e6dca3a0192a5a95fde5c869e62a7bbf55535f63e3b80`. Physical reference `756a68870162f7559b052b05c9b201728c9f448e3bb61114f287848c02f2d3a3`.

</details>

[Project introduction](../../../../../README.md) · [Current engineering](../../../../../docs/design-engine/current/README.md)

[Earlier Line 1 native model and animation](https://github.com/modernecotech/OpenSourceRail/blob/205e8dc158c83fcdc2dca9ceb8bad0a7e8b3f61e/cities/catalogue/west-asia/Iraq/Samawah/engineering/digital-twin/README.md) remains available as source history with its original configuration.
