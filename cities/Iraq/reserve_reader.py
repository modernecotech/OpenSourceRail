"""The bid and the delivery team's evidence directory use the same cash ledger."""

from .book import num, money, price
from . import reserve_system as rs, raises, installation, industrial, stage_access
from .delivery import SOURCES as E
from .stage_chapter import contrast


def write(folder, review):
    stage_reader(folder, review)
    a, b = review["pair"]
    r = review["cases"]["Order1"][rs.PREFERRED]
    d = review["cases"]["Order2"][rs.PREFERRED]
    works = a["delivery"]["vehicle"]["works"]
    w, z = works["plan"], works["site"]
    f = a["delivery"]["installation"]
    first = a["programme_bid"]
    next_batch = b["programme_bid"]
    m09 = next(x for x in first["battery_rotation"] if x["line"] == "M09")
    wage = "\n".join(
        f"| {v['trade'].replace('_',' ').title()} | {num(v['observed_iqd'])} | "
        f"{num(v['basic_iqd'])} | {num(v['retention_iqd'])} | {num(v['shift_average_iqd'])} | "
        f"{num(v['worker_iqd'])} | {price(v['price_usd'])} |"
        for v in review["wages"]
    )
    study = industrial.T["references"]
    chosen = rs.CONFIG[rs.PREFERRED]
    timing = review["assumptions"]["calendar"]
    q = installation.TERMS
    tables = review["tables"]
    solar = next(x for x in tables["solar"] if x["configuration"] == rs.PREFERRED)
    access = first["depot_access"]
    ratio = r["load_gwh"] / (r["load_gwh"] + access["grid_gwh"])
    t03 = next(row for row in first["battery_rotation"] if row["line"] == "T03")
    dwell = [
        x
        for x in tables["retiming"]
        if x["per_car_kwh"] == rs.BAT["per_car_kwh"]
        and x["extra_hvac_kg_car"] == 0
        and x["timetable"] == "longer stops"
    ]
    trial_sets = sum(x["active_sets"] for x in dwell)
    trial_times = ", ".join(f"{x['line']} {x['dwell_s']} s" for x in dwell)
    if {x["line"] for x in dwell} != set(a["codes"]):
        raise ValueError("Missing longer stop comparison")
    chargers = r["workshops"]
    kw = rs.BAT["isolated_depot_charger_kw"]
    depot_max_gwh = chargers * kw * 8760 / 1e6
    delivered_gwh = access["grid_gwh"] * rs.BAT["charger_efficiency"]
    (folder / "PRODUCTION.md").write_text(
        f"""# Iraq | Build for reliability and future growth

[Illustrated delivery plan](../Iraqi-Railway-Company/Investor-brief.pdf#page=12) · [Phase 1 budget and route dates](README.md) · [Feeder contracts](../data/FEEDERS.md)

The proposed Iraqi company would build a battery railway with six-car unattended trains and station charging. The figures here apply to the Iraqi concession study. The passive-wheel development reference remains a separate engineering study. Every estimate requires bids, trials and independent acceptance.

## Pay for quality and retain experienced crews

Guarantee **{q["guarantee"]:g} times the observed Baghdad daily wage** for construction and factory workers. Add {q['retention']:.0%} for staying through verified handovers. Budget an extra {q['extra_shift_premium']:.0%} for the {q['unsocial_share']:.0%} share of shifts assumed to involve unsocial hours. The shift column averages this across all days. The worker receives actual earned pay. Keep leave, breaks and safe hours separate from any premium.

| Eight-hour role | October IQD | Basic IQD | Retention | Shift average | Worker IQD | Employer and site USD |
|---|---:|---:|---:|---:|---:|---:|
{wage}

The final column adds employer and site allowances of {q['employer']:.0%} and {q['site']:.0%} on the wage. No productivity gain is credited for paying more. Verify payroll, relief, safe travel, training, mentoring, rest and cooling with local employers. Reward inspected work and continuity. Protect the right to report defects and stop unsafe work. Operating payroll and the minibus contract are separate.

The first order identifies {num(f['active_hours'])} person-hours. Guaranteed pay is {money(f['guarantee_m'])}, retention {money(f['retention_m'])} and premium shifts {money(f['extra_shifts_m'])}. After employer and site costs allow {money(f['all_in_pay_m'])}. Credit {money(f['covered_m'])} already in prices. Add **{money(f['labour_m'])}** of labour and {money(f['transport_m'])} of operated car transport. Including associated burdens adds {money(f['installed_m'])} to installed cost. The total includes the credits once.

[October 2026 Baghdad wages]({E['market']}) · [Pay by trade](daily-pay.csv) · [Crew allowances](../installation.toml) · [Support and installation basis](installation-basis.csv) · [Work by task](installation.csv) · [IRENA solar labour comparison, table 5]({q['solar_source']})

Match quotations to receiving, lifting, rigging, temporary protection, assembly, electrical work and signed tests. Price excluded items once. Get local returns for every governorate. A reported wage is a proxy for a paid shift. Productivity and retention terms need agreement. Compare the earlier [component and civil checks](DELIVERY.md) before replacing unit rates.


## The factory must keep feeding the railway

For {r['fleet']} trains, assemble {r['factory_cars']} cars in {w['days']} working days. The test fits {w['capacity_sets']} trains in {w['final_day']:.1f} days with a bay, an end-test lane and a set test road offline. At this build rate, the actual order finishes on day {w['order_day']:.1f}. The enlarged factory provides {w['assembly_bays']} bays and {num(z['floor_m2'])} m² under cover, with a total land request of {z['land_m2']/1e4:.1f} ha. The direct plant provision is {money(r['works_m'])}, including an increase of {money(r['factory_increment_m'])}. The expanded works for both orders cost {money(d['works_m'])} cumulatively. Do not charge the first works twice.

- Plan {z['positions_per_shift']} production and support positions per shift and {z['roster']} workers with relief. Procure {z['body_jigs']} body jigs, {z['bogie_jigs']} bogie jigs, {z['crane_cells']} crane cells, {z['carriers']} carriers and {z['pack_docks']} battery positions. Confirm supplier machining, coating and inspection slots and demonstrate rework on pilot cars.
- Store {z['storage_cars']} complete kits, {z['frame_buffer']} frames and {z['storage_sets']} complete trains clear of production and test roads. Protect floor space for {z['delayed_cars']} kits under the disruption test. Reserve a separate {industrial.T['trial_track_m']/1000:.1f} km proving strip.
- Contract {z['installed_mva']:.0f} MVA for a {z['estimated_peak_kw']/1000:.2f} MW estimated peak and {z['remaining_kw']/1000:.1f} MW with one supply block lost. Standby units cover a {z['shutdown_kw']/1000:.1f} MW shutdown. Pay for {z['production_kwh']/1e6:.1f} GWh during production independently of railway solar power.
- The proposal assumes an accelerated factory start. Challenge that sequence against [Dunnottar]({study['dunnottar']}) and [Hagerstown]({study['hagerstown']}). Their scales and timelines are comparisons. Check building rates against [Baghdad permits]({E['building_permits']}) and [completed buildings]({E['completed']}). The estimating rate allows {industrial.T["building_uplift_year"]:.0%} each year to bring the building comparisons to 2026. Verify that assumption against tenders. Confirm the foundations, slab, crane reactions, ventilation, power, fire protection and test roads with a contractor.

**Protect the first fare date.** Allocate each inspection team a separate slot on the common proving strip. Hold space for {first["max_dispatch"]} trains between factory release and acceptance. Bring protected depot storage into use by month {first["stabling_ready"]:g} for the {first["stabled_before_workshop"]} trains accepted before full workshop access. Prove the connection, isolation and temporary security first. Phase 1 allows {first["individual_teams"]} inspection teams. If a separate expansion goes ahead, start its train batch after the last Phase 1 train. The faster second batch needs {next_batch["individual_teams"]} teams and {next_batch["max_dispatch"]} dispatch spaces.

**Track battery wear from first service.** With full duty from month {m09["first_month"]}, M09 reaches {m09["fixed_cycles"]:,.0f} cycles per train by the first funded renewal in month {m09["first_renewal_month"]} if only {m09["working"]} trains work. Rotate at least {m09["required_in_rotation"]} against the {m09["cycle_limit"]:,} cycle allowance. Sharing duty across all {m09["assigned"]} trains brings this to {m09["rotated_cycles"]:,.0f}. Log pack age, heat, commissioning and test duty. Reserve earlier replacement funds if trials, calendar ageing or restricted rotation shorten life. [See every route](rotation.csv).

[Train-by-train release dates](production.csv) · [Train works](train-works.csv) · [Workstation loading](factory-lanes.csv) · [Area allocation](plant-area.csv) · [Itemised equipment](plant-order.csv) · [Basis](../industrial.toml)

On T03, duty including empty runs calls for at least **{t03["required_in_rotation"]} of {t03["assigned"]}** trains in rotation. Sharing the work with spares reduces battery cycles. Prove that enough sets are available during maintenance and disruption.

{industrial_choice(review["founding"])}

## Equipment in the proposal

Target {chosen["storage_hours"]} hours of storage at average load, {chosen["factory_margin"]:.0%} extra train production capacity and {chosen["critical_spares"]:.0%} critical equipment spares. Keep a {industrial.T["firm_margin"]:.0%} factory power margin after losing one feed. Starting series work in month {timing["first_proven_month"]} before type approval exposes the company to rework. The minimum still has the highest conditional passenger distance per discounted dollar. Value the avoided interruptions before authorising extra equipment. The expansion study tests more capacity. It is not an order. Price permanent structure, platform dimensions and clearances against verified future loads. Reserve space for expansion and specify replaceable equipment with standard connections.

The {r['depots']} opening depots require {r['workshops']} maintenance bays. Allow {access['land_m2']/10000:.2f} ha for the railway alone and seek {access['enquiry_m2']/10000:.2f} ha including plot margins and road approaches. The separate growth allowance for rail facilities is {(r['reserved_depot_m2']+r['reserved_access_m2'])/10000:.2f} ha for {r['land_sets']} trains. Doubling land capacity still leaves a gap to the ultimate {r['ultimate_sets']}-set service, which needs {r['ultimate_land_m2']/10000:.2f} ha. An increase of 20% in demand would need {r['growth_sets']} trains. Reserve space and connections, then verify the depot throat, rescue paths, stabling and platform throughput.

[All 69 comparisons](configurations.csv) · [Line checks](lines.csv) · [Standby provision](standby.csv) · [Shared engineering rules](../../../engineering/operating-reserves.toml) · [Inputs and identities](basis.json)

## A normal day and a difficult one

The passenger timetable and fixed sites require {r['load_gwh']:.1f} GWh a year. Adding {access['grid_gwh']:.1f} GWh from the grid for empty trains, the {r['pv_mwp']:.1f} MWp array and {r['stationary_mwh']:.1f} MWh battery supply **{r['normal_share']*ratio:.1%}** of the combined load, or {r['degraded_share']*ratio:.1%} with 25% less generation. The hourly dispatch covers the passenger timetable and sites only. Check the timing, peak demand and contingency supply for empty trains when depot paths are fixed. Changing only those two items adds {money(solar['installed_increment_m'])} before sourcing to the earlier configuration. The full order also buys chargers, spares and production and delivery capacity.

**Where would empty trains charge?** The annual allowance for empty trips implies {delivered_gwh:.1f} GWh delivered to trains after charging losses. Even if all {chargers} workshop chargers delivered {kw} kW each all year, they could supply only {depot_max_gwh:.1f} GWh. Identify at least {max(0, delivered_gwh - depot_max_gwh):.1f} GWh elsewhere, for instance at stations. Check spare charging time, summer capacity and outages hour by hour. The annual budget already pays for the energy. The hourly outage calculation below covers scheduled service and fixed loads only.

The stress combines heat, dust, unavailable equipment, delayed trains and passenger growth. Storage starts from the simulated state of charge. Only {num(r['covered'])} of {num(r['trials'])} two-hour starts are covered. Provide alternative supplies and a tested emergency response. Keep railway protection and evacuation first. Consider electric feeders, cooling shops, workshops, public charging, water services, computing or export only after operational reserves. No electricity sales are counted.

[Hourly energy](hourly.csv) · [Generation choices](solar.csv) · [Possible secondary uses](secondary.csv) · [Charging and running times](retiming.csv)

The longer stop trial uses {trial_times}, with allowance for isolation time. On the original battery this takes {trial_sets} trains in service, {trial_sets-r["active"]} more than planned. When regenerative braking returns no energy, {sum(x["zero_regen_margin_kwh"]<0 for x in dwell)} of {len(dwell)} lines still have an energy deficit. Agree duties for these conditions before specifying the chargers and fleet.

The priced 400 kWh per car and 96 kWh emergency provision remain provisional. Check 450 and 500 kWh per car and 150 kWh emergency packs with axle loads, braking, thermal duty, charging, longer stops, service frequency and the additional trains. The two priced 24 kW cooling units per car fail the hot-stop test. Price 45 and 50 kW alternatives after checking weight, local air paths, electrical load and performance with one unit unavailable. No redesigned unit or supporting structure is qualified.

[Train changes](mechanical.csv) · [Duty](battery-service.csv) · [Line margins](battery-lines.csv) · [Cooling tests](cooling.csv) · [Opening fares](opening-fares.csv)

## How to audit the investment

Read [route milestones](concurrent.csv), [crew assignments](crews.csv), [handover lots](handover.csv), [extra site equipment](acceleration.csv), [capital](funding.csv), [cash calls](order-calls.csv), [stage cash](stage-cash.csv), [bills](stage-bill.csv), [renewals](reserve-renewals.csv), [quarterly funding](reserve-quarterly.csv) and [financing stresses](finance-tests.csv) with the [published plan](plan.json). The costs of a particular order are incremental. The physical systems at the end of the second order are cumulative. Run `python3 -m cities.Iraq.publish --check` from the root.

In the two Baghdad rows of `configurations.csv` for each equipment choice, `funding_m` is cumulative cost through opening. The historical field `through_opening_m` there records cumulative shareholder capital. In `funding.csv` the same field records the total cost of each individual order, including loans. In `finance-tests.csv` the `headroom_m` column compares the cost with the earlier $2bn budget. The current request starts from the works, repayments and reserves. It has no fixed capital ceiling.

Estimates as of 30 December 2026. No wage package, industrial quotation, land grant, engineering release, borrowing or authority to operate is established by this analysis.
"""
    )


def stage_reader(folder, review):
    """Explain the first order using only the standalone commercial cash ledger."""
    case = review["alone"]
    (f,) = case["facilities"]
    t = case["terms"]
    a = review["pair"][0]
    p = a["programme_bid"]
    calendar = review["assumptions"]["calendar"]
    survey = calendar["depot_survey"]
    access = p["depot_access"]
    sites = "\n".join(
        f"| {s['id']} on {s['trunk']} | {s['latitude']:.4f}° N, {s['longitude']:.4f}° E | "
        f"{s['turnout_km']:.2f} | {s['offset_m']:+} | {s['assigned']} | {s['bays']} | {s['road_m']} |"
        for s in access["sites"]
    )
    ring = [x for x in access["movements"] if x["line"] == "M09"]
    ring_paths = " and ".join(
        f"{x['working']} via {access['contacts'][x['station']]['trunk']} at km "
        f"{access['contacts'][x['station']]['trunk_km']:.2f}"
        for x in ring
    )
    full = review["pair"][1]
    whole = review["both"]["terms"]
    comparison = "\n".join(
        f"| {' + '.join(x['codes'])} | {x['km']:.1f} | {x['sites']} | "
        f"{x['transfers']} | {num(x['reached'])} | {num(x['places'])} |"
        for x in stage_access.opening_review()
    )
    link = access["approach_m"] / access["links"]
    land = review["founding"]["land"]
    permits = "\n".join(
        f"| {k.title()} | {v} | Pending |" for k, v in land["approvals"].items()
    )
    detail = land["site_b"]
    t02 = next(s for s in access["sites"] if s["trunk"] == "T02")
    local_spares = t02["assigned"] - t02["working"]
    dispatch = access["dispatch_loads"]
    later = full["programme_bid"]["depot_access"]["dispatch_loads"]["T03"]
    required = stage_access.destinations()
    fleet = review["cases"]["Order1"][rs.PREFERRED]
    dates = "\n".join(
        f"| {x['line']} | {x['km']:.2f} | {x['calls']} | {x['working']} | "
        f"{x['new_sets']} | {x['held_bays']} | {x['earn_month']} |"
        for x in p["routes"]
    )
    calls = "\n".join(
        f"| {x['year']} | {money(x['equity'])} | ${x['equity']/100:.2f}m | "
        f"{money(x['bank_draw']+x['buyer_draw'])} | {money(x['works'])} | {money(x['receipts'])} |"
        for x in case["annual"][: f["opening"] // 4]
    )
    joint = contrast(review, trial="both")
    (folder / "README.md").write_text(
        f"""# Baghdad’s eight-line vision and the first four lines

[Investor brief](../Iraqi-Railway-Company/Investor-brief.pdf) · [Capital workbook](../Iraqi-Railway-Company/Baghdad-capital.xlsx) · [Funding terms](../FUNDING.md) · [Production and pay](PRODUCTION.md)

Protect **{full['km']:.1f} km and {full['sites']} stations** for three rings, four through routes and a local link. Seek a 35-year concession from financial close. **Phase 1** would finance four complete lines, including the depot connections and a train factory. Start all four together. Seek permission to open T01, T03 and M09 after month {p['fare_month']}, with T02 following after month {p['latest_month']}. Basmaya is funded from the start.

![Seven cross-city and circular services and one local link in Baghdad. The coloured routes form Phase 1 and grey routes complete the city plan.](network.svg)

| Investment | Complete routes | Route km | Station sites | Residents within 1.3 km on foot |
|---|---|---:|---:|---:|
| Phase 1 | M09, T01, T02, T03 | {a['km']:.1f} | {a['sites']} | {num(a['reached'])} |
| Later additions | M15, M16, T04, U01 | +{full['km']-a['km']:.1f} | +{full['sites']-a['sites']} | +{num(full['reached']-a['reached'])} |
| Full Baghdad vision | All eight | {full['km']:.1f} | {full['sites']} | {num(full['reached'])} |

## Where could passengers travel in Phase 1?

- **T01** runs between the Baghdad airport forecourt and Nahrawan. Check the secure onward connection to the terminal. The mapped Nahrawan centre is a {num(required['Nahrawan']['walk_m'])} m walk from a stop.
- **T02** serves Basmaya (Bismayah) on the way to Al Hafriyah. Check the {num(required['Basmaya']['walk_m'])} m walking route from the mapped centre and provide feeder connections.
- **T03** serves Abu Ghraib between Al Nasr Wal Salam and Khan Bani Saad. Its nearest stop is {num(required['Abu Ghraib']['walk_m'])} m from the mapped town point.
- **M09** links the through routes at five interchanges. Change at the ring to reach another line on one fare. Only one interchange connects T01. Plan a replacement bus service for interruptions there.

The through routes share no stops with each other. The [walking survey](walks.json) compares the earlier three lines with each single ring that can connect all three through routes. The last row adds a second ring. Count each station and resident once per option. These are mapped paths and places, subject to field checks. They measure access, not ticket sales.

| Routes compared | km | Stations | Interchanges | Residents within 1.3 km | Destinations |
|---|---:|---:|---:|---:|---:|
{comparison}

M09 brings the most residents within reach per kilometre among the four-line options. M15 is shorter and adds central connections. M16 reaches more residents overall but requires a longer alignment. Protect both rings, the north–south T04 and U01 now, with separate financing later.

{journey_review(review['founding']['journeys'])}

{alternatives(review)}

## When could passengers travel?

| Line | km | Stops | Trains in use | With spares | Bays to check | Earliest month |
|---|---:|---:|---:|---:|---:|---:|
{dates}

The {a['sites']} stations include interchanges. At peak, trains run every {t['interval']} seconds. Across the four lines, {fleet['active']} trains cover both directions and {fleet['spare']} provide reserve. {a['ground']:.1f} km can follow protected ground-level routes subject to crossing and drainage checks. Baghdad has no tunnels in this plan.

## How will trains reach a depot?

Seek three sites beside protected ground-level track outside the centre. The working tracks, workshops and rail links require **{access['land_m2']/10000:.2f} ha**. The plot search covers **{access['enquiry_m2']/10000:.2f} ha** including spare space within each rectangle and the access roads. Neither figure includes the train factory.

| Site | Approximate centre | Turnout km | Offset m | Trains incl. spares | Bays | Access road m |
|---|---|---:|---:|---:|---:|---:|
{sites}

The desktop check projects each yard {survey["along_m"]} m along the track to its near edge on T01 and T03. Use {t02["along_m"]} m for T02. The direction follows the tangent over {survey["tangent_half_m"]} m each side of the turnout. Positive offsets lie to the left looking towards increasing kilometres. The rectangles include space beyond the measured track and workshop areas. Confirm track fans, train clearance, emergency access and safe walkways.

**Site B on T02.** The initial search at km 83.76 overlapped mapped farmland. Inspect km {t02['turnout_km']:.2f} first. The alternative plot avoids that field, with a {detail["voltage_v"]/1000:.0f} kV line about {detail["nearest_utility_m"]:.0f} m from the plot and approach. The mapped road to Route 6 crosses the railway and a second high-voltage line. Survey both crossings, seasonal water, occupation, ownership and the load capacity of the existing road. The estimate allows for the new road link. Utility relocation, third-party road upgrades and compensation need local prices.

[The land map](../Iraqi-Railway-Company/Investor-brief.pdf#page=13) shows the {sum(map(len,land["road_groups"].values()))} mapped crossing groups, {len(land["railway_crossings"])} railway crossings away from passenger interchanges and the requested plots. Site B’s road reaches [T02 at km {detail["crossing_km"]:.3f}](../../Baghdad/concession/crossings.csv) and crosses a [400 kV line](https://www.openstreetmap.org/way/{detail["other_way"]}). The [other line](https://www.openstreetmap.org/way/{detail["supply_way"]}) passes close to the plot. Check easements, safe clearances and diversion costs with the owners.

| Subject | Evidence or approval to request | Status |
|---|---|---|
{permits}

Request rent-free use for the concession term. Agree public compensation duties, utility diversions and the cost of temporary land, return standards and commercial rights in writing. The preliminary rectangles in `founding.land` are for inspection. No title, cadastral boundary or clearance has been confirmed.

Allow {money(access['road_cost_m'])} directly for roads and {money(access['direct_m'])} for **three depot leads, two connecting curves, signals and {access['connection_points']} main-line turnouts**. At each of the {access['junctions']} places where a connection meets a running line, price one turnout, a two-turnout crossover and additional signalling to allow return movements. The depot equipment allowance covers {a['delivery']['vehicle']['approaches']} rail links. The net extra for rail connections after project allowances is {money(access['installed_addition_m'])}. Confirm the provisional {link:.0f} m per link. These tracks add no passenger route kilometres.

A shared passenger platform does not let trains switch lines. Each M09 working train needs a path to and from its assigned yard. Allow {ring_paths}. Split the working trains equally between clockwise and anticlockwise runs at each yard. Verify gradients, turnouts, reversals, separation from passenger services, signalling and rescue arrangements.

Allow {calendar["depot_access"]["round_trips_daily"]} return trip per working train each day. Position half the through trains at each end. This allows {num(access['empty_km_year'])} empty train-km a year. Apply the service average for running costs and charge all extra electricity at the grid rate. With upkeep this adds {money(a['rates']['optimised']['upkeep']['depot_movements'])} a year. Check starting positions, depot capacity, energy, battery rotation and replacements against a timed operating plan.

{overnight(review['founding']['overnight'])}

**Check the spare trains by depot.** T02 has passenger interchanges with M09 but no connecting track to another yard. Site B has {t02['assigned']} trains for {t02['working']} duties and {local_spares} spares. If {local_spares+1} of the {fleet['delayed_sets']} unavailable trains in the disruption study were at B, T02 would fall one train short even though the fleet as a whole has enough. Test the local maintenance plan and reduced service before relying on the spare fleet.

**Prove the first departures.** In one dispatch of the working fleet, up to {dispatch["T01"]["trains"]} empty trains would use the same stretch of T01 in one direction and {dispatch["T03"]["trains"]} on T03. Agree how to reach the first stations, make the return trips and leave time for track maintenance.

Confirm underground services, survey the soil and resolve {p['held']} structural bays. Allow six months to commission each line. Demonstrate braking, evacuation, power during outages, cooling and accessible transfers before service.

[Route dependencies](routes.csv) · [Construction teams](construction.csv) · [Track handovers](handover.csv) · [Train deliveries](production.csv) · [Minibus connections](../data/FEEDERS.md)

## How is the work paid for?

The installed estimate is **{money(f['installed'])}** in 2026 US dollars. Allow another {money(f['total']-f['installed'])} for formation, financing and reserves. The requirement through opening is **{money(f['total'])}**. Shareholders would commit {money(f['equity'])} together, paying {money(f['first_year_cash'])} for year one. Banks would have to lend {money(f['buyer']+f['bank'])}. Secure all commitments before placing orders.

| Year from close | Equity call | Per 1% stake | Loans drawn | Works | Fares |
|---|---:|---:|---:|---:|---:|
{calls}

These are selected cash movements in millions. Shareholders subscribe at the beginning of each year. Year two continues paying for the same four routes. Before T02 opens, allow {calendar["interim_demand"]:.0%} of ramped fares on released lines. Early fares depend on the safety approvals. Follow the [quarterly movements](quarterly.csv) for timing, fees, reserves and cash carried forward.

The revenue projection assumes {num(t['daily'])} paid journeys per day, with feeders, at an average {price(t['ticket'])}. Shops, advertising and other commercial income are excluded from the cash available to repay loans. At minimum, cash available for debt payments is {t['coverage']:.3f} times the amount due. With 10% fewer trips and 25% less solar yield coverage is {joint['cover']:.4f}, just above the {raises.MIN_COVER:.2f} minimum. The loan is sized to this constraint.

## When should the other four lines follow?

Reserve their corridors from day one. The model also checks an expansion financed one year after the first close using the same fare and demand assumptions. The change in value to all shareholders is **{money(whole['increment_npv'])}** discounted at {raises.HURDLE:.0%}. The extra commitment falls short of that target. Revisit the timing and seek verified demand, scope and credit terms before a new share issue. The separate [metropolitan study](../../Baghdad/concession/README.md) explores mature service and commercial activity across the full city. Its passengers and income cannot be added to this offer.

The extra rings would also concentrate empty trains on T03. One dispatch of the full working fleet sends {later['trains']} trains from km {later['from_km']:.2f} towards km {later['to_km']:.2f} on that line. A three-hour window would allow only {10800/later['trains']:.0f} seconds per train before any margin for crossings or passenger trains. Compare staggered starts, overnight stabling and additional connections. This example is a planning check. The train paths remain unproved.

## Which records belong to this proposal?

Read `first` in [plan.json](plan.json) and `first only` in [annual cash](annual.csv), [loans](facilities.csv), [investor returns](subscriptions.csv), [quarterly lender exposure](lenders.csv) and [funding ratios](tests.csv). [Cost changes](revisions.csv), [installed items](bills.csv), [renewals](renewals.csv) and [labour](labour-order.csv) separate the orders. For [equipment details](configurations.csv) use `Order1` and `{rs.PREFERRED}`.

In these files, `anchor` means the first annual call for each order and `partner` the subsequent calls. Both come from the same shareholder group. `start_investor` covers the entire Phase 1 group (Stage 1 in the calculation files). Use `all` for the consolidated equity account. The earlier budget is a comparison only. In [the risk calculations](finance-tests.csv), filter for `Order1` and `proposed`. Under `joint cost delay`, `irr` assumes all calls are rescheduled before signing. The `after_two_calls` columns preserve the first two payments. Read the annual calls from left to right in millions. These views assume identical revised credit and total equity.\n\nA possible extension is recorded separately under `with_extension` or `two closes`. It needs its own decision. The [GIS file](network.geojson) marks those routes with stage 2. The [component checks](DELIVERY.md), [quote tool](Quote-check.html) and [earlier engineering account](reference/README.md) retain the original scope for comparison and supplier enquiries.
"""
    )


def overnight(study):
    timing = study["assumptions"]
    bids = study["bids"]
    first = bids["Order1"]
    t = first["passenger"]["T03"]
    c = first["sites"]["C"]["at_turnout"]
    rows = []
    for key, label in [
        ("Ready", "Two lines"),
        ("ThreeLines", "Three lines"),
        ("Order1", "Phase 1"),
        ("Order2", "All eight"),
    ]:
        for name, s in bids[key]["sites"].items():
            parts = s["groups"]
            rows.append(
                f"| {label} | {name} on {s['line']} | {parts['lead']['moves']} | "
                f"{parts['decreasing']['moves']} / {parts.get('increasing',{}).get('moves',0)} | "
                f"{s['trunk_clear_min']:.1f} | {s['spare_before_protection_min']:+.1f} | "
                f"{s['outside_each_equal_wave_at_least']} | {s['at_turnout']['outside_each_equal_wave_at_least']} |"
            )
    return f"""### Can every train get home and out again?

**A completely empty passenger line leaves too little time.** Allow {timing['empty_separation_s']} seconds between empty trains as a trial. Keep {t['departures_each']} passenger departures each way from 06:00 to 23:54. The last T03 train arrives about {(t['last_arrival_s']-86400)/60:.0f} minutes after midnight. With all passengers off the trunk, two separate waves for returns and launches would already overrun by **{-first['sites']['C']['spare_before_protection_min']:.1f} minutes** at C, before setting any time aside for maintenance.

| Contract | Depot | Leave depot | Pass turnout each way | Clear minutes | Spare minutes | Move earlier or later per wave | At turnout alone |
|---|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

Read the two flows in the direction of decreasing and increasing route kilometres at the depot. They include trains passing from other depots. Reverse them overnight for returns. Clear minutes run from the last arrival to the next first departure. Spare minutes subtract the two shortest possible waves. Negative means a shortfall even with no maintenance. On each lead and running rail count the gaps between trains, adding the shortest approach and the shortest onward trip at 72 km/h. Ignore stops and acceleration, so the result favours the railway.

The last two columns protect **{timing['protected_min']} minutes** for work and split the remaining time equally between waves. Each shows a minimum number of moves per wave needing another slot or place to wait. The first keeps the whole trunk empty of passengers. The second allows passenger service elsewhere and checks only trains heading towards lower kilometres at that turnout and their returns. The cases overlap. Do not add them.

At C there are at most {c['last_to_first_upper_min']:.1f} minutes between the last passenger train away from the low end and the first one towards it. Allow for the depot lead and one gap from each passenger train. At most {c['decreasing_limit']} returns and {c['decreasing_limit']} launches fit around the work period. Even this local test displaces at least {bids['Ready']['sites']['C']['at_turnout']['outside_each_equal_wave_at_least']} moves each way with two lines and {bids['ThreeLines']['sites']['C']['at_turnout']['outside_each_equal_wave_at_least']} with three. Sharing M09 between two depots in Phase 1 eases this particular constraint.

**Require a 24-hour timetable before committing capital.** Try returning some trains after the evening peak and sending others out between passenger departures. Check conflicts at both ends of the curves, overnight charging, rescue, terminal occupancy and first departures in both directions. Retain all passenger trips. Price any new protected stabling, crossovers or added empty running before relying on the returns. No additional sites or operating rights are assumed. See `founding.overnight` in [plan.json](plan.json)."""


def alternatives(review):
    """Founders decide on feasibility scope before the investment closes."""
    evidence = review["founding"]
    scopes = evidence["alternatives"]
    reference = raises.RULES["founders"]
    delayed = evidence["defer"]
    slow, fast, three, first = (
        scopes[k] for k in ("TwoLines", "Ready", "ThreeLines", "Order1")
    )
    names = ["T03 + M09", "T03 + M09 + M15", "Phase 1"]
    rows = []
    for label, r in zip(names, (fast, three, first), strict=True):
        rows.append(
            f"| {label} | {r['km']:.1f} | {r['sites']} | {r['fleet']} | "
            f"{num(r['paid_daily'])} | {num(r['paid_per_million'])} | {money(r['installed_m'])} | "
            f"{money(r['funding_m'])} | {money(r['equity_m'])} | {r['equity_irr']:.2%} |"
        )
    finance = []
    for label, r in zip(names, (fast, three, first), strict=True):
        finance.append(
            f"| {label} | {money(r['loan_m'])} | {money(r['bank_m'])} | {money(r['first_call_m'])} | "
            f"{r['coverage']:.3f}× | {r['annual_joint']:.4f}× | {r['first_half_joint']:.4f}× | {money(r['quarter_gap_m'])} |"
        )
    authority = reference["reference_commit"]
    return f"""## How much railway should the founders study?

FAY Engineering Consultant’s 30 December 2026 discussion paper reviewed the [29 December three-line proposal](https://github.com/modernecotech/OpenSourceRail/blob/{authority}/cities/Iraq/Baghdad-stages/plan.json). That edition needed {money(reference['reference_total_m'])} including {money(reference['reference_equity_m'])} of equity and projected {reference['reference_equity_irr']:.2%} before tax. Retain Baghdad as the starting point. A short Hillah line would spread the factory, control and maintenance costs over fewer journeys.

The **four-line proposal** reaches all four priority destinations. Before choosing the scope of detailed feasibility, compare two independent ways to start smaller. Each has its own commitments, walks, minibus assignments, crew schedule, maintenance, solar supply, renewal savings and loan sizing. All use the same 35-year concession, five-minute peaks, {price(raises.TICKET)} collected fare, {raises.DAYS} equivalent days, labour premiums and zero income from sales in shops or public support.

| Contract | km | Stations | Trains | Paid trips per mature day | Trips per day per $1m funded | Installed | Through opening | Equity | Nominal equity IRR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

| Contract | Export credit | Iraqi loan | Year one equity | Lowest annual cover | Joint stress | First six months under stress | Quarter 18 cash gap |
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(finance)}

Stress holds loans fixed while paid trips fall 10% and solar output falls 25%. Retain the previous quarter’s surplus, agree draw rules and ask lenders when the covenant applies. The separate [fare and timing review](../FUNDING.md) shows the four-line cash risks. None of these amounts is an offer of credit.

**Funding two lines alone differs from opening two first.** With two, commit only to T03 and M09. Keep two suburban sites on T03 and connections for the ring. Open after month {fast['first_month']} if approved. With three, both start together, but sign for M15 before construction and target its opening after month {three['last_month']}. Deferring M15 saves {money(delayed['funding_saved_m'])} in upfront financing including {money(delayed['equity_saved_m'])} in equity. The smaller railway gives up {num(delayed['paid_lost'])} paid trips a day.

The two-line comparison keeps the {fast['bays']} assembly bays of the three-line factory to bring fares forward. Buying {slow['bays']} bays would save {money(delayed['factory_increment_m'])} installed but push sales to month {slow['first_month']}, with a modelled {slow['equity_irr']:.2%} equity return. Both buy {fast['fleet']} trains. The comparison counts early service at a reduced ramp until the four-year funding period ends. It pays running costs and renewal deposits throughout early service. Do not count a future city order to fill the factory.

For the figures reviewed by FAY use the historical link above. In [plan.json](plan.json) read `first` for the offer, `founding.alternatives` for the comparisons and `founding.evidence` for the priced works and dated cash. `Ready` is the faster two-line programme, `TwoLines` the smaller factory, `ThreeLines` the revised reference and `Order1` Phase 1. Each needs its own demand and operating proof."""


def journey_review(data):
    study = data["peak"]
    example = study["examples"]["medical_city"]
    hours = example["seconds"]
    compare = study["cases"]["three"]["to_phase1"]
    assumptions = study["assumptions"]
    road = data["road_comparator_min"]
    scenarios = ("two", "three", "phase1", "full")
    rows = []
    for key, title in (
        ("abu_ghraib", "Abu Ghraib"),
        ("al_adil", "Al-Adil"),
        ("al_kadhimiya", "Al-Kadhimiya"),
    ):
        counts = [
            " / ".join(
                num(study["cases"][k]["origins"][key]["within"][str(n)])
                for n in assumptions["threshold_minutes"]
            )
            for k in scenarios
        ]
        rows.append("| " + " | ".join([title, *counts]) + " |")
    trips = []
    for key in ("medical_city", "medicine", "airport", "theatre"):
        trip = study["examples"][key]
        stops = trip["seconds"]
        trains = " to ".join(x["line"] for x in trip["legs"])
        trips.append(
            f"| {trip['origin']['name']} | {trip['destination']['name']} | {trains} | "
            f"{num(trip['origin']['total_m'])} + {num(trip['destination']['total_m'])} | "
            f"{(stops['running_s']+stops['dwell_s'])/60:.1f} | {trip['minutes']:.1f} | "
            f"{data['slower']['trips_min'][key]:.1f} |"
        )
    return f"""### What can a passenger reach?

The [illustrated trip](../Iraqi-Railway-Company/Investor-brief.pdf#page=4) starts at the mapped centre of Abu Ghraib. Board T03 towards Khan Bani Saad. Change at the western interchange (T03 km {example['legs'][0]['alight_km']:.2f}) and take clockwise M09 two stops to `{example['destination']['station']}`. Walk to Imamain Al-Kadhimain Medical City. Allow {hours['waiting_s']/60:g} minutes of waiting, {hours['transfer_walk_s']/60:g} minutes to change, {(hours['entry_s']+hours['exit_s'])/60:g} for station entry and exit and one {price(raises.TICKET)} fare. If the same road trip takes {road:g} minutes this would save {road-example['minutes']:.1f} minutes. No road time has been measured.

| Start marker | Destination marker | Trains | Approach + exit, metres | On train, min | Total, min | Slower walk, min |
|---|---|---|---:|---:|---:|---:|
{chr(10).join(trips)}

The first two hospital-area trips are possible with T03 and M09. Phase 1 adds the airport and theatre journeys. The clock includes intermediate stops, an average half-headway wait at each boarding, a {assumptions['station_access_s']}-second entry and exit each and {assumptions['transfer_walk_s']} seconds per change. Walk at {assumptions['walk_m_s']:g} m/s or {data['slower']['walk_m_s']:g} m/s. Verify kerbs, stairs, lifts, private roads, point-to-street joins and airport security. The airport time stops at the map marker. Add home access, any minibus wait and the actual trip to the gate in fieldwork.

**Distinct destinations in 30 / 45 / 60 minutes** include walking alone when faster. A shared stop or another route to the same place never creates another destination.

| Origin | Two lines | Three lines | Phase 1 | All eight |
|---|---:|---:|---:|---:|
{chr(10).join(rows)}

Citywide, changing from three lines to four puts {num(compare['phase1_only'])} new destinations within a station walk and takes {num(compare['case_only'])} out. M15 helps trips from Abu Ghraib into the centre. T01 and T02 open different markets. At the slower walking pace only {num(data['slower']['from_markers']['abu_ghraib']['60'])} destinations remain within an hour of Abu Ghraib in Phase 1. Count actual passenger movements in both directions on workdays, Fridays, holidays and event days, including transfers. Prioritise measured time saved per dollar alongside ticket revenue.

[Mapped paths](../data/journey-walks.json.gz) use the dated Baghdad street network, © OpenStreetMap contributors, ODbL. Times are estimates. For timing, assumptions and point identifiers see `founding.journeys` in [the model](plan.json). With the retained layers available, verify streets and the two power lines from the project root with `.venv/bin/python -m cities.Iraq.journey_geography --check cities/Iraq/data/journey-walks.json.gz`."""


def industrial_choice(evidence):
    manufacturing = evidence["manufacturing"]
    study = manufacturing["contracts"]
    cost, per_car, quote = [], [], []
    for key, label in (
        ("TwoLines", "Two, smaller works"),
        ("Ready", "Two, early opening"),
        ("ThreeLines", "Three lines"),
        ("Order1", "Phase 1"),
    ):
        r = study[key]
        p = r["production"]
        u = r["per_car"]
        prices = r["life"]["prices"]
        groups = [
            money(r["items"][k]["installed_m"])
            for k in ("works", "campaign", "manufacture", "initial_spares", "transfer")
        ]
        cost.append(
            f"| {label} | {p['physical_bays']} | {p['sets']} | "
            + " | ".join(groups)
            + f" | {money(r['local_total']['installed_m'])} |"
        )
        per_car.append(
            f"| {label} | {p['capacity_sets']} | {p['share']:.1%} | {p['mean_bay_load']:.1%} | "
            f"${num(u['ordered']['fixed_setup_usd_car'])} | ${num(u['full_capacity']['fixed_setup_usd_car'])} | "
            f"${num(u['half_order']['fixed_setup_usd_car'])} | ${num(r['manufacture_installed_usd_car'])} |"
        )
        quote.append(
            f"| {label} | {money(r['life']['local_scope_pv_m'])} | "
            f"${num(prices['local_proof_and_service']['delivered_unit_usd'])} | "
            f"${num(prices['works_already_sunk']['delivered_unit_usd'])} |"
        )
    current = study["Order1"]
    works = current["factory"]
    first = study["Ready"]
    later = manufacturing["return_m15"]
    staged = later["cases"]["retain"]
    upgrade = manufacturing["upgrade_m15"]["cases"]["match_larger"]
    smaller = study["TwoLines"]["production"]
    ready = first["production"]
    d_yard = [
        next(
            s
            for s in evidence["evidence"][key]["yard_access"]["sites"]
            if s["id"] == "D"
        )
        for key in ("Ready", "ThreeLines")
    ]
    lot = later["separate_lot"]
    lifetime = current["life"]
    return f"""## Does the order justify the factory?

The [founders’ comparison](README.md#how-much-railway-should-the-founders-study) separates the cost of equipping a site from the cost of producing its trains. The first table breaks down the installed bill. Each cost is already in the railway total. Start with the two early services T03 and M09. Keeping the bigger factory costs {money(evidence['defer']['factory_increment_m'])} more installed and brings fares forward {evidence['defer']['months_saved']} months at the same order size.

| Contract | Assembly bays | Trains | Fixed works | Start and run plant | Make cars | Initial spares | Move cars | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(cost)}

Phase 1 includes {money(works['process_equipment_m'])} in direct production equipment inside the plant cost. The {money(works['gross_works_m'])} direct factory schedule includes start-up, power and support. It credits {money(works['credited_m'])} for tools already included in the same order and adds {money(works['completion_m'])} to complete the direct bill. The installed split above puts fixed equipment, premises, initial proving and their share of labour and project allowances together. Starting the line, standby and hall lighting appear separately. Car manufacture includes production electricity and support staff. Check for overlap between machinery installation and supplier rigging before any award. Depot recovery equipment stays with maintenance.

| Contract | Capacity trial, trains | Share ordered | Average bay use | Fixed per car ordered | Fixed per car at capacity | Fixed per car at half order | Installed manufacture per ordered car |
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(per_car)}

Divide the fixed works cost by six times each whole train count. Round half orders down. Buying half the two-line order would spread the same plant over {first['per_car']['half_order']['sets']} trains. Fewer vehicles would require a fresh timetable. The capacity trial covers {first['production']['window_days']} working days and leaves slack for faults. A filled production window could miss the earlier service date. No future order earns revenue in this decision.

### Compare imported trains on equal terms

| Scope | Present cost of local supply | Import limit per six-car train | Import limit once fixed works are committed |
|---|---:|---:|---:|
{chr(10).join(quote)}

Ask for one delivered, duty-paid and offloaded train price including initial spares. Below the limit an import could cost less, subject to matched performance, parts, energy, training, maintenance, life and warranty. These are break-even prices. No supplier has quoted them. Keep Iraqi testing, dispatch, inspection, charging and maintenance equipment in the first comparison. After committing the works, credit no saving on those fixed assets.

Use a {lifetime['real_discount']:.0%} real discount rate, {lifetime['operating_years']} full operating years and the partial operating quarters. Include upkeep, tool renewals, traction and emergency batteries, major fleet renewal and handback. Common running costs cancel. Treat the installed comparison at the opening date, separate from the equity and loan schedule. Recalculate origin, foreign exchange, procurement lead time and lending for any change of supply.

### What would it cost to add M15 later?

With the larger factory retained, the central ring adds {later['km']:.1f} km, {later['added_sites']} station sites, {later['additional_working']} active trains and {lot['sets']} purchases including spares. Contracting it immediately adds **{money(later['immediate_difference_m'])}** installed. A separate production run after a pause, with protected stabling still available, gives **{money(staged['using_existing_stabling_m'])}**. Re-establishing early stabling raises this to **{money(staged['with_new_early_stabling_m'])}** in the same prices.

The later run includes {money(staged['campaign']['installed_m'])} to restart and run the factory. The direct crane and haul allowance of ${num(1e6*later['field_change_direct_m']['Independent crane and haul fronts'])} already sits in the site works. Inspect {money(later['field_plant_within_remainder']['installed_m'])} of field equipment for possible reuse. No credit is taken. Moving credited tooling between accounts changes sourcing and duty by about ${num(1e6*later['reallocation_only_m'])} without adding capacity.

Starting with {smaller['physical_bays']} bays and then expanding to {ready['physical_bays']} adds {money(upgrade['setup_purchase_m'])} for the fixed works, bringing the later order with new stabling to {money(upgrade['with_new_early_stabling_m'])}. The works would need {ready['plot_m2']/1e4:.1f} ha with room to grow, up from {smaller['plot_m2']/1e4:.1f} ha. Depot D on T03 would grow from {d_yard[0]['assigned']} to {d_yard[1]['assigned']} trains and from {d_yard[0]['bays']} to {d_yard[1]['bays']} maintenance bays. Prove the track layout and the new M15 connection before relying on the land area alone.

Reserve land and connections at the first award. Protect operating platforms and isolate new works. Agree closures, replacement buses, passenger compensation and the route back into service with the authority. Obtain a restart quotation. Inflation, financing, idle equipment, traffic lost during works and those disruption measures remain outside the estimate. A deferred ring has no approved service date or funding line.

See `founding.manufacturing` in [plan.json](plan.json) for itemised costs, equipment retained in Iraq and replacement dates. Verify the factory quotes, machine hours, test capacity and supplier support separately."""
