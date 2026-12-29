# Railway system review and action plan

**29 December 2026 · Decision for the Iraqi Railway Company proposal**

Fund a survey of eastern Baghdad and seek comparable supplier offers. Keep the first three lines as a conditional investment proposal. The most useful question for the survey team is where a few extra seconds on the train would let a line stay inside the street, reuse a standard structure or avoid a crossing.

This review starts from [7405e8f6](https://github.com/modernecotech/OpenSourceRail/blob/7405e8f6abc9c2bcfac2aea1a86e58379ac9e79e/docs/SYSTEM-REVIEW.md). The [earlier passenger-load review](https://github.com/modernecotech/OpenSourceRail/blob/c9e80b5e81ae2657983b4d2326e8a9e16a591c0d/docs/SYSTEM-REVIEW.md) retains its original routes and assumptions. The Iraqi company uses a battery train study. The [platform development reference](../engineering/development-baseline.toml), the Airport study and the station-pair trials have their own train, power and evidence records.

## What changes the investment decision

| Question | What the review found | Action before committing money |
|---|---|---|
| How much to build? | [M09, M15 and T03](../cities/Iraq/Baghdad-stages/README.md) cover 152.9 km with 109 stations and 129 trains. The [optimised estimate](../cities/Iraq/COSTS.md) includes $1,683.0m of installed works, or $11.01m per route km. | Obtain matched offers for the seven groups of costs. Check foundations, exceptions to standard spans, local tooling, parts, control software, assurance, maintenance and replacement. Use the historical imported example only as context. |
| Can $200m start the order? | Stage 1 needs $1,977.4m through opening. It needs another $685.3m of equity and about $1,092.2m of loans. A second order a year later requires a new subscription of $200m just as the first calls for another $143.3m. | Limit initial due diligence to $1.5m. Secure enforceable equity calls and lender terms before awarding work. Check UK content on the eligible contract, buyer resources, land and commercial rights. A quarter of delay in bank reimbursement takes both orders over their separate $2bn limits. |
| Who earns the return? | The model applies investor payments, dilution and dividends on their actual dates. The lead investor’s illustrative pre-tax annual return falls from 14.7% for Stage 1 alone to 13.3% with expansion at one issue price. | Check demand, indexing, renewals, taxes and the price of later shares. Reconcile each call in the [quarterly cash schedule](../cities/Iraq/Baghdad-stages/quarterly.csv). No loan or concession is committed. |
| What if the larger order cannot close? | The [22.45 km opening](../cities/Iraq/First-lines/README.md) uses parts of M09 and T03. At a $2 net fare with $200m of equity, coverage needs 139,485 paid journeys a day. A sharper peak can exceed train capacity even if yearly revenue looks adequate. | Count directional boardings and transfers by time of day. Check affordability and accessible walks to schools, jobs, hospitals and buses. Choose one order for overlapping works. |
| Where else does this apply? | The [metropolitan studies](../cities/Iraq/METROPOLITAN.md) cover 18 cities and a connected Central Euphrates system combining Karbala, Hillah, Najaf and the villages between them. | Judge each proposal on its own service and cash. Treat the regional plan as an alternative to its three city proposals. Keep the separate [Baghdad metropolitan plan](../cities/Baghdad/README.md) in its own scope. |

## Delivery, staff and plant

**Request for comment on earlier service.** Retain the prices and opening dates in the [published financing plan](https://github.com/modernecotech/OpenSourceRail/blob/f506cd675a9f81540ce22fb003b2e7c686d2b2e8/cities/Iraq/Baghdad-stages/README.md). Invite contractors to price an earlier opening on the same quantities. Ask the Iraqi partner to confirm access dates and supplier exclusions. Ask lenders to confirm draw dates, cover and reserves. Before adopting an offer, rerun the quarterly accounts with the quoted premium and actual dates. Keep the original dates if site access, acceptance time or the additional funding cannot be secured.

Review the [two orders](../cities/Iraq/Baghdad-stages/DELIVERY.md) on the five-minute service. The [nine-page appendix](../cities/Iraq/Baghdad-stages/Delivery-and-costs.pdf) follows one bill from the factory to service. Its [order register](../cities/Iraq/Baghdad-stages/package-costs.csv) separates direct packages from the sums already inside them. The [offline quote check](../cities/Iraq/Baghdad-stages/Quote-check.html) flags the 80% works borrowing ceiling as well as the $2bn funding limit.

| What the team checked | Result and decision |
|---|---|
| Earlier opening | The six- and seven-year allowances start at separate closings. Four and five years fail even the standard deck and trial check. Request five- and six-year offers subject to earlier site releases, more simultaneous station teams, rolling track handovers and extra M16 capacity. Require a priced recovery plan. |
| Vehicles and works | The second order needs an earlier assembly bay. Queuing complete cars and then complete trains for tests takes both runs past the 500th working day. Allow four more days each. Prove the prototype, shift handover and full routing, including the 102 hours of equipment setup credited on reuse. |
| Labour | Identify 1.93 million first-order construction and train hours plus 0.82 million inside rail and fastener supply. Separate payroll from staffed machinery. Verify station teams, specialists, training, relief, overnight cover, fuel, access and insurance. |
| Unit prices | Match 11 rates to the paid quantities. Road lifts follow girders placed, transport follows loaded return cycles, and a launcher day includes its flatbed. Check the printed comparison or export a CSV. Sum the changes on direct and extra rows and reconcile with the change in cash at opening. |
| Geometry | The 125 m island differs from the 110 m allowance. Confirm transitions and foundations. The T03 girder width and mean transporter axle load exceed the simple clearance and axle screens. Obtain a checked transport and lifting solution before relying on time or price. |
| Funding | The accelerated case needs $206.67m at formation and $446.68m at month 12. Fixed borrowing misses 1.30× stress cover. The resized case restores it, subject to prices, demand, loan terms, security and timing. Neither order stays inside $2bn with 3% annual build escalation. |

The first and cumulative assembly identities start with `0bb0def580e4` and `1c74241fd97a`. [The delivery record](../cities/Iraq/Baghdad-stages/delivery.json) carries the full physical, evaluation and review identifiers. Three reviewers independently reconstructed prices, financing and scheduling under read-only instructions without operating-system isolation. The tests compare the same bills to the published accounts and exercise lost shifts, incompatible orders, insufficient time and failed debt cover. These are planning calculations. The site, training, supplier and approval evidence remains open.

## Speed, concrete and the timetable

[Try the two bends](../cities/Iraq/Iraqi-Railway-Company/Speed-and-cost.html) in a browser. The 45-degree example fixes both stations. Reducing the local speed from 72 to 50.9 km/h brings the railway 20.6 m closer to the corner for an extra 7.1 seconds. The number of curved girders falls from 40 to 20. Both designs still need 40 spans and 41 supports. The curved fabrication premium halves, while direct construction across the bend falls by $73,895 (1.9%). For a 50% saving on that section, a survey would have to find about $3.75m of additional work that only the wider alignment needs.

On the proposed T03 turn near km 8.408 the previous speed calculation used the distance between map points to infer a much gentler curve than the priced beams allowed. The [turn register](../cities/Iraq/Iraqi-Railway-Company/turn-limits.csv) now uses the inner track of the same curve for the speed calculation. Its 397.75 m radius limits the planning speed to 64.2 km/h. The outside arc fits one 20 m bay. A curve for 72 km/h would need two. Verify transition lengths, passenger comfort, clearance, support sites, ground and the five unresolved turns on the opening pair before fixing the route.

A larger reduction comes from protected ground track. On 128.04 km in the six-minute Baghdad study, replacing $511.2m of elevated structures with $185.8m of ground works cuts that part by 63.7%. With stations, power and other costs included, the installed railway costs 8.1% less. Verify every crossing, drainage route and access right. These changes already enter the bill.

| Check | Digital result | Evidence still needed |
|---|---|---|
| Driving between stops | In the shorter opening, accelerating once per leg instead of regaining speed after each bend takes 56 trains and 30 charging positions in place of 55 and 40. The net $15.8m reduction is in the estimate. | Measure traction, auxiliary loads, braking, heat and charging with a fitted train. |
| [28 speed caps](../cities/Iraq/Iraqi-Railway-Company/speed-tests.csv) | At two-minute departures the cheapest installation has only 14.2 s of peak cycle margin at 58 km/h. The operating study keeps a 72 km/h ceiling with local restrictions. | With all recovery at the ends, even this timetable leaves only 1.4 s clear in the tightest reversing berth. Test 41 s stops and redistribute recovery. Check route release, dwell variation and junction conflicts before accepting any timetable. |
| Reduced charging power | The original stop times leave less than 1 kWh in hand per cycle on each line. Six extra seconds at intermediate stations improve this margin but cannot repeatedly replace the longest missed charge. | Test a failed charger, rescue and recovery. Rotate trains across lines to support the assumed five-year pack life, or reprice the earlier T03 replacements. |
| Construction | The opening now counts 1,328 paired bays, 2,656 girders, 10,624 bearings and 1,330 supports. | Check special bays and crossings. A loaded delivery vehicle exceeds the trial deck axle load and clear width. Prove the deck and lifting sequence or obtain prices for road access and alternative lifting. |

## Checks across the platform

- **Planning and finance.** Rebuild maps, line quantities, staffing, land, energy, purchases and cash together. The [independent concession check](../engineering/station_rail/concessions.py) covers 19 bids, 69 service cases, 330 line records and 458 financing cases. The [proposal folder](../cities/Iraq/Iraqi-Railway-Company/README.md) links the investment plan, investor brief, individual proposals and spreadsheets.
- **Controls and operators.** The [departure check](../cities/Baghdad/engineering/controls/bench_trace.py) resets its timer on [interrupted release](../cities/Baghdad/engineering/controls/BRAKE-RELEASE.md). The live procedure supplements the original Airport drawings and preserves the instructions in each issued pack. A recurring alarm now requires a fresh acknowledgement. The [station-pair viewer](design-engine/station-pair/index.html) reports signed stopping error separately from changes between trials. Recheck on independent equipment, including failed sensors and interrupted feedback.
- **Historical construction hold.** The two [Airport enquiry archives](../cities/Baghdad/engineering/simulation/audit-production-guide.md) reproduce an impossible sequence. In the normal run the first girder is placed on workday 3.456 and the first pier finishes on day 3.786. Both archives retain their original records. Require inspected supports at both ends of each span and rerun all affected schedules before relying on dates or cash.
- **Release and safety.** Use the [standards matrix](certification/compliance-matrix.md) and [roadmap](ROADMAP.md) for independent checks. The simulations leave the train, civil works, charging, passenger protection, factory and operating permissions open. A software publication provides no authority to manufacture or operate.

## Reproduce the review

The eastern opening is `iraq-route-15fc61472400ce783a`. The first row of the speed register identifies construction `d8a967a8f2f33053…` and evaluation `c2cd9f35439f6571…`. A separate single-CPU calculation checked both tracks on all 19 legs, fleet rounding, charging and 8,760 hourly power balances for the two driving policies. Timing agreed to within a microsecond. The reviewer worked in memory under read-only instructions and checked source hashes. The operating system did not enforce isolation.

Run from the repository root with the project environment installed. After input changes, regenerate the Iraq studies with `python3 -m cities.Iraq.publish` and city readers with `python3 -m engineering.city_reports.publication publish`. Refresh Baghdad’s overlapping investment options with `python3 -m cities.Baghdad.concession_readers --write`, then run `python3 -m cities.Baghdad.render_pdf` and `python3 docs/operator-review/pack.py`. Run packet replacement and verification in sequence.

```sh
python3 -m unittest cities.Iraq.test_affordability cities.Iraq.test_plan cities.Iraq.test_first_lines cities.Iraq.test_battery cities.Iraq.test_metropolitan cities.Iraq.test_stages cities.Iraq.test_delivery
OSR_BROWSER_EXECUTABLE=/usr/bin/google-chrome node cities/Iraq/test-quotes.mjs
python3 -m cities.Iraq.publish --check
python3 -m cities.Iraq.metropolitan check
python3 -m engineering.station_rail.concessions
python3 -m cities.Baghdad.concession_readers
./osr design railway airport --check
./osr design railway prototype --check
python3 tools/automation/check-airport-install.py --revision HEAD
./osr design railway audit --check
python3 -m engineering.assurance.standards --check
cargo test --locked --workspace --all-targets
./osr build
./osr coherence
./osr book --check
PYTHONPATH=. .venv/bin/python -m pytest -q cities/Baghdad/engineering/controls/test_bench_trace.py engineering/station_rail/tests/test_concessions.py tests/test_city_report_publication.py tests/test_executive_council.py tests/test_platform_book.py tests/test_station_pair_publication.py
python3 docs/operator-review/pack.py --check
./osr test
./osr release software readiness
```
