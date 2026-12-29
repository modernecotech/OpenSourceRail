"""The bid and the delivery team's evidence directory use the same cash ledger."""

from .book import num, money, price
from . import reserve_system as rs, raises, installation, industrial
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
    m09 = first["battery_rotation"][0]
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
    (folder / "PRODUCTION.md").write_text(
        f"""# Iraq | Build for reliability and future growth

[Illustrated delivery plan](../Iraqi-Railway-Company/Investor-brief.pdf#page=12) · [Stage 1 budget and route dates](README.md) · [Feeder contracts](../data/FEEDERS.md)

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

**Protect the first fare date.** Allocate each inspection team a separate slot on the common proving strip. Hold space for {first["max_dispatch"]} trains between factory release and acceptance. Bring protected depot storage into use by month {first["stabling_ready"]:g} for the {first["stabled_before_workshop"]} trains accepted before full workshop access. Prove the connection, isolation and temporary security first. Build the extension in parallel with the first network but start its train batch after the last Stage 1 train. The second batch needs {next_batch["max_dispatch"]} dispatch spaces.

**Track battery wear from first service.** With full duty from month {m09["first_month"]}, M09 reaches {m09["fixed_cycles"]:,.0f} cycles per train by the first funded renewal in month {m09["first_renewal_month"]} if only {m09["working"]} trains work. Rotate at least {m09["required_in_rotation"]} against the {m09["cycle_limit"]:,} cycle allowance. Sharing duty across all {m09["assigned"]} trains brings this to {m09["rotated_cycles"]:,.0f}. Log pack age, heat, commissioning and test duty. Reserve earlier replacement funds if trials, calendar ageing or restricted rotation shorten life. [See every route](rotation.csv).

[Train-by-train release dates](production.csv) · [Train works](train-works.csv) · [Workstation loading](factory-lanes.csv) · [Area allocation](plant-area.csv) · [Itemised equipment](plant-order.csv) · [Basis](../industrial.toml)

For T03, the longer empty trips mean rotating at least **{t03["required_in_rotation"]} of {t03["assigned"]}** sets as well. The daily pattern needs paths, chargers and maintenance time. Annual energy and wear estimates provide no authority to dispatch a train.

## Equipment in the proposal

Target {chosen["storage_hours"]} hours of storage at average load, {chosen["factory_margin"]:.0%} extra train production capacity and {chosen["critical_spares"]:.0%} critical equipment spares. Keep a {industrial.T["firm_margin"]:.0%} factory power margin after losing one feed. Starting series work in month {timing["first_proven_month"]} before type approval exposes the company to rework. The minimum still has the highest conditional passenger distance per discounted dollar. Value the avoided interruptions before authorising extra equipment. The expansion study tests more capacity. It is not an order. Price permanent structure, platform dimensions and clearances against verified future loads. Reserve space for expansion and specify replaceable equipment with standard connections.

The two opening depots need {r['workshops']} maintenance bays, {access['land_m2']/10000:.2f} ha with access and paid workshop equipment. Protect {(r['reserved_depot_m2']+r['reserved_access_m2'])/10000:.2f} ha for {r['land_sets']} trains. Doubling land capacity still leaves a gap to the ultimate {r['ultimate_sets']}-set service, which needs {r['ultimate_land_m2']/10000:.2f} ha. An increase of 20% in demand would need {r['growth_sets']} trains. Reserve space and connections, then verify the depot throat, rescue paths, stabling and platform throughput.

[All 69 comparisons](configurations.csv) · [Line checks](lines.csv) · [Standby provision](standby.csv) · [Shared engineering rules](../../../engineering/operating-reserves.toml) · [Inputs and identities](basis.json)

## A normal day and a difficult one

The passenger timetable and fixed sites require {r['load_gwh']:.1f} GWh a year. Adding {access['grid_gwh']:.1f} GWh from the grid for empty trains, the {r['pv_mwp']:.1f} MWp array and {r['stationary_mwh']:.1f} MWh battery supply **{r['normal_share']*ratio:.1%}** of the combined load, or {r['degraded_share']*ratio:.1%} with 25% less generation. The hourly dispatch covers the passenger timetable and sites only. Check the timing, peak demand and contingency supply for empty trains when depot paths are fixed. Changing only those two items adds {money(solar['installed_increment_m'])} before sourcing to the earlier configuration. The full order also buys chargers, spares and production and delivery capacity.

The stress combines heat, dust, unavailable equipment, delayed trains and passenger growth. Storage starts from the simulated state of charge. Only {num(r['covered'])} of {num(r['trials'])} two-hour starts are covered. Provide alternative supplies and a tested emergency response. Keep railway protection and evacuation first. Consider electric feeders, cooling shops, workshops, public charging, water services, computing or export only after operational reserves. No electricity sales are counted.

[Hourly energy](hourly.csv) · [Generation choices](solar.csv) · [Possible secondary uses](secondary.csv) · [Charging and running times](retiming.csv)

The priced 400 kWh per car and 96 kWh emergency provision remain provisional. Check 450 and 500 kWh per car and 150 kWh emergency packs with axle loads, braking, thermal duty, charging, longer stops, service frequency and another train. The two priced 24 kW cooling units per car fail the hot-stop test. Price 45 and 50 kW alternatives after checking weight, local air paths, electrical load and performance with one unit unavailable. No redesigned unit or supporting structure is qualified.

[Train changes](mechanical.csv) · [Duty](battery-service.csv) · [Line margins](battery-lines.csv) · [Cooling tests](cooling.csv) · [Opening fares](opening-fares.csv)

## How to audit the investment

Read [route milestones](concurrent.csv), [crew assignments](crews.csv), [handover lots](handover.csv), [extra site equipment](acceleration.csv), [capital](funding.csv), [cash calls](order-calls.csv), [stage cash](stage-cash.csv), [bills](stage-bill.csv), [renewals](reserve-renewals.csv), [quarterly funding](reserve-quarterly.csv) and [financing stresses](finance-tests.csv) with the [published plan](plan.json). The costs of a particular order are incremental. The physical systems at the end of the second order are cumulative. Run `python3 -m cities.Iraq.publish --check` from the root.

Estimates as of 29 December 2026. No wage package, industrial quotation, land grant, engineering release, borrowing or authority to operate is established by this analysis.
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
    lead, other = access["sites"]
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
    (folder / "README.md").write_text(f"""# Baghdad Stage 1 delivery and cash flow

[Investor brief](../Iraqi-Railway-Company/Investor-brief.pdf) · [Cash workbook](../Iraqi-Railway-Company/Baghdad-capital.xlsx) · [Funding terms](../FUNDING.md) · [Production and pay](PRODUCTION.md)

The proposed 35-year concession starts at financial close. Fund the three lines together. Build the depots, factory, guideway, stations and power system in parallel. Open T03 and M09 together, then M15. Each line requires independent approval.

## When could passengers travel?

![Stage 1 with streets, the Tigris and stations](network.svg)

| Line | km | Stops | Trains in use | With spares | Bays to check | Earliest month |
|---|---:|---:|---:|---:|---:|---:|
{dates}

The {a['sites']} stations include interchanges. At peak, trains run every {t['interval']} seconds. Across the three lines, {fleet['active']} trains cover both directions and {fleet['spare']} provide reserve. {a['ground']:.1f} km can follow protected ground-level routes subject to crossing and drainage checks. Baghdad has no tunnels in this plan.

## How will trains reach a depot?

Seek two sites beside ground-level T03 towards Khan Bani Saad. The proposed yards, workshops and access require **{access['land_m2']/10000:.2f} ha** in total. The route study identifies places to inspect. Ownership, occupation, road access, ground conditions and the final track layout remain unverified.

| Location to survey | Distance along T03 from Al Nasr Wal Salam | Possible function |
|---|---:|---|
| {lead['latitude']:.3f}° N, {lead['longitude']:.3f}° E | {lead['centre_km']:.1f} km | Dispatch trains for the two rings |
| {other['latitude']:.3f}° N, {other['longitude']:.3f}° E | {other['centre_km']:.1f} km | Dispatch trains for T03 |

The budget allows for **two depot tracks and two curves between lines**. The eastern passenger interchanges near km {access['contacts']['M09']['trunk_km']:.2f} and {access['contacts']['M15']['trunk_km']:.2f} locate the enquiry. A crossing on the map does not let a train change lines. Require protected turnouts, suitable gradients, clearances, rescue paths and a timed plan to move the trains before releasing construction funds.

The estimate includes {money(access['direct_m'])} directly for four connections, signals and six main-line switches. The depot equipment allowance already covers three connections. The additional cost after project allowances is {money(access['installed_addition_m'])}. Confirm actual lengths against the provisional 600 m per connection. The extra links do not add passenger route kilometres.

The desktop check along {access["trunk"]} projects each yard {survey["along_m"]} m along the track to its near edge. It uses the tangent over {survey["tangent_half_m"]} m each side of the turnout and offsets of {survey["offsets_m"][0]} m left and {-survey["offsets_m"][1]} m right, respectively. The coordinates are rounded survey leads. The plots may be occupied. Check road access, land rights and relocation impacts.

Allow {calendar["depot_access"]["round_trips_daily"]} return trip per working train each day. This amounts to {num(access['empty_km_year'])} empty train-km a year. For T03, allow half the trains to start at each end. Charge these kilometres at the service average for power and maintenance, with grid purchases for all additional electricity. With upkeep on the extra equipment this adds {money(a['rates']['optimised']['upkeep']['depot_movements'])} a year. Check the starting positions, energy, battery rotation and replacement costs against an actual operating schedule.

Confirm underground services, survey the soil and resolve {p['held']} structural bays. Allow six months to commission each line. Demonstrate braking, evacuation, power during outages, cooling and accessible transfers before service.

[Route dependencies](routes.csv) · [Construction teams](construction.csv) · [Track handovers](handover.csv) · [Train deliveries](production.csv) · [Minibus connections](../data/FEEDERS.md)

## How is the work paid for?

The installed estimate is **{money(f['installed'])}** in 2026 US dollars. Allow another {money(f['total']-f['installed'])} for formation, financing and reserves. The requirement through opening is **{money(f['total'])}**. Shareholders would commit {money(f['equity'])} together, paying {money(f['first_year_cash'])} for year one. Banks would have to lend {money(f['buyer']+f['bank'])}. Secure all commitments before placing orders.

| Year from close | Equity call | Per 1% stake | Loans drawn | Works | Fares |
|---|---:|---:|---:|---:|---:|
{calls}

These are selected cash movements in millions. Shareholders subscribe at the beginning of each year. Year two continues paying for the same three routes. Before M15 opens, allow {calendar["interim_demand"]:.0%} of ramped fares on released lines. Early fares depend on the safety approvals. Follow the [quarterly movements](quarterly.csv) for timing, fees, reserves and cash carried forward.

The revenue projection assumes {num(t['daily'])} paid journeys per day, with feeders, at an average {price(t['ticket'])}. Shops, advertising and other commercial income are excluded from the cash available to repay loans. At minimum, cash available for debt payments is {t['coverage']:.3f} times the amount due. With 10% fewer trips and 25% less solar yield coverage is {joint['cover']:.4f}, just above the {raises.MIN_COVER:.2f} minimum. The loan is sized to this constraint.

## Which records belong to this proposal?

Read `first` in [plan.json](plan.json) and `first only` in [annual cash](annual.csv), [loans](facilities.csv), [investor returns](subscriptions.csv) [quarterly lender exposure](lenders.csv) and [funding ratios](tests.csv). [Cost changes](revisions.csv), [installed items](bills.csv), [renewals](renewals.csv) and [labour](labour-order.csv) separate the orders. For [equipment details](configurations.csv) use `Order1` and `{rs.PREFERRED}`.

In these files, `anchor` means the first annual call for each order and `partner` the subsequent calls. Both come from the same shareholder group. `start_investor` covers the entire Stage 1 group. Use `all` for the consolidated equity account. The earlier budget is a comparison only. In [the risk calculations](finance-tests.csv), filter for `Order1` and `proposed`. Under `joint cost delay`, `irr` assumes all calls are rescheduled before signing. The `after_two_calls` columns preserve the first two payments. Read the annual calls from left to right in millions. These views assume identical revised credit and total equity.\n\nA possible extension is recorded separately under `with_extension` or `two closes`. It needs its own decision. The [GIS file](network.geojson) marks those routes with stage 2. The [component checks](DELIVERY.md), [quote tool](Quote-check.html) and [earlier engineering account](reference/README.md) retain the original scope for comparison and supplier enquiries.
""")
