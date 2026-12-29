# Baghdad metropolitan railway

The active proposal has three rings, four cross-Tigris trunks and one urban service. Trains from Basmaya, Nahrawan and Tajiyat continue across the city. Route, fleet, supply, construction and cost quantities come from the same planning candidate.

<!-- current housing budget -->

**Public planning reference.** 350.25 km of distinct mapped guideway, 700.51 running-track km and 256 station sites. The national accounts use an installed allowance of **US$17.53bn**. Standard casting, haul and erection account for 2.82 million paid hours. [Quantities, labour and costs](METROPOLITAN-DELIVERY.md) · [Network and map](METROPOLITAN-NETWORK.md)

<!-- end current housing budget -->

[![The active Baghdad network with three rings, four cross-Tigris trunks and the Airport](maps/baghdad-metropolitan-network.png)](METROPOLITAN-NETWORK.md)

[Illustrated proposal](Baghdad-Metro-Proposal.pdf) · [Proposal source](PROPOSAL.md) · [Route and station GIS](maps/baghdad-metropolitan-network.geojson) · [Passenger and layout comparisons](THREE-RING-STUDY.md)

[Iraqi Railway Company investment proposal, pages 1–30](../Iraq/Iraqi-Railway-Company/Investment-plan.pdf#page=1) · [Private concession costs across Iraq](../Iraq/README.md) · [Mid-Euphrates plan](../Iraq/Mid-Euphrates/README.md)

## Private concession alternative

Investors would form the **Iraqi Railway Company** to seek a 35-year Baghdad concession. Each 1% share would require a commitment of **$11.16m** including $2.90m for year one. The model projects a 16.96% nominal annual equity return before tax. Investors could lose capital.

**[Baghdad Stage 1](../Iraq/Baghdad-stages/README.md)** would connect outer districts and two city rings. Build 152.9 km and 109 stations. Order 135 six-car battery trains, with 112 in service at peak and 23 spare. Trains would run every 5 minutes in each direction.

**Opening sequence.** T03 and M09 could open after month 42 from financial close, then M15 after month 48. Both rings need track connections to T03 and its two proposed outer depots. Secure the sites and train paths and demonstrate cooling, backup power and safety before opening.

**Revenue.** At maturity the plan assumes 625,140 daily paid trips, including 16,568 from station minibuses. It counts $2.00 per ride over 350 equivalent days a year. Shops and advertising could bring additional profit.

**Capital.** [Installed cost](../Iraq/COSTS.md) is $1,949.6m. The [budget through opening](../Iraq/FUNDING.md) is $2,166.4m including formation, reserves and financing. Shareholders would supply $1,116.3m, including $289.9m due in year one. If the full development budget is spent and credited, shareholders would pay $288.4m of fresh cash at close and $826.4m over the next three calls.

**Loans.** A bank could lend $414.0m with a UK Export Finance guarantee. That is [85% of the proposed $487.1m export contract](../Iraq/FUNDING.md#what-does-the-85-cover). With $636.0m from Iraqi banks, the two loans would cover 53.9% of installed cost.

**First decision.** Release up to $150,000 for legal and formation work within a $1.5m, 90-day programme. Verify journeys, land, prices and loan terms. The concession and financing remain subject to agreement.

[30-page investor brief](../Iraq/Iraqi-Railway-Company/Investor-brief.pdf) · [Shareholder cash flow](../Iraq/Iraqi-Railway-Company/Baghdad-capital.xlsx) · [Route dates](../Iraq/Baghdad-stages/routes.csv)

[Full Baghdad network](concession/README.md) includes these three lines. [Compare the plans and staffing budgets](PROPOSAL.md#could-a-private-operator-deliver-the-service). The municipal estimates below use the separate [public planning design](METROPOLITAN-NETWORK.md).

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
