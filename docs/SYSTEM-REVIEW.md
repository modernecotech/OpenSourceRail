# Railway system review and action plan

**29 December 2026 · Decision for the Iraqi Railway Company proposal**

Invite investors to form one company to pursue [three complete Baghdad lines](../cities/Iraq/Iraqi-Railway-Company/Investor-brief.pdf). Release up to $150,000 for formation and legal review within the $1.5m development programme. Decide on the full feasibility budget after the first 90 days. Verify the depot land, connecting tracks, paid journeys, supplier prices and loan terms before construction.

This review starts from [7405e8f6](https://github.com/modernecotech/OpenSourceRail/blob/7405e8f6abc9c2bcfac2aea1a86e58379ac9e79e/docs/SYSTEM-REVIEW.md). The [earlier passenger-load review](https://github.com/modernecotech/OpenSourceRail/blob/c9e80b5e81ae2657983b4d2326e8a9e16a591c0d/docs/SYSTEM-REVIEW.md) retains its original routes and assumptions. The Iraqi company uses a battery train study. The [platform development reference](../engineering/development-baseline.toml), the Airport study and the station-pair trials have their own train, power and evidence records.

## What changes the investment decision

| Question | What the review found | Action before committing money |
|---|---|---|
| What would shareholders own? | Shares in an Iraqi company operating [M09, T03 and M15](../cities/Iraq/Baghdad-stages/README.md) for 35 years. The [$1,949.6m estimate](../cities/Iraq/COSTS.md) includes 152.9 km, 109 stations, 135 trains and access to two outer depots. | Secure the concession, factory plots, two outer T03 sites and the tracks connecting the rings. The short [survey sections](../cities/Iraq/First-lines/README.md) have no independent depot access. |
| How much must be raised? | [Funding through opening](../cities/Iraq/FUNDING.md) is $2,166.4m. Deduct $414.0m in proposed buyer credit and $636.0m in local loans. The remaining $1,116.3m is equity, including $289.9m for year one. | Secure all calls before work. Confirm whether a separate $185.1m facility is needed between supplier payment and reimbursement. |
| What changes the return? | The [equity cash flow](../cities/Iraq/Iraqi-Railway-Company/Baghdad-capital.xlsx) projects 16.96% nominal pre-tax IRR on actual contributions. Every investor pays and receives their share. | Check late delivery after the first two calls as well as before close. Agree a cap on further commitments and a response to any shortfall. |
| Can the company repay both loans? | Annual debt cover falls from 1.512 to 1.3001 times under lower demand and solar output. The first six months fall below the annual target. | Hold $63.75m for the busiest six months of scheduled debt service. Confirm how the banks will assess coverage and what happens if fares or the exchange rate change. |
| What if finance falls short? | Standalone short sections cannot deliver the proposed service. The city and lenders have made no commitments. | Reprice the connected network and reconsider the proposal before placing orders. Any reduced network must still include depot access. |
| What does the national plan mean? | The [19 bids](../cities/Iraq/Iraqi-Railway-Company/README.md) include a continuous Central Euphrates system through Karbala, Hillah, Najaf, villages and airport connections. | Choose the regional concession or its overlapping city proposals. Evaluate each alternative on its own cash. Retain the [municipal Baghdad proposal](../cities/Baghdad/README.md) as a separate study. |

## Construction, people and first fares

The [illustrated plan](../cities/Iraq/Iraqi-Railway-Company/Investment-plan.pdf#page=351) opens with the current commercial order. The earlier engineering comparison is preserved for enquiry and for checking component quantities. Use the [current allowances](../cities/Iraq/Baghdad-stages/PRODUCTION.md) when replacing any price from the [earlier quote tool](../cities/Iraq/Baghdad-stages/Quote-check.html). The earlier quantities and limits differ.

| Decision | What changed and what still needs proof |
|---|---|
| Sequence | T03 and M09 could open after month 42 with depot access, followed by M15 after month 48. Run depot, utilities, yards, track, factory and station teams in parallel. Prove access for each of the 676 held bays. Each line needs six months of integrated trials. Series work before type approval carries rework risk. |
| Track handover | The earlier interpolation allowed work before the first piers. [Paid track lengths](../cities/Iraq/Baghdad-stages/handover.csv) now follow measured road groups, whole ground reaches and final launcher clearance. Verify contiguous access, crossings, curing, possessions and the track team’s local output. |
| Civil works | Validate the post-tensioned girder, bearing seats, platform loads, foundations and water crossings. Resolve both the 4 m girder in a 3.6 m passage and the transporter’s mean axle load above the trial allowance. Require ground and handling evidence. |
| Skilled labour | Guarantee twice the trade wage, 10% retention and 25% extra on unsocial shifts. Allow 11.44 million first-order hours. Credit purchased shift premiums and contractor hours once. M16 needs one more casting shift after splitting the yards. Seek crew rosters and local bids. |
| Vehicle factory | Allow 42 assembly bays, a separate proving strip, 75,600 m² indoors, 10 MVA and 22.8 ha. The model tests 169 trains against 135 ordered. Request operator training, machine and rework trials, storage terms and outages. Bring protected stabling into service before the complete workshop. |
| Service reserves | Supply 278.1 MWp and 163.6 MWh. Verify cooling and emergency supply. Rotate at least 44 trains through the 42 active M09 duties to stay within the [cycle allowance](../cities/Iraq/Baghdad-stages/rotation.csv) until month 84. Recheck each battery’s age at commissioning. |
| Slower work | A 25% increase in time takes Stage 1 to $2,238.4m and pushes receipts to quarter 21 in the annual completion model. With sequential proving, construction inflation, lower demand and weak sunlight, allow $2,482.4m if revised credit is available. Obtain a priced recovery plan. |

## What counts as a passenger?

For the entire Baghdad proposal, 2.5 million daily payments include outer neighbourhoods and minibus users. Transfers create more boardings without another payment. [Run assignments](../cities/Iraq/data/baghdad-runs.csv) count 300 active trains in both directions and 60 reserve sets. The feeder model at 15% walking uptake reaches about 1.32 million under suburban priority. Field counts must establish the difference. At $100 a day per station, budget the full contract even when a return street, stop or turning point remains unproved. Use [the candidate maps](../cities/Iraq/data/FEEDERS.md) to plan observations and comparison days.

## Speed, concrete and the timetable

[Try the two bends](../cities/Iraq/data/Speed-and-cost.html) in a browser. The 45-degree example fixes both stations. Reducing the local speed from 72 to 50.9 km/h brings the railway 20.6 m closer to the corner for an extra 7.1 seconds. The number of curved girders falls from 40 to 20. Both designs still need 40 spans and 41 supports. The curved fabrication premium halves, while direct construction across the bend falls by $73,895 (1.9%). For a 50% saving on that section, a survey would have to find about $3.75m of additional work that only the wider alignment needs.

On the T03 turn 8.408 km from the start of the eastern survey section the previous speed calculation used the distance between map points to infer a much gentler curve than the priced beams allowed. The [turn register](../cities/Iraq/data/turn-limits.csv) now uses the inner track of the same curve for the speed calculation. Its 397.75 m radius limits the planning speed to 64.2 km/h. The outside arc fits one 20 m bay. A curve for 72 km/h would need two. Verify transition lengths, passenger comfort, clearance, support sites, ground and the five unresolved turns on the opening pair before fixing the route.

A larger reduction comes from protected ground track. On 128.04 km in the six-minute Baghdad study, replacing $511.2m of elevated structures with $185.8m of ground works cuts that part by 63.7%. With stations, power and other costs included, the installed railway costs 8.1% less. Verify every crossing, drainage route and access right. These changes already enter the bill.

| Check | Digital result | Evidence still needed |
|---|---|---|
| Driving between stops | In the two-minute engineering comparison, accelerating once per leg instead of regaining speed after each bend takes 56 trains and 30 charging positions in place of 55 and 40. Keep its $15.8m comparison separate from the four-minute investment bill. | Measure traction, auxiliary loads, braking, heat and charging with a fitted train. |
| [28 speed caps](../cities/Iraq/data/speed-tests.csv) | At two-minute departures the cheapest installation has only 14.2 s of peak cycle margin at 58 km/h. The operating study keeps a 72 km/h ceiling with local restrictions. | With all recovery at the ends, even this timetable leaves only 1.4 s clear in the tightest reversing berth. Test 41 s stops and redistribute recovery. Check route release, dwell variation and junction conflicts before accepting any timetable. |
| Reduced charging power | The original stop times leave less than 1 kWh in hand per cycle on each line. Six extra seconds at intermediate stations improve this margin but cannot repeatedly replace the longest missed charge. | Test a failed charger, rescue and recovery. Rotate trains across lines to support the assumed five-year pack life, or reprice the earlier T03 replacements. |
| Construction | The earlier short-section study counted 1,328 paired bays, 2,656 girders, 10,624 bearings and 1,330 supports. | Check special bays and crossings. A loaded delivery vehicle exceeds the trial deck axle load and clear width. Prove the deck and lifting sequence or obtain prices for road access and alternative lifting. |

## Checks across the platform

- **Planning and finance.** Rebuild maps, line quantities, staffing, land, energy, purchases and cash together. The [independent concession check](../engineering/station_rail/concessions.py) covers 19 bids, 69 service cases, 330 line records and 458 financing cases. The [proposal folder](../cities/Iraq/Iraqi-Railway-Company/README.md) links the investment plan, investor brief, individual proposals and spreadsheets.
- **Controls and operators.** The [departure check](../cities/Baghdad/engineering/controls/bench_trace.py) resets its timer on [interrupted release](../cities/Baghdad/engineering/controls/BRAKE-RELEASE.md). The live procedure supplements the original Airport drawings and preserves the instructions in each issued pack. A recurring alarm now requires a fresh acknowledgement. The [station-pair viewer](design-engine/station-pair/index.html) reports signed stopping error separately from changes between trials. Recheck on independent equipment, including failed sensors and interrupted feedback.
- **Historical construction hold.** The two [Airport enquiry archives](../cities/Baghdad/engineering/simulation/audit-production-guide.md) reproduce an impossible sequence. In the normal run the first girder is placed on workday 3.456 and the first pier finishes on day 3.786. Both archives retain their original records. Require inspected supports at both ends of each span and rerun all affected schedules before relying on dates or cash.
- **Release and safety.** Use the [standards matrix](certification/compliance-matrix.md) and [roadmap](ROADMAP.md) for independent checks. The simulations leave the train, civil works, charging, passenger protection, factory and operating permissions open. A software publication provides no authority to manufacture or operate.

## Reproduce the review

The eastern opening is `iraq-route-15fc61472400ce783a`. The first row of the speed register identifies construction `d8a967a8f2f33053…` and evaluation `c2cd9f35439f6571…`. A separate single-CPU calculation checked both tracks on all 19 legs, fleet rounding, charging and 8,760 hourly power balances for the two driving policies. Timing agreed to within a microsecond. The reviewer worked in memory under read-only instructions and checked source hashes. The operating system did not enforce isolation.

Run from the repository root with the project environment installed. After input changes, regenerate the Iraq studies with `python3 -m cities.Iraq.publish` and city readers with `python3 -m engineering.city_reports.publication publish`. Refresh Baghdad’s overlapping investment options with `python3 -m cities.Baghdad.concession_readers --write`, then run `python3 -m cities.Baghdad.render_pdf` and `python3 docs/operator-review/pack.py`. Run packet replacement and verification in sequence.

```sh
python3 -m unittest cities.Iraq.test_affordability cities.Iraq.test_plan cities.Iraq.test_first_lines cities.Iraq.test_battery cities.Iraq.test_metropolitan cities.Iraq.test_stages cities.Iraq.test_delivery cities.Iraq.test_reserves cities.Iraq.test_feeders cities.Iraq.test_cost_check
OSR_BROWSER_EXECUTABLE=/usr/bin/google-chrome node cities/Iraq/test-quotes.mjs
OSR_BROWSER_EXECUTABLE=/usr/bin/google-chrome node cities/Iraq/test-feeders.mjs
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
