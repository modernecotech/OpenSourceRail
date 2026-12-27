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

**Sulaymaniyah.** The [route schedule](../cities/Iraq/Iraqi-Railway-Company/service.csv) assigns 55,379 daily journeys to line 6 before price response. With 1.25 boardings per journey, 11 equivalent hours and 80% reverse flow, its single section carries about 3,496 passengers in the busy direction per peak hour. The previous 5,827 included a second adjustment for differences between sections. The existing 18 departures cover the corrected load.

| Independent bid | Before | Rebuilt |
|---|---:|---:|
| Peak departures per hour on line 6 | 26 | 18 |
| Trains including reserve across the network | 174 | 170 |
| Installed budget, USD millions | 696.3 | 688.1 |
| Shareholder contributions, USD millions | 206.4 | 204.0 |
| Nominal pre-tax return on shareholder cash | 60.49% | 60.92% |

The [proposal](../cities/Iraq/Iraqi-Railway-Company/Proposals/Sulaymaniyah.pdf) still assumes roughly 759,000 paid journeys daily, above the sponsor’s 400,000 to 650,000 range. Validate population boundaries, street access, willingness to pay and shop sales before relying on that return. Under stronger demand the busiest route needs 29 departures per hour, down from 31. The 30-departure planning screen says nothing about safe separation or achievable turnbacks.

The other 18 independent bids retain their figures. In the [regional alternative](../cities/Iraq/Mid-Euphrates/README.md), three million daily paid trips still require 34 departures per hour on Hillah line 1 and 32 on Karbala line 3. Keep that case on hold. The operating team needs directional counts, dwell observations, junction and terminal simulations and a priced service design before offering it.

**Train control.** The [offline bench](../cities/Baghdad/engineering/controls/STATION-BENCH.md) now retains a fault if starting effort reaches the configured threshold in the wrong direction before motion. Five opposing samples after inverter enablement remain visible even when correct effort follows. The test uses simulated recorder inputs. Controls engineers still need calibrated equipment, representative load and gradient, independent timing evidence and witnessed tests. Supervisory displays and business systems cannot authorise movement.

**Factory and maintenance.** A P4 inventory could omit the drive equipment obligation while matching the mass subtotal. A P6 inventory could carry an obsolete passive secondary, adding about 275 kg per car. The [delivery adapter](../engineering/design_search/railway_delivery.py) now checks substitutions, outstanding equipment, task and bill coverage and accounted mass before cache access and draft compilation. Keep the ERP documents disabled. Manufacturing needs a weighed installation, fasteners, cooling, production routing, quality records, quotations and supplier origin before issuing orders. The trials do not change the reference vehicle.

## Evidence across the system

| Review area | Digital evidence and remaining decision |
|---|---|
| Planning and maps | The [shared method](design-engine/current/METROPOLITAN-NETWORKS.md) is copied from a controlled template during packet replacement. The city catalogue retains its local map and planning evidence. Transport planners need observed origin and destination pairs and accessible walking routes. |
| Civil, vehicle, power and operations | The [Airport audit](../cities/Baghdad/engineering/simulation/AUDIT-RESULTS.md) and [prototype](../cities/Baghdad/engineering/prototype/README.md) have separate check commands. Neither transfers site or hardware acceptance to an Iraqi city. Survey ground, foundations, clearances and utilities, then test braking, traction, isolation, degraded service and evacuation on the same candidate. |
| Finance and commercial rights | The [independent check](../engineering/station_rail/concessions.py) recomputes line capacity, train quantities, distance fares and indexed fare receipts in 50 cases covering 418 line records. It reconciles both loan streams, annual cash, contributions and discounted equity cash in 19 independent bids. Land rights, UK origin, export cover, rates and sales remain proposals. Obtain signed terms and independent demand and cost reviews. |
| Assurance and release | The [standards matrix](certification/compliance-matrix.md) separates digital evidence from physical review. At the starting revision the software readiness command reported six open gates covering source proof, release CI, demonstrations, guided Workbench use, clean installation and reviewer sign-off. A merge does not close these gates. |

## Repeat the checks

Run from the repository root with the installed project environment. Run the publication steps in sequence. During replacement the current packet can temporarily lack drawings and cost records required by other readers. An overlapping check encountered missing files during this review.

```sh
./osr design railway airport --check
./osr design railway prototype --check
python3 -m unittest cities.Iraq.test_plan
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
