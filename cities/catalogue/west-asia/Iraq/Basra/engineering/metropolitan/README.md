# Basra railway proposal

[Investor proposal, 15 pages](../../../../../../Iraq/Iraqi-Railway-Company/Proposals/Basra.pdf) · [How the estimates work](../../../../../../Iraq/METROPOLITAN.md) · [Iraq plans](../../../../../../Iraq/README.md)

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

Every row uses a six-minute service in each direction for 18 hours a day. Trains have six cars and a provisional capacity of 700 people. Each loop runs both ways. The investor proposal separately prices higher frequencies, additional trains and the costs of opening the business.

| Route | Calls | One way or loop (km) | Ground (km) | Stop (s) | Minutes | Trains in use |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T1 | 24 | 50.11 | 19.91 | 45 | 71.0 | 25 |
| T2 | 15 | 30.21 | 12.32 | 40 | 41.6 | 15 |
| T3 | 11 | 15.48 | 0.00 | 35 | 23.7 | 9 |
| T4 | 10 | 15.43 | 0.00 | 35 | 22.5 | 9 |
| O | 21 | 37.44 | 0.00 | 48 | 59.7 | 20 |
| G | 4 | 5.06 | 0.00 | 35 | 7.1 | 4 |

| Layout | Routes | km | Sites | Residents in reach | Trains incl. spares | Installed ($m) | 30-year present cost ($m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Trunks | 4 | 66.4 | 40 | 694,255 | 44 | 1,480.6 | 2,228.0 |
| Orbital | 5 | 103.8 | 53 | 923,665 | 67 | 2,273.4 | 3,399.1 |
| Gap | 6 | 108.9 | 55 | 949,264 | 72 | 2,400.4 | 3,587.0 |
| Shorter core | 6 | 108.9 | 55 | 949,264 | 72 | 2,400.4 | 3,587.0 |
| Proposed | 6 | 153.7 | 72 | 1,045,156 | 95 | 3,172.8 | 4,789.3 |
| Same railway elevated | 6 | 153.7 | 72 | 1,045,156 | 95 | 3,232.0 | 4,815.1 |

Compare the proposed railway with the same railway elevated to isolate the effect of elevation. Other layouts serve different places. A positive saving is a reduction against the elevated control. Negative values mean the ground option costs more. All figures are 2026 USD millions.

| Rate assumptions | Proposed | Elevated | Saving | Saving with full station rates | 30-year saving |
| --- | ---: | ---: | ---: | ---: | ---: |
| Low | 1,454.8 | 1,544.6 | 89.8 | 85.7 | 85.1 |
| Base | 3,172.8 | 3,232.0 | 59.2 | 50.7 | 25.9 |
| High | 8,981.9 | 8,740.9 | -241.0 | -263.4 | -465.7 |

Keeping the full station and unsplit common civil allowances changes the base saving to USD 38.8m. Verify each item with priced quantities.

## Making the railway in Iraq

Build the guideway from 12,146 standard girders and allow for 6 separate closing bays. The estimate includes 48,632 bearings and 28.3 ha of casting yards. The final standard deck is due on day 1,229 in this construction test. Station works, special spans and trials could extend the programme.

Fit out 570 steel cars in Iraqi workshops. Each six-car driverless train carries a 2.4 MWh traction battery and independent emergency supply. The train recharges through isolated contacts while stopped. There are 70 proposed charging sites, no pantographs and no continuous traction rail. Keep the doors, brakes and train protection subject to rail assurance even when using volume-made electronics and bus components.

At six-minute intervals, estimate 298.1 GWh a year, including station and depot loads. An hourly model of 173.5 MWp of solar panels and 68.1 MWh of fixed storage supplies 58.1% of use. Buy 124.9 GWh from the grid. Reserve 138.8 ha of equivalent unshaded panel sites, allowing for roofs and other land in the concession. Budget traction pack replacement every 3 operating years.

Allow 180 seconds to reverse at terminals. Elsewhere use the stops in the table. Each route allows six minutes of extra onboard loads per cycle and tests 70% charging power with six seconds lost per connection. The smallest energy margin is 13.5 kWh per cycle. Check station details on the zoomable map or in the stop register. Prove heat rejection, battery life and grid backup. The investment plan reprices the service at its proposed frequency.

## Checks before commitment

Survey 115 mapped crossing groups, 0 surface drainage conflicts, 45 potential bridge zones and 0 railway crossings away from interchanges. The budget carries 277 protection units. A crossing group can need several units. The rail crossing register lists both approaches and charges each separation once. Review every passage, gradient, transition, platform, curve, power section and emergency exit before relying on the quantities.

Stop spacing needs review on T1, T2. Survey entrances and compare feeders with additional platforms before freezing the timetable.

Study `2838def0243d31f0c37560c6b0c71738db6bd4c7de0cadc99e335a30fd0d6497`. The [calculation record](study.json.gz) preserves layouts, walks, costs, holds and delivery orders. It authorises no construction, procurement or operation.

Map and street data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Population estimates from [WorldPop](https://www.worldpop.org/). See the [sources and limits](../../../../../../Iraq/METROPOLITAN.md) before reuse.
