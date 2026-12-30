# How OpenSourceRail can lower the cost of an urban railway

[Investor brief](Iraqi-Railway-Company/Investor-brief.pdf) · [Investment plan](Iraqi-Railway-Company/Investment-plan.pdf) · [Calculation record](data/cost-basis.json) · [Published inputs](cost-basis.toml)

In Baghdad the company could use the same moulds for thousands of concrete beams, assemble trains in Iraqi workshops and support common equipment across the routes. That changes the cost of the **whole railway**. It also gives the operator a local source for repairs. Passengers, local authorities and maintenance teams can help decide where standard designs fit and where special work is worth the cost.

[Explore the bend and operating speeds offline](data/Speed-and-cost.html). Download the file and open it in a browser. Switch between the two alignments, then change only the timetable on the eastern Baghdad lines.

Each proposal uses one **optimised estimate** in **2026 US dollars**. Optimisation here means reusing standard work, choosing ground or elevated construction by site, screening charging layouts and sizing service and workshops for the route. It does not establish the lowest achievable price. The published unit allowances assume repeat production, productive workshops, favourable foundations and volume purchases. Supplier offers, site investigations and independent review are still needed.

## The first four Baghdad lines

M09, T01, T02 and T03 would cover **262.0 km** with 171 stations and 224 six-car trains. [Inspect the bill](Baghdad-stages/bills.csv) and [the construction programme](Baghdad-stages/construction.csv). The amounts include both tracks. Divide by route length once.

| Included in the first order | Installed | Share |
|---|---:|---:|
| Guideway, track and site works | $1,076.8m | 35.2% |
| Stations and access | $174.3m | 5.7% |
| Trains and onboard batteries | $408.0m | 13.3% |
| Power, charging and storage | $488.6m | 16.0% |
| Depots, workshops and factory | $120.6m | 3.9% |
| Installation, payroll and parallel sites | $194.2m | 6.3% |
| Control, recovery and peak service | $55.3m | 1.8% |
| Design, tests, freight, sourcing and risk | $541.5m | 17.7% |
| **Works before financing** | **$3,059.5m** | **100%** |

That is **$11.68m per route km**. The [funding plan](Baghdad-stages/README.md) needs **$3,279.3m** through opening, including formation, interest, fees, working cash and debt reserves. The full Baghdad vision includes this work. Decide on the other four lines separately. The short survey alignments are contained in Phase 1.

[Review the priced labour, machinery and vehicles](Baghdad-stages/PRODUCTION.md) and [earlier package checks](Baghdad-stages/DELIVERY.md). Guarantee double the Baghdad trade rate, with retention and shift premiums. Allow for installation, transport and simultaneous sites. Deduct the work already inside unit prices. The first order covers stations, trains, depot workshops and the train factory. Hired equipment and labour can sit inside fabrication or delivered prices. Check inclusions before adding payroll. The financial allowance for work can change only with a credible handover programme.

Seek three outer depots on T01, T02 and T03. M09 would use the T01 and T03 depots. The depot budget includes $10.5m for track access and switches, plus $0.5m for road access. The yearly estimate includes 4,509,021 empty train-km between the depots and service lines. Obtain a timed movement plan and surveyed connection prices before accepting the budget.

### What the company would spend over 35 years

| Phase 1 alone | Nominal cash cost | Share |
|---|---:|---:|
| Installed railway | $3,059.5m | 31.3% |
| Formation and lender charges | $69.8m | 0.7% |
| Construction interest | $70.2m | 0.7% |
| Operations and routine maintenance | $3,069.3m | 31.4% |
| Renewals and handback | $2,750.3m | 28.1% |
| Interest after opening | $756.4m | 7.7% |
| **Total across 35 years** | **$9,775.5m** | **100%** |

This is the sum paid over time, before tax. Routine operations and maintenance including feeders in the first complete service year cost $61.1m. Operating prices and fares then increase by 3% a year in dollars. The company pays for replacements when due. It also allows 3% of installed value, indexed to year 35, to return the railway in serviceable condition. The total excludes loan principal, equity distributions and transfers into reserves. Counting those alongside the assets or bills they pay for would duplicate cost. Opening liquidity stays in the funding requirement. The return calculation uses the actual dates of investor payments and dividends. See [the first order and the later subscription](Baghdad-stages/plan.json).

## Where the design can save money

1. **Use a standard kit for ordinary work.** Reuse 20 m concrete beam moulds, platform panels, bearing details and lifting equipment. Price the exceptions, including curves, crossings, difficult ground, accessible circulation, diversions and night work.
2. **Set speed to suit the street.** A lower local cap can let the railway turn inside an existing corridor. A short delay may avoid an expensive diversion. Verify the effect on train cycles, waiting time, depot capacity and the passenger's full journey.
3. **Buy common parts and build skills locally.** Use commercial off-the-shelf drives, embedded computers, sensors and power electronics where they meet railway duty. Compare mass-produced bus components with their required protection, cooling, enclosures, connectors and support. Check [factory prices](local-production.toml) and [energy equipment](energy.toml).
4. **Share control software across the railway.** OpenSourceRail develops code for protection, interlocking, train management, doors, dispatch and recording. Common controllers and maintained software can avoid repeated licence fees and custom boards. Keep qualified protection hardware, independent braking, integration, cybersecurity, validation, training, spares and updates in the enquiry. [FUXA, the gateway and ERPNext](../../deployment/README.md) handle supervision and business records. They cannot authorise movements.

### Where ground track can more than halve the cost of structures

On the mapped suburban routes, reserve a fenced strip and separate every public crossing. Keep the train service, speed, route and station locations fixed. For each network, subtract the structures that both layouts need. Then cost the elevated spans, supports and delivery work that disappear and the protected ground works that take their place.

| Six-minute service | Ground km | Extra deck avoided | Ground works | Reduction on those works | Net reduction on the whole railway |
|---|---:|---:|---:|---:|---:|
| Baghdad | 128.04 | $511.2m | $185.8m | 63.7% | $406.6m (8.1%) |
| Central Euphrates | 188.03 | $734.5m | $239.7m | 67.4% | $609.9m (15.9%) |

The Baghdad calculation includes 1,009 crossing packages, 80 culverts and 22 ramps. It also pays for earthworks, reinforced slabs, fencing, drainage, security and rescue access. A major crossing may require several packages. The route screen allows at most 11.5 mapped crossing packages per km on a proposed ground section including its approaches. Verify the roads, utilities, flood levels, emergency access and available land in the field.

On the whole Baghdad network the difference between the two structural bills is $325.4m. Stations save another $15.6m, additional solar generation and stationary storage cost $2.6m, and design, tests and other allowances fall by $68.2m. Track, trunk bridges and trains are still needed. The cost change already appears in the [network estimates](METROPOLITAN.md). The calculation holds 317 trains and a 72 km/h cap in Baghdad. The independent Central Euphrates network uses 240 trains. Do not deduct these amounts again from the more frequent peak service, construction orders or investor calls.

### A few seconds can change where a line fits

Imagine two station centres each 400 m from the point where their approach lines meet. The tracks are 4.5 m apart. Use the inside track to set speed in both directions. The table shows that track’s distance and running time. The route turns 45 degrees. Both paths connect the same stops. With no allowance for track banking, square the speed in metres per second, then divide by the lateral acceleration limit of 0.8 m/s² to get the minimum circular radius. A train accelerates and brakes at 0.6 m/s² on level track. The times exclude equal station dwell.

| Illustrative maximum | Radius | Arc length | Full leg | Running time |
|---|---:|---:|---:|---:|
| 72.0 km/h | 500 m | 392.7 m | 776.6 m | 72.16 s |
| 50.9 km/h | 250 m | 196.3 m | 787.4 m | 79.25 s |

For **7.1 additional seconds**, the smaller curve passes **20.6 m closer to the street corner** along its bisector. The arc is half as long. On the outer track the time rises from 72.34 to 79.50 seconds. The straight approaches lengthen and the full route grows by 10.8 m. Halving the civil cost of a difficult section is a target to investigate. The radius calculation alone earns no discount.

### Which part of the bill halves?

Use Baghdad’s [girder rules](../Baghdad/engineering/mechanical/civil/alignment_beams.py) on both tracks. Allow up to 20 m between supports and test the inside and outside girders. Assume clear approaches, with through beams at both platforms. A straight girder still costs money. The last column counts only the extra work of producing a curve.

| Maximum | Spans | Standard straight girders | Short straight girders | Curved girders | Curving premium |
|---|---:|---:|---:|---:|---:|
| 72.0 km/h | 40 | 36 | 4 | 40 | $200,000 |
| 50.9 km/h | 40 | 56 | 4 | 20 | $100,000 |

At $5,000 extra per curved girder, swapping 20 of them for standard pieces removes **$100,000 of fabrication work**. Both layouts still need 40 spans, 41 supports, 320 bearings and $6,000 of extra work on short straight pieces.

**Price the entire bend.** On a line that already has a casting yard and the same two stations, the fast alignment needs $3.894m for the deck, foundations, delivery, track, utility and access allowances. The slower one needs $3.820m. The extra straight length absorbs part of the fabrication saving. The net change on this work is **$73,895 (1.9%)** before design fees and risk.

To halve that direct bill, the faster layout would also need to incur at least **$3.747m** of avoidable work. Double the slower bill and subtract the faster bill to get this threshold. A major diversion might qualify. No site has been credited with that saving.

For a site decision, survey the alternative paths. Include transitions, easements, clearances, grades, foundations, utilities, buildings, construction access, bearing angles, special beams and the full crossing. Compare the two bills at the same capacity, accessibility and safety requirements. A bridge can remain necessary at either speed. Verify the tighter inside track, transition lengths, comfort, platform interfaces and train clearance before accepting any bend.

**A real site to survey.** On the T03 survey section, the protected crossing from km 7.543 to 7.730 is 186.54 m long. Its $893,270 bridge allowance includes 11 supports. If surveyors can shorten the protected length by 6.54 m to 180 m without losing clearances, one support allowance and the extra deck length would fall away. That is $53,270 before realignment costs. See the [crossing register](First-lines/site-checks.csv). The budget retains the full crossing. Neither example reduces an investor’s cash requirement.

### How the train takes the turns in Baghdad

Apply the speed limit to the track with the smaller radius. On T03 near km 8.408, the inside track has a radius of 397.75 m. With no banking, the limit of 0.8 m/s² brings the train down to 64.2 km/h. Use the same alignment for the beam order and timetable. Allow for the longer outer arc. The [turn register](data/turn-limits.csv) lists all 166 proposed bends on the opening, including 5 with unresolved civil details. Across the 19 independent proposals, 9 of 14,822 bends fall below the 120 m minimum inside radius. The register identifies each of these for redesign. Provisional running times carry those holds.

**What one turn costs.** The proposed T03 bend needs 2 curved girders. Its outside arc measures 18.26 m, within one span. To carry 72 km/h through that turn the inside radius would have to reach 500 m. The outside arc would then measure 22.90 m, requiring 4 girders in all. This doubles the fabrication premium from $10,000 to $20,000. Other nearby bends limit speed too. Check the tangents, piers, adjacent spans and stations together before deciding if a wider curve even fits.

**Accelerate once between stops.** Where a bend limits speed, hold the highest steady speed that fits the leg, then brake for the platform. Compare this with accelerating again after each restriction. With the same track and 120-second departures, annual traction energy falls from 127.1 to 99.5 GWh. The M09 charging dwell falls from 38 to 35 seconds. T03 takes 7.8 seconds longer end to end. The opening needs 56 trains instead of 55. After paying for the extra train, the reduced need for charging and power equipment cuts the installed bill by $15.8m. This change is already in the estimate.

### How speed affects an engineering example

For the two eastern Baghdad survey sections only, hold the M09 and T03 alignments, station sites, vehicle design and 120-second peak fixed. Recalculate dwell, charging faces, heat and reduced charging power, fleet including spares, solar, imports and pack replacements. The margin is the shortest spare time for a round trip on either line across peak, shoulder and quiet hours. There is no civil saving on the unchanged track.

| Operating cap (km/h) | M09 minutes | T03 minutes | Margin (s) | Trains | Grid GWh/year | Pack years |
|---|---:|---:|---:|---:|---:|---:|
| 72 | 20.03 | 20.02 | 116.6 | 56 | 40.94 | 5 |
| 69 | 20.03 | 20.11 | 107.0 | 56 | 40.59 | 5 |
| 60 | 20.50 | 20.66 | 40.3 | 56 | 38.40 | 5 |
| 58 | 20.77 | 20.88 | 14.2 | 56 | 37.66 | 5 |
| 57 | 20.91 | 21.00 | 11.1 | 57 | 38.02 | 6 |

The [speed tests](data/speed-tests.csv) cover 28 caps from 45 to 72 km/h. The lowest installed cost occurs at 58 km/h with only 14.2 seconds spare at peak. The lowest 30-year present cost at 4% real occurs at 57 km/h. Its advantage depends heavily on assumed battery life. The fleet grows from 56 to 57 trains and the journey takes about 0.9 minutes longer on M09. Test reliability, battery ageing, real journeys and lost demand before changing the 72 km/h design cap. This comparison counts installed works, 30 years of operations and the renewals needed to serve those years. Replacements at the end of year 30 still enter concession cash for the following year.

**Prove the train diagrams before ordering.** At 72 km/h the least recovery is 116.6 seconds at peak and 116.6 on the shoulder. If trains alternate between two reversing berths and absorb all spare time at the ends, even a balanced split leaves only 1.4 seconds free in one berth. For a stub where a departing and arriving train each clear a full train length from or to rest, they need at least 37.3 seconds together, before route release. That arrangement fails the time check. Check crossovers and separate arrival and departure paths.

**Test a 41-second stop.** Move 6 seconds from recovery into each intermediate visit. With the same peak fleet and interval, split the remaining time evenly between the ends. The train could use the extra time to finish connecting and charge. Allow for all the original auxiliary loads. At 70% output with a 6-second loss at each connection, compare available charging energy with the requirement over one round trip.

| Line | Time free per reversing berth | Spare kWh at 35 s | Spare kWh at 41 s | kWh lost if the longest charge fails |
|---|---:|---:|---:|---:|
| M09 | 49.7 s | 0.29 | 78.7 | 175.1 |
| T03 | 55.4 s | 0.71 | 94.8 | 175.1 |

Those 6 seconds add 0.8 minutes to an M09 passenger’s end-to-end trip and 0.9 to T03. The extra opportunity to charge cannot cover a repeated loss of the longest connection. Trial the switches, route release, braking, charging in heat, failure recovery and actual passenger loads. The model takes no financial credit for this experiment.

This engineering example assumes that trains rotate between lines to spread wear across the active fleet, with no credit for spares. Compare the separate cycle counts in the speed tests against 5,500 cycles or 8 years, whichever comes first. Where the table flags a need for rotation, prove depot access and the exchange plan or budget earlier replacements.

## Legacy imported costs for comparison only

Use the complete Phase 1 railway here, including one ring and three through routes with ground sections. The two sections above have no stand-alone depot arrangement and are excluded as investment options.

Lahore’s Orange Line is a historical example with [imported trains](https://www.crrcgc.cc/en/2017-05/23/article_14DDF7DB0DD748B9AD4940F24808A36F.html) and local civil works. The [project description](https://www.cpec.gov.pk/project-details/46) lists 27.12 km, including 1.72 km of cut-and-cover construction, 26 stations and 27 five-car sets. The [April 2015 works estimate](https://pma.punjab.gov.pk/system/files/pcI.pdf#page=47) combines $535.6m of civil work, $922.5m of electrical and mechanical work, $22.3m of project premium and $145.8m of contingency. Use the published total, which differs from its rounded rows by one dollar.

| Works before financing | Year of estimate | Route km | All works | Per route km |
|---|---:|---:|---:|---:|
| OpenSourceRail, Baghdad Phase 1 | 2026 | 261.99 | $3,059.5m | $11.68m |
| Legacy imported example, Lahore | 2015 | 27.12 | $1,626.2m | $59.96m |

Baghdad’s estimated installed cost per kilometre is **80.5% below** that historical figure in original dollars. The gap describes scale. The routes, civil conditions, capacity, procurement, years and cost boundaries differ. The comparison supplies no price to the Iraqi estimates or financing. There is no matched imported operating or renewal offer.

A buyer can verify a saving by obtaining a delivered import offer against the same train capacity, timetable, civil designs, sites, installation, acceptance and support period. Sum each complete bill first, including parts, delivery, training, maintenance and renewals at the same price date. Compare the two totals, with financing shown separately. Do not sum percentage savings or apply a single discount to each item.

## What the estimate depends on

For Phase 1, allow 5,210 straight spans, 3,544 special spans and 999 reserved spans. This includes 19,506 girders and 78,024 bearing positions. Confirm construction methods for 1,012 spans on hold.

Across Phase 1, the [foundation calculation](local_cost.py) allows for additional shafts at 1% of 9,762 route supports and rounds the same fraction separately on each of 128 island platforms. That gives 196 route shafts and 256 platform shafts, each 18 m deep. Investigate soil, hydraulics and working space before relying on 8,136 m of drilling. These quantities assume favourable ground.

The factory allows 40 hours per car for final inspection. That adds 53,760 hours across 1344 cars beyond assembly checks. Operations allow 6 hours of daily station support per site in addition to security and shop staff. Verify the inspection plan, actual tasks, accessible assistance and emergency response. The estimate depends on efficient work as well as favourable unit prices. Reprice any missing people, equipment or time before ordering.

## Evidence and limits

The [series-production calculator](factory.py) uses Iraqi material and labour inputs, plant bookings and provisional equipment rates. The shared engineering tables retain their original sensitivity studies. This proposal uses their first series schedule, consistent with the original staged order. The 38 kW station service load and 270 t structural load check stay in force. The [previous price studies](https://github.com/modernecotech/OpenSourceRail/tree/7405e8f6abc9c2bcfac2aea1a86e58379ac9e79e/cities/Iraq) retain their own scope.

Rebuild with `python3 -m cities.Iraq.publish`. The [calculation](affordability.py) reconciles the complete works groups with the cash account and keeps the legacy estimate outside it. The Iraqi battery proposal is a separate engineering case from the passive-wheel platform reference. Obtain matched bids, site evidence, industry qualification and independent railway approval.
