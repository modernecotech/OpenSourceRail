# Baghdad’s eight-line vision and the first four lines

[Investor brief](../Iraqi-Railway-Company/Investor-brief.pdf) · [Capital workbook](../Iraqi-Railway-Company/Baghdad-capital.xlsx) · [Funding terms](../FUNDING.md) · [Production and pay](PRODUCTION.md)

Protect **455.9 km and 291 stations** for three rings, four through routes and a local link. Seek a 35-year concession from financial close. **Phase 1** would finance four complete lines, including the depot connections and a train factory. Start all four together. Seek permission to open T01, T03 and M09 after month 45, with T02 following after month 48. Basmaya is funded from the start.

![Seven cross-city and circular services and one local link in Baghdad. The coloured routes form Phase 1 and grey routes complete the city plan.](network.svg)

| Investment | Complete routes | Route km | Station sites | Residents within 1.3 km on foot |
|---|---|---:|---:|---:|
| Phase 1 | M09, T01, T02, T03 | 262.0 | 171 | 2,920,831 |
| Later additions | M15, M16, T04, U01 | +193.9 | +120 | +2,140,290 |
| Full Baghdad vision | All eight | 455.9 | 291 | 5,061,121 |

## Where could passengers travel in Phase 1?

- **T01** runs between the Baghdad airport forecourt and Nahrawan. Check the secure onward connection to the terminal. The mapped Nahrawan centre is a 795 m walk from a stop.
- **T02** serves Basmaya (Bismayah) on the way to Al Hafriyah. Check the 1,041 m walking route from the mapped centre and provide feeder connections.
- **T03** serves Abu Ghraib between Al Nasr Wal Salam and Khan Bani Saad. Its nearest stop is 22 m from the mapped town point.
- **M09** links the through routes at five interchanges. Change at the ring to reach another line on one fare. Only one interchange connects T01. Plan a replacement bus service for interruptions there.

The through routes share no stops with each other. The [walking survey](walks.json) compares the earlier three lines with each single ring that can connect all three through routes. The last row adds a second ring. Count each station and resident once per option. These are mapped paths and places, subject to field checks. They measure access, not ticket sales.

| Routes compared | km | Stations | Interchanges | Residents within 1.3 km | Destinations |
|---|---:|---:|---:|---:|---:|
| M09 + M15 + T03 | 152.9 | 109 | 4 | 2,457,739 | 2,427 |
| M09 + T01 + T02 + T03 | 262.0 | 171 | 5 | 2,920,831 | 2,649 |
| M15 + T01 + T02 + T03 | 237.7 | 149 | 5 | 1,999,430 | 2,302 |
| M16 + T01 + T02 + T03 | 280.5 | 184 | 4 | 3,003,758 | 2,460 |
| M09 + M15 + T01 + T02 + T03 | 289.7 | 190 | 10 | 3,168,674 | 3,173 |

M09 brings the most residents within reach per kilometre among the four-line options. M15 is shorter and adds central connections. M16 reaches more residents overall but requires a longer alignment. Protect both rings, the north–south T04 and U01 now, with separate financing later.

### What can a passenger reach?

The [illustrated trip](../Iraqi-Railway-Company/Investor-brief.pdf#page=4) starts at the mapped centre of Abu Ghraib. Board T03 towards Khan Bani Saad. Change at the western interchange (T03 km 29.34) and take clockwise M09 two stops to `M09-A19500`. Walk to Imamain Al-Kadhimain Medical City. Allow 5 minutes of waiting, 2 minutes to change, 2 for station entry and exit and one $2.00 fare. If the same road trip takes 60 minutes this would save 17.7 minutes. No road time has been measured.

| Start marker | Destination marker | Trains | Approach + exit, metres | On train, min | Total, min | Slower walk, min |
|---|---|---|---:|---:|---:|---:|
| Abu Ghraib | Imamain Al-Kadhimain Medical City | T03 to M09 | 22 + 139 | 31.0 | 42.3 | 43.6 |
| Abu Ghraib | Al Nahrain University College of Medicine | T03 to M09 | 22 + 168 | 31.0 | 42.7 | 44.3 |
| Al-Adil | Baghdad International Airport | M09 to T01 | 645 + 169 | 31.3 | 51.7 | 58.4 |
| al-Kadhimiya | College of Fine Arts - Theatre | T02 | 1,001 + 348 | 10.3 | 33.5 | 44.8 |

The first two hospital-area trips are possible with T03 and M09. Phase 1 adds the airport and theatre journeys. The clock includes intermediate stops, an average half-headway wait at each boarding, a 60-second entry and exit each and 120 seconds per change. Walk at 1.2 m/s or 0.75 m/s. Verify kerbs, stairs, lifts, private roads, point-to-street joins and airport security. The airport time stops at the map marker. Add home access, any minibus wait and the actual trip to the gate in fieldwork.

**Distinct destinations in 30 / 45 / 60 minutes** include walking alone when faster. A shared stop or another route to the same place never creates another destination.

| Origin | Two lines | Three lines | Phase 1 | All eight |
|---|---:|---:|---:|---:|
| Abu Ghraib | 7 / 166 / 499 | 7 / 166 / 646 | 7 / 166 / 553 | 7 / 212 / 866 |
| Al-Adil | 121 / 733 / 1,466 | 121 / 752 / 1,971 | 121 / 850 / 2,077 | 121 / 959 / 3,064 |
| Al-Kadhimiya | 135 / 492 / 1,179 | 135 / 492 / 1,413 | 140 / 719 / 1,693 | 140 / 820 / 2,988 |

Citywide, changing from three lines to four puts 746 new destinations within a station walk and takes 524 out. M15 helps trips from Abu Ghraib into the centre. T01 and T02 open different markets. At the slower walking pace only 337 destinations remain within an hour of Abu Ghraib in Phase 1. Count actual passenger movements in both directions on workdays, Fridays, holidays and event days, including transfers. Prioritise measured time saved per dollar alongside ticket revenue.

[Mapped paths](../data/journey-walks.json.gz) use the dated Baghdad street network, © OpenStreetMap contributors, ODbL. Times are estimates. For timing, assumptions and point identifiers see `founding.journeys` in [the model](plan.json). With the retained layers available, verify streets and the two power lines from the project root with `.venv/bin/python -m cities.Iraq.journey_geography --check cities/Iraq/data/journey-walks.json.gz`.

## How much railway should the founders study?

FAY Engineering Consultant’s 30 December 2026 discussion paper reviewed the [29 December three-line proposal](https://github.com/modernecotech/OpenSourceRail/blob/71bb69a3e023e38098803a976d6de8b7990933fb/cities/Iraq/Baghdad-stages/plan.json). That edition needed $2,166.4m including $1,116.3m of equity and projected 16.96% before tax. Retain Baghdad as the starting point. A short Hillah line would spread the factory, control and maintenance costs over fewer journeys.

The **four-line proposal** reaches all four priority destinations. Before choosing the scope of detailed feasibility, compare two independent ways to start smaller. Each has its own commitments, walks, minibus assignments, crew schedule, maintenance, solar supply, renewal savings and loan sizing. All use the same 35-year concession, five-minute peaks, $2.00 collected fare, 350 equivalent days, labour premiums and zero income from sales in shops or public support.

| Contract | km | Stations | Trains | Paid trips per mature day | Trips per day per $1m funded | Installed | Through opening | Equity | Nominal equity IRR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| T03 + M09 | 125.2 | 87 | 108 | 533,050 | 306 | $1,549.0m | $1,741.4m | $820.1m | 18.40% |
| T03 + M09 + M15 | 152.9 | 109 | 135 | 625,140 | 288 | $1,951.6m | $2,167.5m | $1,122.4m | 16.90% |
| Phase 1 | 262.0 | 171 | 224 | 750,958 | 229 | $3,059.5m | $3,279.3m | $2,294.3m | 12.25% |

| Contract | Export credit | Iraqi loan | Year one equity | Lowest annual cover | Joint stress | First six months under stress | Quarter 18 cash gap |
|---|---:|---:|---:|---:|---:|---:|---:|
| T03 + M09 | $330.4m | $591.0m | $232.9m | 1.508× | 1.3009× | 1.2961× | $3.5m |
| T03 + M09 + M15 | $414.1m | $631.0m | $290.0m | 1.513× | 1.3004× | 1.2951× | $5.3m |
| Phase 1 | $670.0m | $315.0m | $439.4m | 1.555× | 1.3007× | 1.2923× | $14.3m |

Stress holds loans fixed while paid trips fall 10% and solar output falls 25%. Retain the previous quarter’s surplus, agree draw rules and ask lenders when the covenant applies. The separate [fare and timing review](../FUNDING.md) shows the four-line cash risks. None of these amounts is an offer of credit.

**Funding two lines alone differs from opening two first.** With two, commit only to T03 and M09. Keep two suburban sites on T03 and connections for the ring. Open after month 42 if approved. With three, both start together, but sign for M15 before construction and target its opening after month 48. Deferring M15 saves $426.0m in upfront financing including $302.3m in equity. The smaller railway gives up 92,090 paid trips a day.

The two-line comparison keeps the 42 assembly bays of the three-line factory to bring fares forward. Buying 34 bays would save $8.1m installed but push sales to month 48, with a modelled 18.26% equity return. Both buy 108 trains. The comparison counts early service at a reduced ramp until the four-year funding period ends. It pays running costs and renewal deposits throughout early service. Do not count a future city order to fill the factory.

For the figures reviewed by FAY use the historical link above. In [plan.json](plan.json) read `first` for the offer, `founding.alternatives` for the comparisons and `founding.evidence` for the priced works and dated cash. `Ready` is the faster two-line programme, `TwoLines` the smaller factory, `ThreeLines` the revised reference and `Order1` Phase 1. Each needs its own demand and operating proof.

## When could passengers travel?

| Line | km | Stops | Trains in use | With spares | Bays to check | Earliest month |
|---|---:|---:|---:|---:|---:|---:|
| T01 | 51.29 | 33 | 38 | 46 | 244 | 45 |
| T03 | 73.16 | 43 | 48 | 58 | 215 | 45 |
| M09 | 52.03 | 46 | 42 | 51 | 299 | 45 |
| T02 | 85.50 | 54 | 58 | 69 | 254 | 48 |

The 171 stations include interchanges. At peak, trains run every 300 seconds. Across the four lines, 186 trains cover both directions and 38 provide reserve. 100.0 km can follow protected ground-level routes subject to crossing and drainage checks. Baghdad has no tunnels in this plan.

## How will trains reach a depot?

Seek three sites beside protected ground-level track outside the centre. The working tracks, workshops and rail links require **18.68 ha**. The plot search covers **24.31 ha** including spare space within each rectangle and the access roads. Neither figure includes the train factory.

| Site | Approximate centre | Turnout km | Offset m | Trains incl. spares | Bays | Access road m |
|---|---|---:|---:|---:|---:|---:|
| A on T01 | 33.3424° N, 44.5503° E | 36.00 | -175 | 75 | 8 | 50 |
| B on T02 | 33.0867° N, 44.7215° E | 71.15 | -125 | 69 | 7 | 550 |
| C on T03 | 33.4566° N, 44.5565° E | 58.96 | +175 | 80 | 8 | 250 |

The desktop check projects each yard 510 m along the track to its near edge on T01 and T03. Use 380 m for T02. The direction follows the tangent over 25 m each side of the turnout. Positive offsets lie to the left looking towards increasing kilometres. The rectangles include space beyond the measured track and workshop areas. Confirm track fans, train clearance, emergency access and safe walkways.

**Site B on T02.** The initial search at km 83.76 overlapped mapped farmland. Inspect km 71.15 first. The alternative plot avoids that field, with a 400 kV line about 47 m from the plot and approach. The mapped road to Route 6 crosses the railway and a second high-voltage line. Survey both crossings, seasonal water, occupation, ownership and the load capacity of the existing road. The estimate allows for the new road link. Utility relocation, third-party road upgrades and compensation need local prices.

[The land map](../Iraqi-Railway-Company/Investor-brief.pdf#page=13) shows the 327 mapped crossing groups, 3 railway crossings away from passenger interchanges and the requested plots. Site B’s road reaches [T02 at km 69.863](../../Baghdad/concession/crossings.csv) and crosses a [400 kV line](https://www.openstreetmap.org/way/1194914044). The [other line](https://www.openstreetmap.org/way/385870477) passes close to the plot. Check easements, safe clearances and diversion costs with the owners.

| Subject | Evidence or approval to request | Status |
|---|---|---|
| Corridor | Request right of way and street crossings from the city and road authorities | Pending |
| Depots | Verify ownership, occupation, access and compensation for A, B and C | Pending |
| Utilities | Seek utility owner drawings, clearances and a priced diversion agreement | Pending |
| Factory | Locate assembly works, test track and casting sites before title checks | Pending |
| Solar | Identify roof rights and any additional land and grid connection | Pending |
| Airport | Secure forecourt access and an agreed route to the terminal | Pending |

Request rent-free use for the concession term. Agree public compensation duties, utility diversions and the cost of temporary land, return standards and commercial rights in writing. The preliminary rectangles in `founding.land` are for inspection. No title, cadastral boundary or clearance has been confirmed.

Allow $0.5m directly for roads and $10.5m for **three depot leads, two connecting curves, signals and 21 main-line turnouts**. At each of the 7 places where a connection meets a running line, price one turnout, a two-turnout crossover and additional signalling to allow return movements. The depot equipment allowance covers 4 rail links. The net extra for rail connections after project allowances is $4.4m. Confirm the provisional 600 m per link. These tracks add no passenger route kilometres.

A shared passenger platform does not let trains switch lines. Each M09 working train needs a path to and from its assigned yard. Allow 24 via T01 at km 11.70 and 18 via T03 at km 45.24. Split the working trains equally between clockwise and anticlockwise runs at each yard. Verify gradients, turnouts, reversals, separation from passenger services, signalling and rescue arrangements.

Allow 1 return trip per working train each day. Position half the through trains at each end. This allows 4,509,021 empty train-km a year. Apply the service average for running costs and charge all extra electricity at the grid rate. With upkeep this adds $5.1m a year. Check starting positions, depot capacity, energy, battery rotation and replacements against a timed operating plan.

### Can every train get home and out again?

**A completely empty passenger line leaves too little time.** Allow 120 seconds between empty trains as a trial. Keep 188 passenger departures each way from 06:00 to 23:54. The last T03 train arrives about 111 minutes after midnight. With all passengers off the trunk, two separate waves for returns and launches would already overrun by **35.5 minutes** at C, before setting any time aside for maintenance.

| Contract | Depot | Leave depot | Pass turnout each way | Clear minutes | Spare minutes | Move earlier or later per wave | At turnout alone |
|---|---|---:|---:|---:|---:|---:|---:|
| Two lines | C on T03 | 48 | 66 / 24 | 249.2 | -35.7 | 24 | 11 |
| Two lines | D on T03 | 42 | 42 / 24 | 249.2 | +40.6 | 5 | 0 |
| Three lines | C on T03 | 48 | 88 / 24 | 249.2 | -123.7 | 46 | 33 |
| Three lines | D on T03 | 64 | 64 / 24 | 249.2 | -47.4 | 27 | 16 |
| Phase 1 | A on T01 | 62 | 43 / 19 | 274.8 | +4.3 | 14 | 0 |
| Phase 1 | B on T02 | 58 | 29 / 29 | 225.7 | -27.2 | 22 | 0 |
| Phase 1 | C on T03 | 66 | 42 / 24 | 249.2 | -35.5 | 24 | 0 |
| All eight | A on T01 | 62 | 43 / 19 | 274.8 | +4.3 | 14 | 0 |
| All eight | B on T02 | 66 | 37 / 29 | 225.7 | -59.2 | 30 | 0 |
| All eight | C on T03 | 66 | 108 / 24 | 249.2 | -198.6 | 65 | 53 |
| All eight | D on T03 | 66 | 66 / 24 | 249.2 | -50.3 | 28 | 18 |
| All eight | E on T04 | 67 | 41 / 26 | 237.4 | -39.7 | 25 | 0 |

Read the two flows in the direction of decreasing and increasing route kilometres at the depot. They include trains passing from other depots. Reverse them overnight for returns. Clear minutes run from the last arrival to the next first departure. Spare minutes subtract the two shortest possible waves. Negative means a shortfall even with no maintenance. On each lead and running rail count the gaps between trains, adding the shortest approach and the shortest onward trip at 72 km/h. Ignore stops and acceleration, so the result favours the railway.

The last two columns protect **60 minutes** for work and split the remaining time equally between waves. Each shows a minimum number of moves per wave needing another slot or place to wait. The first keeps the whole trunk empty of passengers. The second allows passenger service elsewhere and checks only trains heading towards lower kilometres at that turnout and their returns. The cases overlap. Do not add them.

At C there are at most 284.1 minutes between the last passenger train away from the low end and the first one towards it. Allow for the depot lead and one gap from each passenger train. At most 55 returns and 55 launches fit around the work period. Even this local test displaces at least 11 moves each way with two lines and 33 with three. Sharing M09 between two depots in Phase 1 eases this particular constraint.

**Require a 24-hour timetable before committing capital.** Try returning some trains after the evening peak and sending others out between passenger departures. Check conflicts at both ends of the curves, overnight charging, rescue, terminal occupancy and first departures in both directions. Retain all passenger trips. Price any new protected stabling, crossovers or added empty running before relying on the returns. No additional sites or operating rights are assumed. See `founding.overnight` in [plan.json](plan.json).

**Check the spare trains by depot.** T02 has passenger interchanges with M09 but no connecting track to another yard. Site B has 69 trains for 58 duties and 11 spares. If 12 of the 23 unavailable trains in the disruption study were at B, T02 would fall one train short even though the fleet as a whole has enough. Test the local maintenance plan and reduced service before relying on the spare fleet.

**Prove the first departures.** In one dispatch of the working fleet, up to 43 empty trains would use the same stretch of T01 in one direction and 42 on T03. Agree how to reach the first stations, make the return trips and leave time for track maintenance.

Confirm underground services, survey the soil and resolve 1012 structural bays. Allow six months to commission each line. Demonstrate braking, evacuation, power during outages, cooling and accessible transfers before service.

[Route dependencies](routes.csv) · [Construction teams](construction.csv) · [Track handovers](handover.csv) · [Train deliveries](production.csv) · [Minibus connections](../data/FEEDERS.md)

## How is the work paid for?

The installed estimate is **$3,059.5m** in 2026 US dollars. Allow another $219.8m for formation, financing and reserves. The requirement through opening is **$3,279.3m**. Shareholders would commit $2,294.3m together, paying $439.4m for year one. Banks would have to lend $985.0m. Secure all commitments before placing orders.

| Year from close | Equity call | Per 1% stake | Loans drawn | Works | Fares |
|---|---:|---:|---:|---:|---:|
| 1 | $439.4m | $4.39m | $20.1m | $399.5m | $0.0m |
| 2 | $655.5m | $6.56m | $93.8m | $741.1m | $0.0m |
| 3 | $872.7m | $8.73m | $328.3m | $1,180.0m | $0.0m |
| 4 | $326.8m | $3.27m | $542.8m | $738.8m | $39.5m |

These are selected cash movements in millions. Shareholders subscribe at the beginning of each year. Year two continues paying for the same four routes. Before T02 opens, allow 60% of ramped fares on released lines. Early fares depend on the safety approvals. Follow the [quarterly movements](quarterly.csv) for timing, fees, reserves and cash carried forward.

The revenue projection assumes 750,958 paid journeys per day, with feeders, at an average $2.00. Shops, advertising and other commercial income are excluded from the cash available to repay loans. At minimum, cash available for debt payments is 1.555 times the amount due. With 10% fewer trips and 25% less solar yield coverage is 1.3007, just above the 1.30 minimum. The loan is sized to this constraint.

## When should the other four lines follow?

Reserve their corridors from day one. The model also checks an expansion financed one year after the first close using the same fare and demand assumptions. The change in value to all shareholders is **-$13.7m** discounted at 12%. The extra commitment falls short of that target. Revisit the timing and seek verified demand, scope and credit terms before a new share issue. The separate [metropolitan study](../../Baghdad/concession/README.md) explores mature service and commercial activity across the full city. Its passengers and income cannot be added to this offer.

The extra rings would also concentrate empty trains on T03. One dispatch of the full working fleet sends 108 trains from km 58.96 towards km 48.27 on that line. A three-hour window would allow only 100 seconds per train before any margin for crossings or passenger trains. Compare staggered starts, overnight stabling and additional connections. This example is a planning check. The train paths remain unproved.

## Which records belong to this proposal?

Read `first` in [plan.json](plan.json) and `first only` in [annual cash](annual.csv), [loans](facilities.csv), [investor returns](subscriptions.csv), [quarterly lender exposure](lenders.csv) and [funding ratios](tests.csv). [Cost changes](revisions.csv), [installed items](bills.csv), [renewals](renewals.csv) and [labour](labour-order.csv) separate the orders. For [equipment details](configurations.csv) use `Order1` and `resilient`.

In these files, `anchor` means the first annual call for each order and `partner` the subsequent calls. Both come from the same shareholder group. `start_investor` covers the entire Phase 1 group (Stage 1 in the calculation files). Use `all` for the consolidated equity account. The earlier budget is a comparison only. In [the risk calculations](finance-tests.csv), filter for `Order1` and `proposed`. Under `joint cost delay`, `irr` assumes all calls are rescheduled before signing. The `after_two_calls` columns preserve the first two payments. Read the annual calls from left to right in millions. These views assume identical revised credit and total equity.

A possible extension is recorded separately under `with_extension` or `two closes`. It needs its own decision. The [GIS file](network.geojson) marks those routes with stage 2. The [component checks](DELIVERY.md), [quote tool](Quote-check.html) and [earlier engineering account](reference/README.md) retain the original scope for comparison and supplier enquiries.
