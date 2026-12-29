# Basra railway proposal

[Independent study, pages 78–92](../../../../../../Iraq/Iraqi-Railway-Company/Investment-plan.pdf#page=78) · [How the estimates work](../../../../../../Iraq/METROPOLITAN.md) · [Iraq plans](../../../../../../Iraq/README.md)

[Planning workspace](../../../../../../../docs/workbench/planning/index.html?city=basra) for the reference city outline. The map below shows the enlarged concession.

Study 6 services with 72 stations on 153.7 km of double track. The proposed railway uses 32.2 km of fenced ground-level track, 2.0 km of approaches and 119.5 km of viaduct. There are no tunnels or public level crossings in the proposal.

![Basra route and civil plan](network.svg)

[Zoomable plan](network.svg) · [GIS lines and stations](network.geojson) · [Stops and charging times](stations.csv) · [Settlements and changes](settlements.csv) · [Guideway lengths](guideway.csv) · [Protection at crossings](crossings.csv) · [Rail crossings](interline.csv)

## Where passengers can board

The street model places approximately 1,045,156 residents, 1,326 mapped destinations and 113 named places within a 1,300 m walk. The shorter 800 m test reaches 442,641 residents. These are potential origins and destinations. Daily sales depend on fares, journey times, competing modes and safe access to platforms.

The comparison layout covers 341.4 km and reaches 676,169 people on the same streets. The new plan adds 76 named places to walking coverage and loses 29. Review lost walks with local bus operators before choosing a route.

- T2 towards Az Zubayr (10.3 additional km).
- T1 towards Al Badran (3.3 additional km).
- T1 towards Abu Al-Khaseeb (8.6 additional km).
- T1 towards Al Anbari, Hay AL INTISAR, Al Harithah, Nahr Umar (22.7 additional km).
- T3 towards Basra Airport (low incremental reach or no street walk).

## Service and cost comparison

All costs use the same optimised production rates in 2026 USD. Every row uses a six-minute service in each direction for 18 hours a day. Trains have six cars and a provisional capacity of 700 people. Each loop runs both ways. The investor proposal separately prices higher frequencies, additional trains and the costs of opening the business.

| Route | Calls | One way or loop (km) | Ground (km) | Stop (s) | Minutes | Trains in use |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T1 | 24 | 50.11 | 19.91 | 42 | 72.5 | 26 |
| T2 | 15 | 30.21 | 12.32 | 40 | 44.1 | 16 |
| T3 | 11 | 15.48 | 0.00 | 35 | 23.7 | 9 |
| T4 | 10 | 15.43 | 0.00 | 35 | 22.9 | 9 |
| O | 21 | 37.44 | 0.00 | 45 | 60.8 | 22 |
| G | 4 | 5.06 | 0.00 | 35 | 7.3 | 4 |

| Layout | Routes | km | Sites | Residents in reach | Trains incl. spares | Installed ($m) | 30-year present cost ($m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Trunks | 4 | 66.4 | 40 | 694,255 | 45 | 708.8 | 1,011.7 |
| Orbital | 5 | 103.8 | 53 | 923,665 | 71 | 1,124.3 | 1,588.9 |
| Gap | 6 | 108.9 | 55 | 949,264 | 75 | 1,184.6 | 1,672.9 |
| Shorter core | 6 | 108.9 | 55 | 949,264 | 75 | 1,184.6 | 1,672.9 |
| Proposed | 6 | 153.7 | 72 | 1,045,156 | 99 | 1,516.8 | 2,174.2 |
| Same railway elevated | 6 | 153.7 | 72 | 1,045,156 | 99 | 1,613.7 | 2,266.8 |

Compare the proposed railway with the same railway elevated to isolate the effect of elevation. Other layouts serve different places. A positive saving is a reduction against the elevated control. Negative values mean the ground option costs more. All figures are 2026 USD millions.

| Cost basis | Proposed | Elevated | Saving | Saving with full station rates | 30-year saving |
| --- | ---: | ---: | ---: | ---: | ---: |
| Optimised | 1,516.8 | 1,613.7 | 96.9 | 92.9 | 92.6 |

Keeping the full station and unsplit common civil allowances changes the estimated saving to USD 87.3m. Verify each item with priced quantities.

## Making the railway in Iraq

Budget for 13,850 girders in 6,925 spans on both tracks. These include 1,869 short or curved spans and 849 provisional pairs at unresolved interfaces. Check 853 spans in total including the boundaries of surface work. Allow 55,400 bearings and 28.3 ha of casting yards. The deck schedule reaches day 956. Station works, special spans and trials could extend the programme.

Fit out 594 steel cars in Iraqi workshops. Each six-car driverless train carries a 2.4 MWh traction battery and independent emergency supply. The train recharges through isolated contacts while stopped. There are 70 proposed charging sites, no pantographs and no continuous traction rail. Keep the doors, brakes and train protection subject to rail assurance even when using volume-made electronics and bus components.

At six-minute intervals, estimate 294.0 GWh a year, including station and depot loads. An hourly model of 171.2 MWp of solar panels and 67.1 MWh of fixed storage supplies 58.1% of use. Buy 123.2 GWh from the grid. Reserve 136.9 ha of equivalent unshaded panel sites, allowing for roofs and other land in the concession. Budget traction pack replacement every 3 operating years.

Allow 180 seconds to reverse at terminals. Elsewhere use the stops in the table. Each route allows six minutes of extra onboard loads per cycle and tests 70% charging power with six seconds lost per connection. The smallest energy margin is 3.2 kWh per cycle. Check station details on the zoomable map or in the stop register. Prove heat rejection, battery life and grid backup. The investment plan reprices the service at its proposed frequency.

## Checks before commitment

Survey 115 mapped crossing groups, 0 surface drainage conflicts, 45 potential bridge zones and 0 railway crossings away from interchanges. The budget carries 277 protection units. A crossing group can need several units. The rail crossing register lists both approaches and charges each separation once. Review every passage, gradient, transition, platform, curve, power section and emergency exit before relying on the quantities.

Stop spacing needs review on T1, T2. Survey entrances and compare feeders with additional platforms before freezing the timetable.

Study `0acb97a3f3e4c986a97803ce79daff0c1284a2ef5a6fb654757239e8e9f0dd58`. The [calculation record](study.json.gz) preserves layouts, walks, costs, holds and delivery orders. It authorises no construction, procurement or operation.

Map and street data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Population estimates from [WorldPop](https://www.worldpop.org/). See the [sources and limits](../../../../../../Iraq/METROPOLITAN.md) before reuse.
