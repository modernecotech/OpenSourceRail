# Kut — railway design and city programme

**IQ · Calculated outline complete · Class C estimates · Physical verification pending**

[City index](../../../README.md) · [National programme](../NATIONAL-BRIEF.md) · [Interactive map](../../../../../docs/workbench/current/index.html?outlineCity=kut) · [Planning workspace](../../../../../docs/workbench/planning/index.html?city=kut) · [Methods and assumptions](../../../../../docs/design-engine/city-dossiers/README.md)

![Kut current calculated railway network with operational platforms and geographic context](engineering/outline/network.svg)

[Open full-size map](engineering/outline/network.svg) · [Download GIS bundle](engineering/outline/gis.zip) · [Complete dossier data](engineering/outline/summary.json)

## Private railway concession

[Kut investment proposal (PDF)](../../../../Iraq/Iraqi-Railway-Company/Proposals/Kut.pdf) · [National comparison](../NATIONAL-BRIEF.md) · [Operating assumptions](../../../../Iraq/Iraqi-Railway-Company/README.md#driverless-service-after-2030)

![Kut concession map](engineering/metropolitan/network.svg)

The [current proposal](engineering/metropolitan/README.md) has 3 services on 69.1 km. Of 40.5 suburban km, 34.3 km could run on fenced ground. The full line includes 1.5 km of ramps and 33.3 km of viaduct. Survey 55 crossing groups and confirm access for the 306,856 residents within a 1,300 m street walk.

At six-minute intervals, this layout saves an estimated $151.7m against the same service fully elevated at base prices. [Stops](engineering/metropolitan/stations.csv) · [Towns and changes](engineering/metropolitan/settlements.csv) · [Civil works](engineering/metropolitan/guideway.csv) · [GIS](engineering/metropolitan/network.geojson)

Build the trains locally, with six 400 kWh traction batteries per set, embedded controllers and bus components where their duty can be verified. Charge through isolated contacts at stations. At the proposed frequency, 74.4 MWp of solar and stationary storage provide 57.9% of 127.8 GWh a year. Buy 53.8 GWh from the grid. Seek 59.5 ha of equivalent solar sites. Allow for pack replacement every 3 years. [Review parts, charger limits and verification](../../../../Iraq/BATTERY.md) · [Equipment order](../../../../Iraq/Iraqi-Railway-Company/equipment.csv).

The proposed Iraqi Railway Company would open driverless service in 2032 under a 35-year concession including construction. Electronic gates and help points support one security officer at each of 28 stations during 18 hours of service. The roster allows 103 full-time security roles with relief. Each station shop has one attendant for eight hours and monitored vending afterwards. AI would help 5 office staff prepare orders, schedules and accounts. People approve payments and supervise operations.

Test 461,727 residents by opening and 21% rail use for accessible journeys before distance pricing. The [service study](../../../../Iraq/Iraqi-Railway-Company/service.csv) sizes 43 trains including spares against 43 at six-minute intervals. The busiest line needs 10 departures an hour in each direction. Validate loads, junctions, power and depot capacity.

Opening annual operating cost is estimated at **$22.57m**, compared with $24.56m for more staff on the same timetable, a **8.1%** reduction. Both cases include automation. The private bid requires $253.2m of shareholder cash and models a nominal pre-tax equity IRR of 17.62% with fares and operating prices rising 3% annually after opening. The bid assumes no public operating payment. Test 131,934 paid trips daily against a minimum of 125,464.

Test 131,934 paid journeys per day. A $1 entry fee plus $0.20 per stop and $0.20 per km gives a modelled average of $3.45. The bid allows $898.1m for construction and opening works, a 27.2% reduction against the central $1,234.0m budget. Minimum debt cover without public service payments is 1.39×. Confirm passenger and shop demand, supplier prices, land rights and approvals.

The full bid assumes construction interest is added to debt and lower payments to the second bank for two years. With 10% fewer journeys, interest paid during construction and full repayment starting at opening, test $647.8m in shareholder funds through opening. This gives 1.30× cover and 12.4% equity IRR. [Review the borrowing conditions](../../../../Iraq/FUNDING.md) and [alternative loans](../../../../Iraq/Iraqi-Railway-Company/financing.csv).

The following outline retains its original route and estimate for comparison. Use the concession map above for the current investment proposal.

## City and network

This city programme uses its exact selected mapped alignment, vehicle reference, service calculation and cost ledger. Demand, site and unit-rate assumptions support a complete outline for comparison; they do not substitute for surveys, detailed engineering or operational approval.

| Network measure | Current outline |
|---|---|
| Population context | 410,000 — retained planning input; not a demand survey |
| Selected alignment | Original |
| Route length / trackways | 53.05 km / 2 trackways |
| Lines / operational platform groups | 5 / 19 |
| Original access markers / separately costed access sites | 19 / 15 |
| Explicit interchange references | 4 |
| Fleet including reserve | 65 six-car trainsets |
| Train distance | 34,377 train-km/day; 12,547,630 /year |
| Service span | 18 h/day, 365 days/year; clock timetable not yet assigned |
| Peak demand brief | 4,000 passengers/h/direction per line — assumed, not additive network ridership |
| Planning occupancy / availability | 85% / 99% — assumptions |

Operational platform groups are counted per line. Interchange access sites and original markers are separate quantities; none is silently treated as a unique city-wide station count. Catchment and access scenarios are described below; authenticated population coverage and demand forecasts remain open.

### Lines, service and fleet

| Line | Route km | Platform groups | Headway s | One-way / circuit min | Active + reserve | Usable pphpd | Mapped termini |
|---|---|---|---|---|---|---|---|
| line-1 | 22.16 | 6 | 200 | 28.7 | 20 + 3 | 4,181 | NW terminal ↔ SE terminal |
| line-2 | 7.00 | 4 | 200 | 10.8 | 9 + 2 | 4,181 | N terminal ↔ S terminal |
| line-3 | 13.67 | 4 | 200 | 16.9 | 12 + 2 | 4,181 | E terminal ↔ NW terminal |
| line-4 | 6.23 | 3 | 200 | 10.1 | 8 + 2 | 4,181 | E terminal ↔ N terminal |
| line-5 | 4.00 | 2 | 200 | 5.3 | 6 + 1 | 4,181 | NW terminal ↔ W terminal |

Compass termini describe mapped endpoint positions relative to the network centre; official station names require local planning. The six-car reference provides 276 normal passenger places, including wheelchair places, with no planned standing. Headway is a calculated service choice. Journey times are conditional calculations; protected signalling timetables and actual available thrust remain separate work.

[Line details and energy](engineering/outline/lines.csv) · [Station and access register](engineering/outline/stations.csv)

### Connections and access

Declared transfer graph: 1 connected line group(s): line-1, line-2, line-3, line-4, line-5. These are explicit planned connections; walking paths and accessible interchange layouts are not yet surveyed.

<details><summary>Access and catchment assumptions</summary>

Geometric access scenarios are separate from measured population coverage. Full assumptions and outputs are in the dossier data.

| Radius m | Straight line walk minutes | Station circle area sum km2 | Overlaps removed | Population coverage |
|---|---|---|---|---|
| 400.00 | 6.67 | 9.55 | False | Unestablished |
| 800.00 | 13.33 | 38.20 | False | Unestablished |

</details>

## Energy and propulsion

| Energy measure | Daily | Annual |
|---|---|---|
| Mechanical traction work | 121,893 kWh mechanical | 44.49 GWh mechanical |
| Nominal auxiliary load | 207,900 kWh | 75.88 GWh |
| Auxiliary supply including scenario charging losses | 218,842 kWh | 79.88 GWh |
| Reserve-fleet auxiliary supply scenario | See annual budget | 1.45 GWh |
| Total priced grid-supply scenario | See annual budget | 139.60 GWh |
| Physically supported total grid demand | Unestablished | Unestablished |

| Annual electricity budget | Low | Base | High |
|---|---|---|---|
| Priced supply/efficiency scenario | $8.93m | $23.11m | $69.50m |

Mechanical work is distinct from electricity purchased. The monetary electricity scenarios include declared efficiency and site-load assumptions; they do not establish a measured motor map, solar plant, storage installation or self-sufficient energy supply. Each line retains its candidate-specific launch, braking and recovery requirements in the complete record.

| Line | Propulsion research concept | Additional traction mass / car | Additional reserve / car |
|---|---|---|---|
| line-1 | Powered axle continuous research | 1,000 kg | 250 kg |
| line-2 | Station launch reference | 0 kg | 250 kg |
| line-3 | Powered axle continuous research | 1,000 kg | 250 kg |
| line-4 | Station launch reference | 0 kg | 250 kg |
| line-5 | Station launch reference | 0 kg | 250 kg |

The city research configuration is separate from the selected passive reference vehicle. Onboard-traction comparisons carry their own additional mass and cost assumptions; they do not silently change that reference or establish complete installed equipment.

| Line | Motors/car / rated kW per car | Continuous feed | Required train force | Required mechanical peak | Station-fin comparison envelope | Actual force map |
|---|---|---|---|---|---|---|
| line-1 | 4 / 749.2 kW | 22.16 km | 162.9 kN | 3.26 MW | Other interface | Unestablished |
| line-2 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |
| line-3 | 4 / 749.2 kW | 13.67 km | 162.9 kN | 3.26 MW | Other interface | Unestablished |
| line-4 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |
| line-5 | 0 / 0.0 kW | 0.00 km | 156.1 kN | 3.12 MW | 316.5 m | Unestablished |

These are declared requirements and equipment hypotheses, not measured motor capability. A station-launch row retains an unselected wayside mechanism and priced equipment provision. The station-fin comparison envelope does not prescribe installed motor length or apply to an onboard-traction interface. Independent friction braking, collector/electrical protection and protected recovery remain required for every concept.

### Why some lines use a research alternative

The table retains the rejected station-only reference screen. An alternative is selected for conditional outline calculation where that reference cannot meet the declared leg; this does not prove every station-powered design impossible or qualify the replacement hardware.

| Line | Affected reference legs | Necessary-bound failure | Longest affected leg | Reference flat coast reach |
|---|---|---|---|---|
| line-1 | 2 | Coast stops before receiving zone | 6,150.7 m | 5,554.5 m |
| line-3 | 1 | Coast stops before receiving zone | 6,752.8 m | 5,554.5 m |

## Civil works, depot and manufacture

| Quantity / resource | Calculated requirement |
|---|---|
| At grade route | 6.96 km |
| Bridge route | 19.23 km |
| Elevated route | 26.86 km |
| Tunnel route | 0.00 km |
| Precast span stock | 4,702 spans |
| Independent supports | 4,906 |
| Running rail | 212.20 rail-km / 12,777 t |
| Complete fastening sets | 371,358 |
| Protected at-grade crossing packages | 9 |
| Bridge runs / tunnel portals | 49 / 0 |
| Additional station track | 0 m |
| Access connector allowance | 0.0 m; actual accessible paths require survey |
| Pooled depot area | 45,916 m²; location and line connections require a site plan |
| Factory / civil working pattern | 2 / 2 shifts/day |

Civil classes and quantities follow the mapped scenario. Foundation capacities, bearings, erection stability, river crossings, utilities and ground conditions require site-specific design. The depot allowance includes pooled storage/workshop scope and budgeted connections; it does not identify an acquired or physically connected depot site.

### Factory capacity and make/buy

| Factory investment | Low | Base | High |
|---|---|---|---|
| Vehicle equipment, tooling and premises | $636,311 | $1.90m | $8.19m |
| Civil production campaign | $1.83m | $8.22m | $46.94m |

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
| low | make | 2 | 16,457 | 122,252 | 163,003 |
| base | make | 5 | 39,967 | 319,736 | 426,315 |
| high | make | 13 | 108,146 | 883,976 | 1,178,635 |

[Complete manufacturing routes and comparisons](engineering/outline/make_buy.csv) · [Quantities and delivery requirements](engineering/outline/delivery_requirements.csv) · [Vehicle, station and civil 3D models](../../../../../docs/engineering-models/README.md)

## Workforce and construction programme

Production and civil works use two shifts. The operating case uses 18 service hours/day and a 2-shift planning convention; named-worker rosters, shift lengths, relief and local employment requirements need an approved calendar. Extended operation can require three shifts.

| Domain / case | Covered positions per shift | Two-shift people floor | Paid person-hours | Paid FTE equivalent |
|---|---|---|---|---|
| Control room and access-site coverage / low | 17 | Unestablished | 122,859 | 61.4 |
| Vehicle production / low | 10 | 20 | Unestablished | Unestablished |
| Civil field / low | 18 | 36 | 177,717 | Unestablished |
| Civil other installation / low | 247 | 494 | 2,558,634 | Unestablished |
| Civil precast / low | 16 | 32 | 163,003 | Unestablished |
| Control room and access-site coverage / base | 34 | Unestablished | 279,225 | 139.6 |
| Vehicle production / base | 26 | 52 | Unestablished | Unestablished |
| Civil field / base | 64 | 128 | 558,229 | Unestablished |
| Civil other installation / base | 2,092 | 4,184 | 18,407,350 | Unestablished |
| Civil precast / base | 40 | 80 | 426,315 | Unestablished |
| Control room and access-site coverage / high | 68 | Unestablished | 670,140 | 335.1 |
| Vehicle production / high | 72 | 144 | Unestablished | Unestablished |
| Civil field / high | 277 | 554 | 1,547,125 | Unestablished |
| Civil other installation / high | 23,284 | 46,568 | 130,385,508 | Unestablished |
| Civil precast / high | 104 | 208 | 1,178,635 | Unestablished |

Paid FTE is a budgeting convention, distinct from simultaneous posts and named employees. Source labour and relief are already in the priced model; this staffing view does not add another payroll charge.

| Function / skills | Base coverage posts | Paid FTE | Authority / staffing boundary |
|---|---|---|---|
| Control room / dispatch / response | 4 | 16.4 | Source control/access coverage; operations authority requires separate assurance |
| Station and access-site service | 30 | 123.2 | Source access coverage; accessible assistance and local duties require roster design |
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
| Installed capital | $342.92m | $1.457bn | $10.035bn |
| Installed capital / route-km | $6.46m | $27.46m | $189.16m |
| 30-year whole-life NPV | $601.55m | $2.375bn | $15.342bn |
| Annual operating provision | $12.18m | $40.70m | $213.71m |

US dollars, 4% real discount rate, 30-year horizon. Low/base/high are assumption cases, not statistical confidence intervals. Transferred sourcing and construction rates require local calibration.

| Scope | Installed capital · base | Whole-life NPV · base |
|---|---|---|
| Rolling stock | $192.45m | $192.45m |
| Guideway | $71.96m | $71.96m |
| Stations power | $144.40m | $144.40m |
| Factory tooling | $10.12m | $10.12m |
| Construction | $956.68m | $956.68m |
| Land utilities depot | $56.75m | $56.75m |
| Fleet | $18.00m | $18.00m |
| Energy | $0 | $399.67m |
| Operations | $0 | $37.77m |
| Maintenance | $0 | $241.52m |
| Renewals | $0 | $201.12m |
| Recovery | $6.62m | $13.49m |
| Reliability | $0 | $17.96m |
| Disposal | $0 | $13.48m |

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
| Bridge special foundations deck temporary | $490.64m | 33.7% |
| City project risk contingency | $291.40m | 20.0% |
| Network delivered assembled fleet | $158.37m | 10.9% |
| Design prototypes independent review | $86.21m | 5.9% |
| Shared access and transfer complexes | $44.73m | 3.1% |

[Annual energy budget](engineering/outline/energy_budget.csv) · [Local operating inputs](engineering/outline/local_cost_inputs.csv)

### Civil classification comparison

The headline retains the mapped civil allowances. A separate alternative uses the retained WorldCover/OSM water evidence to distinguish water crossings from other bridge allowances. Dry land does not establish that a bridge is unnecessary: roads, utilities, clearances and ground conditions remain unsurveyed.

| Same-route, same-service estimate | Low | Base | High |
|---|---|---|---|
| Headline installed capital | $342.92m | $1.457bn | $10.035bn |
| Water-evidence alternative capital | $248.49m | $909.47m | $5.585bn |
| Alternative capital / route-km | $4.68m | $17.14m | $105.27m |
| Alternative whole-life NPV | $506.80m | $1.823bn | $10.780bn |
| Included non-water obstruction reserve | $1.27m | $8.46m | $59.21m |

16.92 km of legacy bridge allowance is represented as elevated construction plus an explicit obstruction reserve in this alternative. 0 water/civil interface holds require investigation. The reserve is a provisional estimate, not evidence that the crossing work is fully sized. Historical evidence revision: `a0389044828f`. This comparison does not select a new alignment, civil design or physical baseline.

### Passenger receipts and funding scenarios

The following sensitivities use explicitly assumed daily demand profiles, average trip length, transfers, paid-trip collection and fares. They are calculated planning scenarios, not surveyed ridership or an approved financing plan. Import origin and financing source are distinct: no local/import share or foreign-turnkey saving is asserted without an evidenced procurement allocation.

| Demand sensitivity | Assumed annual paid trips | Fare US$ | Annual receipts | Operating balance | 30-year receipts less costs NPV | Post-grace DSCR |
|---|---|---|---|---|---|---|
| 50% | 53.89m | 0.25 | $13.47m | $-27.23m | $-2.142bn | -0.29 |
| 50% | 53.89m | 0.50 | $26.95m | $-13.75m | $-1.909bn | -0.15 |
| 50% | 53.89m | 1.00 | $53.89m | $13.19m | $-1.443bn | 0.14 |
| 75% | 80.84m | 0.25 | $20.21m | $-20.49m | $-2.026bn | -0.22 |
| 75% | 80.84m | 0.50 | $40.42m | $-279,140 | $-1.676bn | -0.00 |
| 75% | 80.84m | 1.00 | $80.84m | $40.14m | $-977.45m | 0.43 |
| 100% | 107.79m | 0.25 | $26.95m | $-13.75m | $-1.909bn | -0.15 |
| 100% | 107.79m | 0.50 | $53.89m | $13.19m | $-1.443bn | 0.14 |
| 100% | 107.79m | 1.00 | $107.79m | $67.09m | $-511.47m | 0.71 |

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
| low | $240.04m | $102.87m | $22.19m |
| base | $1.020bn | $437.10m | $94.30m |
| high | $7.025bn | $3.011bn | $649.50m |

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
| [Current outline record](../../../../../docs/design-engine/city-atlas/cities/kut.json.gz) | Same-candidate service, costs and selected geometry |
| [Geographic source](city.json) / [context](map-context.json.gz) | Planning inputs and attribution |

```sh
python -m engineering.city_reports.publication publish
python -m engineering.city_reports.publication verify
```

A recalculated local study can be opened, edited and exported in the Workbench. The published city page remains bound to the selected published outline until regenerated.

[Earlier city source dossier](https://github.com/modernecotech/OpenSourceRail/tree/205e8dc158c83fcdc2dca9ceb8bad0a7e8b3f61e/cities/catalogue/west-asia/Iraq/Kut) preserves the former reports and downloads under their own vehicle, energy and finance assumptions. Those results are not used as current evidence.

<details><summary>Candidate and calculation identities</summary>

| Identity | Value |
|---|---|
| city_input_id | `e05d58da0e639227a60b0f001ba4d523da996c173269ffbfadd57d6ce9ce24cc` |
| cost_evaluation_id | `84a165d426a55d07fbb1619f84de70357caaeab2cd4caaf2d95d4532ef717070` |
| outline_evaluation_id | `692644ded9ad56c99690a7778963f8843bb6f823c8d1534583ba989eb95fb422` |
| research_configuration_id | `444a7a8665662ba6ae3d5a7580de074c06f0a51fd9146119216efe322bdbb7ab` |
| seed_id | `06481d867d1e7434f3cadce23783707fa5e5b08daba84431c23f330aa7d6e4f0` |
| selected_alignment_id | `3dc0d65bc7a7e9ac6dd21309fc795e31d0dad62641b96c1703aad60b0cb8505d` |
| selected_alignment_kind | `original` |
| selection_id | `e56fd43277b64a1c40a30bc2f6c04b74498263b6e3945a6889b01af6f4394803` |
| service_evaluation_id | `f6dceef1ba57660f2bd30ac2af895040fa033650b17eec74d1e5b74823988dc7` |
| source_result_sha256 | `e320595531185907988f92db3e866bd779129e06db8f5513efd4c14b9513b86e` |

Atlas packet `f3a1ee6bea6085ff2b3b98280c4d7c37ff8d20c5f80a515e1198afaf34a50184`. Physical reference `756a68870162f7559b052b05c9b201728c9f448e3bb61114f287848c02f2d3a3`.

</details>

[Project introduction](../../../../../README.md) · [Current engineering](../../../../../docs/design-engine/current/README.md)
