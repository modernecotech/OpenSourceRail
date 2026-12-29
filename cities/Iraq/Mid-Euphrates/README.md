# Central Euphrates railway proposal

[Independent study, pages 303–317](../Iraqi-Railway-Company/Investment-plan.pdf#page=303) · [How the estimates work](../METROPOLITAN.md) · [Iraq plans](../README.md)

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

Moving three intermediate platforms and adding E1-W01 on the Hindiyah approach and E2-W06 on the Dabun approach brings 11,327 more residents within walking distance than the first village layout. At six-minute intervals the estimated extra cost is USD 11.1m with 240 trainsets. End-to-end time increases by -0.1 minute on E1 and 1.2 minute on E2.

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

All costs use the same optimised production rates in 2026 USD. Every row uses a six-minute service in each direction for 18 hours a day. Trains have six cars and a provisional capacity of 700 people. Each loop runs both ways. The investor proposal separately prices higher frequencies, additional trains and the costs of opening the business.

| Route | Calls | One way or loop (km) | Ground (km) | Stop (s) | Minutes | Trains in use |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E1 | 30 | 73.02 | 43.19 | 45 | 100.9 | 35 |
| E2 | 36 | 81.02 | 50.91 | 45 | 115.6 | 40 |
| E3 | 38 | 90.82 | 60.26 | 48 | 130.7 | 45 |
| K3 | 11 | 22.48 | 10.39 | 38 | 30.2 | 12 |
| KO | 15 | 25.58 | 0.00 | 45 | 42.6 | 16 |
| KG | 6 | 8.38 | 0.00 | 35 | 12.3 | 6 |
| HO | 11 | 19.83 | 0.00 | 48 | 32.8 | 12 |
| N3 | 14 | 38.55 | 23.29 | 45 | 52.4 | 19 |
| NO | 15 | 26.49 | 0.00 | 48 | 49.6 | 18 |
| NG | 5 | 6.07 | 0.00 | 35 | 9.2 | 5 |

| Layout | Routes | km | Sites | Residents in reach | Trains incl. spares | Installed ($m) | 30-year present cost ($m) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct links without village waypoints | 10 | 391.8 | 154 | 1,690,400 | 239 | 3,200.4 | 4,771.1 |
| Named village stops | 10 | 392.1 | 154 | 1,682,613 | 240 | 3,224.6 | 4,797.2 |
| Three platforms moved | 10 | 392.2 | 154 | 1,684,118 | 240 | 3,225.6 | 4,798.4 |
| Six extra stops, curve review | 10 | 392.1 | 160 | 1,700,388 | 242 | 3,261.3 | 4,851.2 |
| Proposed | 10 | 392.2 | 156 | 1,693,939 | 240 | 3,235.7 | 4,812.6 |
| Same railway elevated | 10 | 392.2 | 156 | 1,693,939 | 240 | 3,845.7 | 5,402.7 |

Compare the proposed railway with the same railway elevated to isolate the effect of elevation. Other layouts serve different places. A positive saving is a reduction against the elevated control. Negative values mean the ground option costs more. All figures are 2026 USD millions.

| Cost basis | Proposed | Elevated | Saving | Saving with full station rates | 30-year saving |
| --- | ---: | ---: | ---: | ---: | ---: |
| Optimised | 3,235.7 | 3,845.7 | 609.9 | 590.3 | 590.1 |

Keeping the full station and unsplit common civil allowances changes the estimated saving to USD 557.9m. Verify each item with priced quantities.

## Making the railway in Iraq

Budget for 24,592 girders in 12,296 spans on both tracks. These include 4,610 short or curved spans and 998 provisional pairs at unresolved interfaces. Check 1,028 spans in total including the boundaries of surface work. Allow 98,368 bearings and 28.3 ha of casting yards. The deck schedule reaches day 2,812. Station works, special spans and trials could extend the programme.

Fit out 1,440 steel cars in Iraqi workshops. Each six-car driverless train carries a 2.4 MWh traction battery and independent emergency supply. The train recharges through isolated contacts while stopped. There are 151 proposed charging sites, no pantographs and no continuous traction rail. Keep the doors, brakes and train protection subject to rail assurance even when using volume-made electronics and bus components.

At six-minute intervals, estimate 690.8 GWh a year, including station and depot loads. An hourly model of 402.2 MWp of solar panels and 157.7 MWh of fixed storage supplies 58.2% of use. Buy 288.6 GWh from the grid. Reserve 321.7 ha of equivalent unshaded panel sites, allowing for roofs and other land in the concession. Budget traction pack replacement every 3 operating years.

Allow 180 seconds to reverse at terminals. Elsewhere use the stops in the table. Each route allows six minutes of extra onboard loads per cycle and tests 70% charging power with six seconds lost per connection. The smallest energy margin is 9.7 kWh per cycle. Check station details on the zoomable map or in the stop register. Prove heat rejection, battery life and grid backup. The investment plan reprices the service at its proposed frequency.

## Checks before commitment

Survey 473 mapped crossing groups, 36 surface drainage conflicts, 13 potential bridge zones and 4 railway crossings away from interchanges. The budget carries 1237 protection units. A crossing group can need several units. The rail crossing register lists both approaches and charges each separation once. Review every passage, gradient, transition, platform, curve, power section and emergency exit before relying on the quantities.

Stop spacing needs review on E1, E2, E3, N3, NO. Survey entrances and compare feeders with additional platforms before freezing the timetable.

Study `9f7b56d292ed7c3ace1bfac031d2faaa9b2723e2e3b9a4bc3e67606729f82443`. The [calculation record](study.json.gz) preserves layouts, walks, costs, holds and delivery orders. It authorises no construction, procurement or operation.

Map and street data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Population estimates from [WorldPop](https://www.worldpop.org/). See the [sources and limits](../METROPOLITAN.md) before reuse.
