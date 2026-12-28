# Central Euphrates railway proposal

[Investor proposal, 15 pages](../Iraqi-Railway-Company/Proposals/Mid-Euphrates.pdf) · [How the estimates work](../METROPOLITAN.md) · [Iraq plans](../README.md)

Compare the three city outlines in the planning workspace. [Karbala](../../../docs/workbench/planning/index.html?city=karbala) · [Hillah](../../../docs/workbench/planning/index.html?city=hillah) · [Najaf](../../../docs/workbench/planning/index.html?city=najaf)

Study 10 services with 156 stations on 392.2 km of double track. The proposed railway uses 188.0 km of fenced ground-level track, 15.0 km of approaches and 189.2 km of viaduct. There are no tunnels or public level crossings in the proposal.

## One ticket from the neighbourhood to the next city

Karbala, Hillah (Hilla) and Najaf would share one concession, fare system, fleet and control plan. Three pairs of local services join end to end. A passenger boarding in a village can stay on the same train into either city centre. The orbital lines and neighbourhood services meet the through trains at shared stations. One entry fee covers a linked journey, including changes.

![Regional through trains and changes](through-services.svg)

| Through service | Where it runs | City services joined |
| --- | --- | --- |
| E1 | West Karbala, Karbala centre, Al Hindiyah, Rashwah, Sadah al Qazawinah, Raghliyah, Abu Gharaq, Hillah centre and Al Midhatiya | K1 and H1 |
| E2 | Al Mahawil, Hillah centre, As Sinaah, An Najmah, Al Kifl, Nahi al Bandar, Dabun, Kufa, Najaf centre and Najaf West | H2 and N1 |
| E3 | Northwest Karbala, Karbala centre, Karbala South, the airport approach, Ghadeer Village, Najaf centre and Najaf Airport | K2 and N2 |

This option replaces the three city bids. It includes every station in each of those networks. The regional price comes from the continuous railway, without adding the separate concessions. [Routes and calls](network.json) · [Through services and stations for GIS](connections.geojson) · [Planning inputs](design.toml)

### Choosing stops along the connecting sections

Moving three intermediate platforms and adding E1-W01 on the Hindiyah approach and E2-W06 on the Dabun approach brings 11,327 more residents within walking distance than the first village layout. At six-minute intervals the estimated extra cost is USD 39.5m with 229 trainsets. End-to-end time increases by 1.4 minute on E1 and -0.3 minute on E2.

The alternative with six extra stops reaches 1,700,388 residents. Its E2 trace has a sampled minimum radius of 142.7 m, below the preliminary 180 m target. Check the alternatives below before selecting sites. Some residents reached by the direct links lose walking access where the railway diverts towards villages. Test feeder services on these sections.

![Central Euphrates route and civil plan](network.svg)

[Zoomable plan](network.svg) · [GIS lines and stations](network.geojson) · [Stops and charging times](stations.csv) · [Settlements and changes](settlements.csv) · [Guideway lengths](guideway.csv) · [Protection at crossings](crossings.csv) · [Rail crossings](interline.csv)

## Where passengers can board

The street model places approximately 1,693,939 residents, 4,034 mapped destinations and 128 named places within a 1,300 m walk. The shorter 800 m test reaches 749,059 residents. These are potential origins and destinations. Daily sales depend on fares, journey times, competing modes and safe access to platforms.

Target places without a verified map walk include Nahi al Bandar, Qaryat ar Raghliyah. Survey new paths, alternative entrances and feeder services before relying on this traffic.

Allow the following additional step-free paths. The distances budget for a detour beyond the straight-line gap. Airport stops are on the public approach. Confirm the route to each terminal with the airport operator.

- From Qaryat ar Raghliyah station to Qaryat ar Raghliyah the plan shows a 464 m gap with 581 m in the budget.
- From Nahi al Bandar station to Nahi al Bandar the plan shows a 159 m gap with 199 m in the budget.
- From Karbala Airport station to Terminal A the plan shows a 1,188 m gap with 1,485 m in the budget.
- From Najaf Airport station to Departure Hall the plan shows a 138 m gap with 173 m in the budget.

## Service and cost comparison

Every row uses a six-minute service in each direction for 18 hours a day. Trains have six cars and a provisional capacity of 700 people. Each loop runs both ways. The investor proposal separately prices higher frequencies, additional trains and the costs of opening the business.

| Route | Calls | One way or loop (km) | Ground (km) | Stop (s) | Minutes | Trains in use |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E1 | 30 | 73.02 | 43.19 | 48 | 99.4 | 35 |
| E2 | 36 | 81.02 | 50.91 | 45 | 112.5 | 39 |
| E3 | 38 | 90.82 | 60.26 | 48 | 125.1 | 43 |
| K3 | 11 | 22.48 | 10.39 | 38 | 30.0 | 11 |
| KO | 15 | 25.58 | 0.00 | 48 | 41.6 | 14 |
| KG | 6 | 8.38 | 0.00 | 35 | 12.1 | 6 |
| HO | 11 | 19.83 | 0.00 | 48 | 31.4 | 12 |
| N3 | 14 | 38.55 | 23.29 | 45 | 48.5 | 18 |
| NO | 15 | 26.49 | 0.00 | 48 | 42.4 | 16 |
| NG | 5 | 6.07 | 0.00 | 35 | 9.0 | 5 |

| Layout | Routes | km | Sites | Residents in reach | Trains incl. spares | Installed ($m) | 30-year present cost ($m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct links without village waypoints | 10 | 391.8 | 154 | 1,690,400 | 228 | 6,873.9 | 10,713.5 |
| Named village stops | 10 | 392.1 | 154 | 1,682,613 | 228 | 6,879.0 | 10,711.0 |
| Three platforms moved | 10 | 392.2 | 154 | 1,684,118 | 228 | 6,885.1 | 10,718.8 |
| Six extra stops, curve review | 10 | 392.1 | 160 | 1,700,388 | 232 | 6,974.5 | 10,862.8 |
| Proposed | 10 | 392.2 | 156 | 1,693,939 | 229 | 6,918.4 | 10,770.7 |
| Same railway elevated | 10 | 392.2 | 156 | 1,693,939 | 229 | 7,449.4 | 11,150.4 |

Compare the proposed railway with the same railway elevated to isolate the effect of elevation. Other layouts serve different places. A positive saving is a reduction against the elevated control. Negative values mean the ground option costs more. All figures are 2026 USD millions.

| Rate assumptions | Proposed | Elevated | Saving | Saving with full station rates | 30-year saving |
| --- | ---: | ---: | ---: | ---: | ---: |
| Low | 3,099.6 | 3,660.6 | 561.0 | 541.3 | 538.9 |
| Base | 6,918.4 | 7,449.4 | 531.0 | 489.9 | 379.7 |
| High | 20,034.5 | 19,489.0 | -545.5 | -654.1 | -1,552.1 |

Keeping the full station and unsplit common civil allowances changes the base saving to USD 420.2m. Verify each item with priced quantities.

## Making the railway in Iraq

Build the guideway from 20,400 standard girders and allow for 19 separate closing bays. The estimate includes 81,752 bearings and 28.3 ha of casting yards. The final standard deck is due on day 2,539 in this construction test. Station works, special spans and trials could extend the programme.

Fit out 1,374 steel cars in Iraqi workshops. Each six-car driverless train carries a 2.4 MWh traction battery and independent emergency supply. The train recharges through isolated contacts while stopped. There are 151 proposed charging sites, no pantographs and no continuous traction rail. Keep the doors, brakes and train protection subject to rail assurance even when using volume-made electronics and bus components.

At six-minute intervals, estimate 706.5 GWh a year, including station and depot loads. An hourly model of 411.3 MWp of solar panels and 161.3 MWh of fixed storage supplies 58.2% of use. Buy 295.1 GWh from the grid. Reserve 329.1 ha of equivalent unshaded panel sites, allowing for roofs and other land in the concession. Budget traction pack replacement every 3 operating years.

Allow 180 seconds to reverse at terminals. Elsewhere use the stops in the table. Each route allows six minutes of extra onboard loads per cycle and tests 70% charging power with six seconds lost per connection. The smallest energy margin is 14.7 kWh per cycle. Check station details on the zoomable map or in the stop register. Prove heat rejection, battery life and grid backup. The investment plan reprices the service at its proposed frequency.

## Checks before commitment

Survey 473 mapped crossing groups, 36 surface drainage conflicts, 13 potential bridge zones and 4 railway crossings away from interchanges. The budget carries 1237 protection units. A crossing group can need several units. The rail crossing register lists both approaches and charges each separation once. Review every passage, gradient, transition, platform, curve, power section and emergency exit before relying on the quantities.

Stop spacing needs review on E1, E2, E3, N3, NO. Survey entrances and compare feeders with additional platforms before freezing the timetable.

Study `b303b7ec62dddd7d075e615ad87c04ec6f0978f77845a94cdb3f7d5f17a40cd8`. The [calculation record](study.json.gz) preserves layouts, walks, costs, holds and delivery orders. It authorises no construction, procurement or operation.

Map and street data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Population estimates from [WorldPop](https://www.worldpop.org/). See the [sources and limits](../METROPOLITAN.md) before reuse.
