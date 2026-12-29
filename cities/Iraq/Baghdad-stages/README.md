# Baghdad Stage 1 delivery and cash flow

[Investor brief](../Iraqi-Railway-Company/Investor-brief.pdf) · [Cash workbook](../Iraqi-Railway-Company/Baghdad-capital.xlsx) · [Funding terms](../FUNDING.md) · [Production and pay](PRODUCTION.md)

The proposed 35-year concession starts at financial close. Fund the three lines together. Build the depots, factory, guideway, stations and power system in parallel. Open T03 and M09 together, then M15. Each line requires independent approval.

## When could passengers travel?

![Stage 1 with streets, the Tigris and stations](network.svg)

| Line | km | Stops | Trains in use | With spares | Bays to check | Earliest month |
|---|---:|---:|---:|---:|---:|---:|
| M09 | 52.03 | 46 | 42 | 51 | 299 | 42 |
| T03 | 73.16 | 43 | 48 | 58 | 215 | 42 |
| M15 | 27.70 | 24 | 22 | 26 | 162 | 48 |

The 109 stations include interchanges. At peak, trains run every 300 seconds. Across the three lines, 112 trains cover both directions and 23 provide reserve. 39.8 km can follow protected ground-level routes subject to crossing and drainage checks. Baghdad has no tunnels in this plan.

## How will trains reach a depot?

Seek two sites beside ground-level T03 towards Khan Bani Saad. The proposed yards, workshops and access require **11.87 ha** in total. The route study identifies places to inspect. Ownership, occupation, road access, ground conditions and the final track layout remain unverified.

| Location to survey | Distance along T03 from Al Nasr Wal Salam | Possible function |
|---|---:|---|
| 33.457° N, 44.556° E | 59.7 km | Dispatch trains for the two rings |
| 33.562° N, 44.556° E | 71.5 km | Dispatch trains for T03 |

The budget allows for **two depot tracks and two curves between lines**. The eastern passenger interchanges near km 45.24 and 41.20 locate the enquiry. A crossing on the map does not let a train change lines. Require protected turnouts, suitable gradients, clearances, rescue paths and a timed plan to move the trains before releasing construction funds.

The estimate includes $7.1m directly for four connections, signals and six main-line switches. The depot equipment allowance already covers three connections. The additional cost after project allowances is $2.4m. Confirm actual lengths against the provisional 600 m per connection. The extra links do not add passenger route kilometres.

The desktop check along T03 projects each yard 510 m along the track to its near edge. It uses the tangent over 25 m each side of the turnout and offsets of 175 m left and 175 m right, respectively. The coordinates are rounded survey leads. The plots may be occupied. Check road access, land rights and relocation impacts.

Allow 1 return trip per working train each day. This amounts to 2,064,613 empty train-km a year. For T03, allow half the trains to start at each end. Charge these kilometres at the service average for power and maintenance, with grid purchases for all additional electricity. With upkeep on the extra equipment this adds $2.4m a year. Check the starting positions, energy, battery rotation and replacement costs against an actual operating schedule.

Confirm underground services, survey the soil and resolve 676 structural bays. Allow six months to commission each line. Demonstrate braking, evacuation, power during outages, cooling and accessible transfers before service.

[Route dependencies](routes.csv) · [Construction teams](construction.csv) · [Track handovers](handover.csv) · [Train deliveries](production.csv) · [Minibus connections](../data/FEEDERS.md)

## How is the work paid for?

The installed estimate is **$1,949.6m** in 2026 US dollars. Allow another $216.8m for formation, financing and reserves. The requirement through opening is **$2,166.4m**. Shareholders would commit $1,116.3m together, paying $289.9m for year one. Banks would have to lend $1,050.0m. Secure all commitments before placing orders.

| Year from close | Equity call | Per 1% stake | Loans drawn | Works | Fares |
|---|---:|---:|---:|---:|---:|
| 1 | $289.9m | $2.90m | $12.4m | $253.7m | $0.0m |
| 2 | $424.1m | $4.24m | $58.0m | $474.8m | $0.0m |
| 3 | $261.4m | $2.61m | $509.8m | $751.3m | $0.0m |
| 4 | $141.0m | $1.41m | $469.8m | $469.8m | $66.5m |

These are selected cash movements in millions. Shareholders subscribe at the beginning of each year. Year two continues paying for the same three routes. Before M15 opens, allow 60% of ramped fares on released lines. Early fares depend on the safety approvals. Follow the [quarterly movements](quarterly.csv) for timing, fees, reserves and cash carried forward.

The revenue projection assumes 625,140 paid journeys per day, with feeders, at an average $2.00. Shops, advertising and other commercial income are excluded from the cash available to repay loans. At minimum, cash available for debt payments is 1.512 times the amount due. With 10% fewer trips and 25% less solar yield coverage is 1.3001, just above the 1.30 minimum. The loan is sized to this constraint.

## Which records belong to this proposal?

Read `first` in [plan.json](plan.json) and `first only` in [annual cash](annual.csv), [loans](facilities.csv), [investor returns](subscriptions.csv) [quarterly lender exposure](lenders.csv) and [funding ratios](tests.csv). [Cost changes](revisions.csv), [installed items](bills.csv), [renewals](renewals.csv) and [labour](labour-order.csv) separate the orders. For [equipment details](configurations.csv) use `Order1` and `resilient`.

In these files, `anchor` means the first annual call for each order and `partner` the subsequent calls. Both come from the same shareholder group. `start_investor` covers the entire Stage 1 group. Use `all` for the consolidated equity account. The earlier budget is a comparison only. In [the risk calculations](finance-tests.csv), filter for `Order1` and `proposed`. Under `joint cost delay`, `irr` assumes all calls are rescheduled before signing. The `after_two_calls` columns preserve the first two payments. Read the annual calls from left to right in millions. These views assume identical revised credit and total equity.

A possible extension is recorded separately under `with_extension` or `two closes`. It needs its own decision. The [GIS file](network.geojson) marks those routes with stage 2. The [component checks](DELIVERY.md), [quote tool](Quote-check.html) and [earlier engineering account](reference/README.md) retain the original scope for comparison and supplier enquiries.
