# Railway system review and action plan

The review starts from `d7aeabd590`. Its decision is whether planners, workshop teams and investors can reproduce the same railway from the published evidence. Each concession stands on its own. A planning screen allows further investigation only.

| Work in order | Failure at the starting revision | Completion test |
|---|---|---|
| Passenger demand and investment | Sulaymaniyah line 6 has one section. Dividing its average load by 0.60 creates an impossible peak above the only section load. | Use the actual section count, replay all bids, reconcile service through shareholder returns and retain genuine frequency holds. |
| Brake handover | Five samples of reverse effort followed by correct effort pass a forward departure. | Detect wrong effort in both directions while preserving nominal traces. |
| Production | P4 can omit an equipment task and P6 can keep the passive secondary with a matching candidate label. | Reject mismatched inventories before cache reuse or draft issue. Check matched bills too. |
| Planning and publication | Replacing the current packet drops the metropolitan method. The two concession summaries alone cannot verify line schedules or PDFs. | Rebuild from controlled sources, compare outputs and reject missing or changed evidence. |
| Integration | The baseline software test lane does not exercise all these interfaces. | Exercise engineering, controls, ERP drafts, city reporting, operator finance and browser checks. Verify the published revision. |

## What changes for the decision

### A first concession in Baghdad

The [previous passenger-load correction](https://github.com/modernecotech/OpenSourceRail/blob/c9e80b5e81ae2657983b4d2326e8a9e16a591c0d/docs/SYSTEM-REVIEW.md) applies to its own routes. The new [metropolitan studies](../cities/Iraq/METROPOLITAN.md) extend all 18 cities and test a single shared network for Karbala, Hillah, Najaf and the villages between them. Count each overlapping proposal separately. Keep the regional bid as an alternative to the three city bids.

| Decision | Evidence from the new study | What would change it |
|---|---|---|
| Where to survey | Of 1,599 short sections, M09 in eastern Baghdad reaches about 320,016 residents on mapped walks of 800 m. Adding T03 brings the total to 504,334. The next pair is within 500 residents. | Count directional passengers, observe destinations and access, check land, crossing conflicts and time savings. The difference between pairs is smaller than likely mapping uncertainty. |
| What to buy | The [local production study](../cities/Iraq/BATTERY.md) builds up a train from steel, labour, embedded systems, drives, cooling, safety equipment and batteries. For both lines it prices 53 trains, 34 charging faces at 16 sites and solar generation with storage and grid backup. | Obtain delivered prices for the [same quantities](../cities/Iraq/First-lines/buy-list.csv). Prove installed weight, braking, fire containment, hot charging, degraded operation and platform dwell with passengers. |
| How to finance the complete first lines | The [Baghdad order study](../cities/Iraq/Baghdad-stages/README.md) prices M09, M15 and T03 once. A founder contributes $200m, then a second lead investor contributes $200m after a year for three more routes. At low fixed prices the orders fit separate $2bn limits, with $678m and $532m from other shareholders. | Check credit and equity commitments independently. Agree direct payment or finance a $134m peak timing gap. The [quarterly tests](../cities/Iraq/Baghdad-stages/tests.csv) reject funding every local invoice with debt and show the effect of escalation. Check the share price against finishing Stage 1 alone. |
| What investors would fund | At a $2 average receipt and central prices, the [first routes](../cities/Iraq/First-lines/README.md) test $200m of shareholder cash for one line or $500m for the pair. The two-line works range from $385m to $2,184m. The $814m central case needs 241,960 mature paid trips a day to meet the return and cover tests. | Check actual paid trips and the peak concentration at each fare. Obtain written lending and buyer-contribution terms. A 5% works contribution on the pair fails the repayment test at central prices. |

Each of the [19 proposals](../cities/Iraq/Iraqi-Railway-Company/README.md) has its own cost, passenger and service assumptions. Twelve reach the screen at central prices. Seven need lower offers. Check [annual loan payments](../cities/Iraq/FUNDING.md), local sourcing, construction interest and the proposed concession sites before committing capital. The [short brief](../cities/Iraq/Iraqi-Railway-Company/Investor-brief.pdf) asks for a limited development mandate.

**Train control.** The [offline bench](../cities/Baghdad/engineering/controls/STATION-BENCH.md) now retains a fault if starting effort reaches the configured threshold in the wrong direction before motion. Five opposing samples after inverter enablement remain visible even when correct effort follows. The test uses simulated recorder inputs. Controls engineers still need calibrated equipment, representative load and gradient, independent timing evidence and witnessed tests. Supervisory displays and business systems cannot authorise movement.

**Factory and maintenance.** A P4 inventory could omit the drive equipment obligation while matching the mass subtotal. A P6 inventory could carry an obsolete passive secondary, adding about 275 kg per car. The [delivery adapter](../engineering/design_search/railway_delivery.py) now checks substitutions, outstanding equipment, task and bill coverage and accounted mass before cache access and draft compilation. Keep the ERP documents disabled. Manufacturing needs a weighed installation, fasteners, cooling, production routing, quality records, quotations and supplier origin before issuing orders. The trials do not change the reference vehicle.

## Evidence across the system

| Review area | Digital evidence and remaining decision |
|---|---|
| Planning and maps | The [shared method](design-engine/current/METROPOLITAN-NETWORKS.md) is copied from a controlled template during packet replacement. The city catalogue retains its local map and planning evidence. Transport planners need observed origin and destination pairs and accessible walking routes. |
| Civil, vehicle, power and operations | The [Airport audit](../cities/Baghdad/engineering/simulation/AUDIT-RESULTS.md) and [prototype](../cities/Baghdad/engineering/prototype/README.md) have separate check commands. Neither transfers site or hardware acceptance to an Iraqi city. Survey ground, foundations, clearances and utilities, then test braking, traction, isolation, degraded service and evacuation on the same candidate. |
| Finance and commercial rights | The [independent check](../engineering/station_rail/concessions.py) recomputes line capacity, train quantities, distance fares and indexed fare receipts in 69 cases covering 330 line records. It reconciles both loan streams, annual cash, contributions and discounted equity cash in 19 bids. It also checks 512 financing cases against the annual schedules. Land rights, UK origin, export cover, rates and sales remain proposals. Obtain signed terms and independent demand and cost reviews. |
| Assurance and release | The [standards matrix](certification/compliance-matrix.md) separates digital evidence from physical review. At the starting revision the software readiness command reported six open gates covering source proof, release CI, demonstrations, guided Workbench use, clean installation and reviewer sign-off. A merge does not close these gates. |

## Repeat the checks

Run from the repository root with the installed project environment. Run the publication steps in sequence. During replacement the current packet can temporarily lack drawings and cost records required by other readers. An overlapping check encountered missing files during this review.

```sh
./osr design railway airport --check
./osr design railway prototype --check
python3 -m cities.Iraq.metropolitan check
python3 -m unittest cities.Iraq.test_plan cities.Iraq.test_first_lines cities.Iraq.test_battery cities.Iraq.test_metropolitan
python3 -m cities.Iraq.publish --check
python3 -m engineering.station_rail.concessions
PYTHONPATH=. .venv/bin/python -m pytest -q cities/Baghdad/engineering/controls/test_bench_trace.py engineering/design_search/tests/test_railway_delivery.py
python3 -m engineering.assurance.standards --check
./osr coherence
./osr build
./osr book --check
./osr test
./osr release software readiness
```

After changing the travel model, regenerate the proposal with `python3 -m cities.Iraq.publish` and the city readers with `python3 -m engineering.city_reports.publication publish` before checking the packet. The concession receipt covers declared inputs and outputs. Full replay separately exercises the underlying planning software. The [delivery roadmap](ROADMAP.md) assigns the engineering work that still requires field and supplier evidence.
