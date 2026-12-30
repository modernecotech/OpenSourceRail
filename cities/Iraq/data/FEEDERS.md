# Neighbourhood minibuses and rail journeys

[Read the Baghdad decision on page 7](../Iraqi-Railway-Company/Investor-brief.pdf#page=7) · [Explore the feeder map](Iraq_Feeder_Planner.html) · [Phase 1 funding](../Baghdad-stages/README.md)

Budget **$100 a day per station** for a complete 12-hour duty. Buy fuel, drivers, insurance, accessible vehicles, maintenance and spare cover in one contract. Quotes and site checks are outstanding. For Phase 1 in Baghdad, 147 of 171 stations have a return route in this search. Keep all $6.2m in the yearly budget. An extra 22,629 paid rail journeys per day would leave $9.6m a year at maturity before changes to train service.

Download the HTML and open it locally in a modern browser with gzip decompression. It contains the city layers and every route. It opens on Baghdad Phase 1 with two-way route checks and one duty per station. The other railways and service options are separate comparisons. Inspect the station before testing prices. The calculator recomputes bus duties and contributions. It shows financing only when the inputs match a published cash model. Vehicle duties cover a day of service. Contracted spare vehicles are additional.

## What one minibus can earn

A 14-seat vehicle can run 24 circuits in 12 hours. That gives 672 seat legs a day. Cap expected boardings at 250 and check peak loading. Allow 1.10 feeder legs per linked trip, 85% genuinely additional demand and 95% collection. That gives 183.5 incremental paid journeys a day. At $2.00 and 350 sales days this brings $128,466 for $36,500 spent, or **$91,966** at maturity. Break-even needs 53 paid journeys a day, or 87 on a mature basis for first-year cover after ramp-up.

## Can a passenger get back home?

The original study supplied on 29 December 2026 identified 4,320 routes. This includes 2,966 in the 19 city and regional networks. Four overlapping openings and orders account for the balance. Of 1,016 first choices in full networks, 758 have flags. 908 miss the cycle at 15 km/h and 873 miss it with 20-second stops. These tests overlap.

- **Initial** reproduces the outward-only comparison on the original scope. Keep it for checking the supplied analysis.
- **Return** searches afresh in both directions, including nearer turnarounds. It finds 3,948 candidate pairs, 2,725 in full networks. It uses the active station lines, revised staffing and provision for reserves. Compare allocations within one cost basis. The difference between Initial and Return also includes changes to prices, service and funding.
- Inspect [routes and warnings](stations.csv), [vehicle assignments](duties.csv), [daily budgets](supply.csv), [rail capacity](line-checks.csv) and [transfer penalties](connections.csv). Drive the route at peak, confirm traffic restrictions, measure wheelchair boarding, kerb space, crossings and crowding. Replace straight-line pickup distances with surveyed paths. No route here is authorised.

## Separate full Baghdad network, including suburbs

Set aside 20% of the peak working fleet as reserve trains for Baghdad. Keep these sets in the maintenance and battery rotation.

At the full network midpoint, 2,500,000 paid trips imply 2,631,579 linked journeys before collection and 3,289,474 boardings after transfers. The [vehicle diagram](baghdad-runs.csv) assigns 300 trainsets to both directions over 18 hours, including 3,240 one-way runs and complete ring circuits. Buy 360 in all. [Spare alternatives](baghdad-fleet.csv) carry the extra rolling stock, depot and renewal costs. Check [loads by period](baghdad-loads.csv) and retest T03 with only 11.9 seconds of recovery above the minimum. Depot movements, junction conflicts and delay recovery still need a working timetable.

Serve the 152 viable outer sites first, then place remaining vehicles by marginal additional trips. At 15% uptake of the weighted walk market, this yields **1,321,530 paid trips** with 1.087x cover at $2.00 and no shops. The 1,178,470-trip gap to the commercial target needs evidence. A partner plan needs $16.1m a year from other sources. [The network trials](networks.csv) price that exposure separately.

## Compare one concession at a time

These are changes at $2.00 per paid fare. The margin is incremental rail receipts less bus costs. It excludes a larger railway or extra trains. The commercial plans pay for the entire station budget and already include feeder riders in their demand. Never add this income again. Central Euphrates replaces the individual Najaf, Karbala and Hillah proposals.

| Concession | Sites served | Annual budget | Extra paid trips/day | Annual margin |
|---|---:|---:|---:|---:|
| Baghdad | 187 / 291 | $10.6m | 47,450 | $22.6m |
| Amarah | 34 / 36 | $1.3m | 3,855 | $1.4m |
| Baqubah | 19 / 20 | $0.7m | 2,144 | $0.8m |
| Basra | 58 / 72 | $2.6m | 8,990 | $3.7m |
| Diwaniyah | 24 / 25 | $0.9m | 3,138 | $1.3m |
| Duhok | 19 / 25 | $0.9m | 2,250 | $0.7m |
| Erbil | 38 / 54 | $2.0m | 4,911 | $1.5m |
| Fallujah | 33 / 35 | $1.3m | 3,969 | $1.5m |
| Hillah | 38 / 41 | $1.5m | 5,344 | $2.2m |
| Karbala | 38 / 45 | $1.6m | 5,473 | $2.2m |
| Kirkuk | 42 / 49 | $1.8m | 5,741 | $2.2m |
| Kut | 24 / 28 | $1.0m | 3,405 | $1.4m |
| Mosul | 48 / 56 | $2.0m | 7,632 | $3.3m |
| Najaf | 37 / 40 | $1.5m | 5,726 | $2.5m |
| Nasiriyah | 22 / 27 | $1.0m | 3,631 | $1.6m |
| Ramadi | 25 / 26 | $0.9m | 2,900 | $1.1m |
| Samawah | 30 / 32 | $1.2m | 3,364 | $1.2m |
| Sulaymaniyah | 34 / 41 | $1.5m | 4,984 | $2.0m |
| Mid-Euphrates | 140 / 156 | $5.7m | 17,997 | $6.9m |

[Commercial accounts](concessions.csv) · [Survey sections only](openings.csv) · [Slower or dearer services](stress.csv) · [Feeder options on the same loans](stages.csv). Use the [commercial delivery account](../Baghdad-stages/README.md) for current costs and debt service.

## Reproduction and attribution

[Input policy](../feeders.toml) records the supplied archive digest, street and behavioural assumptions. [Basis](basis.json) binds each result to its railway geometry. Run `python3 -m cities.Iraq.publish --feeder-kit` to create `build/iraq-extracts/Iraq_Feeder_Model.zip`. The ZIP includes the two GeoJSON collections, station layouts, source extracts, annual cash ledgers and calculation tables. Run against this repository for the shared railway models and pinned population and street data. Rebuild geometry after changing a source layout or street input. Verify with `python3 -m cities.Iraq.feeder_geography --check` and `python3 -m cities.Iraq.publish --check` from the root.

© OpenStreetMap contributors, ODbL 1.0. WorldPop 2026 Iraq population, University of Southampton, CC BY 4.0. [Map attribution and licence](https://www.openstreetmap.org/copyright) · [WorldPop](https://www.worldpop.org/) · [Regional transport context](https://www.comcec.org/wp-content/uploads/2024/10/23transportwg.pdf#page=54) · [World Bank transport report](https://thedocs.worldbank.org/en/doc/3796dcd4fed2450027cd39a5992adeca-0060072025/original/GFDT-Annual-Report-2024.pdf#page=30). These sources do not establish price, conversion, or a commitment from an operator.
