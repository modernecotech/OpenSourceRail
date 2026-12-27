# Baghdad metropolitan railway

The active proposal has three rings, four cross-Tigris trunks and one urban service. Trains from Basmaya, Nahrawan and Tajiyat continue across the city. Route, fleet, supply, construction and cost quantities come from the same planning candidate.

<!-- current housing budget -->

**Current metropolitan planning case.** 350.25 km of distinct mapped guideway, 700.51 running-track km and 256 station sites. The base installed planning allowance is **US$17.53bn**. Standard casting, haul and erection account for 2.82 million paid hours. [Quantities, labour and costs](METROPOLITAN-DELIVERY.md) · [Network and map](METROPOLITAN-NETWORK.md)

<!-- end current housing budget -->

[![The active Baghdad network with three rings, four cross-Tigris trunks and the Airport](maps/baghdad-metropolitan-network.png)](METROPOLITAN-NETWORK.md)

[Illustrated proposal](Baghdad-Metro-Proposal.pdf) · [Proposal source](PROPOSAL.md) · [Route and station GIS](maps/baghdad-metropolitan-network.geojson) · [Passenger and layout comparisons](THREE-RING-STUDY.md)

[Iraqi Railway Company investment proposal](../Iraq/Iraqi-Railway-Company/Investment-plan.pdf) · [Private concession costs across Iraq](../Iraq/README.md) · [Mid-Euphrates plan](../Iraq/Mid-Euphrates/README.md)

## Private concession alternative

[Baghdad’s 35-year bid (PDF)](../Iraq/Iraqi-Railway-Company/Proposals/Baghdad.pdf) · [Compare Iraqi concessions](../catalogue/west-asia/Iraq/NATIONAL-BRIEF.md)

The 2036 scenario covers the eight active services and 256 station sites. It tests driverless operation, electronic gates, one security officer at each station during service and 15 office roles with AI assistance. Annual operating cost is projected at $691.80m against $720.17m with more staff. The original $256m annual station allowance has no payroll breakdown. Check for overlap before using these estimates.

**Priority for first-line studies.** Project 11.92 million residents to opening. Test 23% rail use among journeys within reach. The [private service plan](../Iraq/Iraqi-Railway-Company/service.csv) needs 492 trains including 65 spares, up from 227. Test 25 trains per hour on the busiest routes and 100.52 million train-km a year. The public timetable below retains its original scope. At a $3.16 mean opening fare, the trial assumes 4,432,766 paid trips daily against a minimum of 3,318,406. With fares and operating prices rising 3% annually, $4.990bn of shareholder cash could earn 22.31% nominal pre-tax IRR without public operating payments. Flat prices yield 19.56%. Frozen fares with rising costs yield 18.58%. Validate demand and cost before award. These figures cover the complete network and overlap the public account.

## Building and operating the railway

| Review | Live evidence |
|---|---|
| Viaduct and street works | Recurring **20 m U-girders on shared piers**. Terminal yards feed inward-moving gantries on suitable open lines. The curved-stock register identifies standard bays, short closures, paired curves and interfaces that need individual designs. [Stock, yard and procurement basis](engineering/mechanical/civil/LIVE-STOCK.md) · [Shifts and estimates](METROPOLITAN-DELIVERY.md) |
| Train and accessible stations | Six powered-wheel cars and protected conductor collection form the costing reference. Check doors, platform gaps, propulsion, braking and evacuation against actual geometry and duty. [Vehicle and station interfaces](TRAIN-AND-STATION.md) |
| Local fabrication and repair | Price the same vehicle and civil components across suppliers. Verify installed mass, fixtures, measured cycle times, clearance, inspection and local repair. [Rapid vehicle workcells](engineering/prototype/rapid-production/README.md) · [CAD assembly films, renders and workplans](../../docs/assets/assembly-animations/GUIDE.md) |
| Service and supply | The network estimate uses a six-minute costing offer. The **17.46 km Airport** screening case has its own timetable, power alternatives and electrical duty. The paired 30-minute comparison completes 72 scheduled trips. [Airport route and power results](engineering/simulation/AUDIT-RESULTS.md) · [Digital reference and controls replay](engineering/simulation/PROJECT-REFERENCE.md) |
| Procurement and cost | Request matching scope, local content, installed prices, inspected capacity and lifecycle prices. The metropolitan estimate includes annual operation and renewals. Construction funding dates and bridge prices require project evidence. [Delivery and lifecycle accounts](METROPOLITAN-DELIVERY.md) · [Matching supplier returns](PROCUREMENT.md) |

## How Baghdad enters the national accounts

[Iraq’s national study](https://github.com/modernecotech/cylinder_seal/tree/main/national) uses the full eight-service proposal in every portfolio. The [city catalogue](../catalogue/README.md) counts 278 line platform packages across 256 distinct station sites. Several services can share a site. The Airport opening experiment and earlier layout comparisons are separate studies.

| Period | Assumed commitments in the twelve-year construction case |
|---|---|
| 2027–2038 | Spread the installed allowance equally over twelve years. [Each year’s local orders](https://github.com/modernecotech/EcoCollect/blob/main/studies/city-twins-r2/metropolitan/results/annual.csv) use 13,580 workshop hours. At [1,600 hours per worker-year](https://github.com/modernecotech/cylinder_seal/blob/main/national/industry.py), that leaves about 8.5 fewer full-time equivalents for other projects. |
| 2039–2046 | Allow 46.02 million train-km, 978.28 GWh of grid electricity and US$486.18m in operations per year before fares and renewals. |
| 2047–2051 | [EcoCollect extends the city account](https://github.com/modernecotech/EcoCollect/blob/main/national/extend_city.py) using each year’s metropolitan schedule. The current district keeps its 2046 assumptions. |
| 2053 | Two renewals fall due in operating year 15. Signalling and brake systems plus grid electronics cost US$766.77m together. This first renewal falls beyond the national comparison ending in 2051. |

**Count the railway once.** In [EcoCollect’s integrated account](https://github.com/modernecotech/EcoCollect/blob/main/studies/city-twins-r2/results/baghdad-integrated.csv), select `metro_12y` and `current`. [Cylinder Seal](https://github.com/modernecotech/cylinder_seal/blob/main/national/finance.py) assigns rail capital to public investment and the remaining city cash to services. Adding the railway estimate again would double the capital charge. The [power allocation](https://github.com/modernecotech/EcoCollect/blob/main/national/physical.py) includes trains and records hosting in essential demand. The annual grid allowance alone cannot establish that trains run on time during shortages.

**Check the figures.** From the OpenSourceRail root, run the following commands. The first reads the [published case](metropolitan-network.json) and reports costs in millions of US dollars. City cash columns ending in `_usd` use dollars.

```bash
python3 -B cities/Baghdad/national_reference.py
python3 -B -m unittest discover -s tests -p test_baghdad_national_reference.py
```

With all five repositories side by side and the [pinned commits](https://github.com/modernecotech/cylinder_seal/blob/main/national/inputs/snapshots.json) available locally, run `python3 -B ../cylinder_seal/national/sync_inputs.py` to verify the shared inputs without refreshing them.

## Check a proposed change

The route reader accepts an edited GeoJSON. Change or withdraw any line and compare walking access, transfers, fleet and spending against the active proposal. Before publishing a changed specification, run the repository coherence check and regenerate the affected outputs.

```sh
./osr design railway baghdad-network --check
./osr design railway baghdad-three-rings --layout revised.geojson --output build/baghdad-layout-trial
./osr coherence
```

[Map sources](maps/README.md) · [Verification and standards](../../docs/certification/README.md) · [Published releases](../../docs/releases/v0.7.2/README.md)
