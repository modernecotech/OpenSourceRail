# Iraq study data

For the **three-line Baghdad investment**, use the [Stage 1 ledger and delivery plan](../Baghdad-stages/README.md). The files here describe independent networks, feeder tests and cost comparisons. Identify the network and service before using a figure.

| Question | Evidence |
|---|---|
| What is the route? | [Maps and book chapters](../Iraqi-Railway-Company/README.md#individual-proposals), [lengths by structure](guideway.csv), [methods](../METROPOLITAN.md) |
| Can the trains carry the demand? | [Demand](demand.csv), [service by line](service.csv), [staffing](staffing.csv) |
| Can neighbourhoods reach stations? | [Minibus analysis](FEEDERS.md), [offline city maps](Iraq_Feeder_Planner.html), [street checks](stations.csv) |
| How does speed change construction? | [Interactive bend study](Speed-and-cost.html), [operating tests](speed-tests.csv), [curve limits](turn-limits.csv), [girder orders](deck-orders.csv) |
| What would the company buy? | [Cost basis](../COSTS.md), [equipment](equipment.csv), [origin targets](origin-budget.csv), [battery tests](../BATTERY.md) |
| Where could it trade? | [Land rights](land-concession.csv), [candidate commercial sites](commercial-sites.csv) |
| Could a complete network pay? | [Independent accounts](independent.csv), [annual flows](annual.csv), [investment](investor-capital.csv), [shareholder cash](investor-cash.csv) |
| What is the loan risk? | [Financing](financing.csv), [loan payments](loan-cash.csv), [thresholds](funding-thresholds.csv), [sensitivity tests](scenarios.csv) |

## How to read a full-network account

These 19 cases use separate concessions. Select one network and the `independent` case. Keep the same physical design and time period when comparing sensitivities. The [full assumptions](accounts.json) and [source data](../plan.toml) identify the inputs.

### Complete networks

- **Travel.** Allow 2.4 journeys per resident per day. Check destinations within 1300 metres of walking. Model up to 30 trains per hour per direction. Check capacity at 1.2 times demand. Count paid journeys once through transfers. The 2.5 million daily trips for the full Baghdad network include suburban and feeder passengers.
- **Distance and fares.** Cap long journeys at 25 km within the same fraction of line length as local trips. The first distance charge adds $0.05 per km. Other city rates appear in [the individual accounts](independent.csv).
- **Income.** Check 100 m blocks under elevated structures. Leave at least 15 m each side of local obstacles and more around junctions, stations and water. The operator uses 0.25 of each developed block. Compare net earnings with matched leases. Allow 1800 hours per full-time employee per year.
- **Funding.** These networks assume a debt share of 80% of installed works, with a second loan over 20 operating years. Compare full repayments and any public support on the last page of each [proposal](../Iraqi-Railway-Company/Investment-plan.pdf#page=31). From opening apply 3% per year to fares and operating costs. The matched frozen fares comparison keeps only prices paid by riders flat.
- **Purchasing.** The [origin exercise](../origin.toml) sets a UK target of 20% of each proposed export package. This includes 1 percentage point for test fixtures, calibration and diagnostics. Suppliers must document the origin of each lot. The [earlier financing record](pilot-financing.json) retains separate terms.

### How to read the comparisons

The matched prior bid holds geometry fixed. Its Baghdad assumptions were 5800 passengers per hour per direction and 0.2 of a line per boarding. Central Euphrates used 0.65 of peak traffic between rush hours. Another comparison combines 10% fewer journeys with reducing debt to 65% of installed works. This needs more equity. The [short sections](../First-lines/README.md) provide survey locations and have no independent depot access.

## Rebuild or share

Use the commands in the [engineering method](../METROPOLITAN.md). `python3 -m cities.Iraq.publish --check` rebuilds the published files and checks the [source and output record](manifest.json). The book has 378 pages. Generate city chapters and the GIS package only when needed with `python3 -m cities.Iraq.publish --extract all` and `python3 -m cities.Iraq.publish --feeder-kit`. Files go under `build/iraq-extracts/`.

The [previous publication](https://github.com/modernecotech/OpenSourceRail/tree/5a20e5c8c1781d397c0f38702b2f59b0b7441205/cities/Iraq) preserves the original [partner comparison and earlier workbooks](https://github.com/modernecotech/OpenSourceRail/tree/5a20e5c8c1781d397c0f38702b2f59b0b7441205/cities/Iraq/Iraqi-Railway-Company), [short-route reports](https://github.com/modernecotech/OpenSourceRail/tree/5a20e5c8c1781d397c0f38702b2f59b0b7441205/cities/Iraq/First-lines), [component drawings and supplier checks](https://github.com/modernecotech/OpenSourceRail/tree/5a20e5c8c1781d397c0f38702b2f59b0b7441205/cities/Iraq/Baghdad-stages), [reserve review](https://github.com/modernecotech/OpenSourceRail/tree/5a20e5c8c1781d397c0f38702b2f59b0b7441205/cities/Iraq/Reserves) and [feeder pack](https://github.com/modernecotech/OpenSourceRail/tree/5a20e5c8c1781d397c0f38702b2f59b0b7441205/cities/Iraq/Feeders). Those prices and schedules describe their original cases.
