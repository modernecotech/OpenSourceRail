"""The bid and the delivery team's evidence directory use the same cash ledger."""

from .book import num, money, price
from . import reserve_system as rs, raises, installation, industrial
from .delivery import SOURCES as E
from .stage_chapter import contrast


def stage_reader(folder, review):
    alone = review["alone"]
    first, two = review["both"]["facilities"]
    stand = alone["terms"]
    all_stages = review["both"]["terms"]
    c = review["cases"]["Order1"][rs.PREFERRED]
    d = review["cases"]["Order2"][rs.PREFERRED]
    p = review["pair"][0]["programme_bid"]
    routes = "\n".join(
        f"| {i} | {x['line']} | {x['km']:.2f} | {x['calls']} | {x['working']} | "
        f"{x['held_bays']} | {x['controls']} | {x['earn_month']} |"
        for i, o in enumerate(review["pair"], 1)
        for x in o["programme_bid"]["routes"]
    )
    cash = "\n".join(
        f"| {x['year']} | {money(x['works'])} | {money(x['buyer_draw'])} | {money(x['bank_draw'])} | "
        f"{money(x['equity'])} | {money(y['equity'])} | {money(x['receipts'])} |"
        for x, y in zip(review["both"]["annual"][:5], alone["annual"][:5], strict=True)
    )
    pay = "\n".join(
        f"| {title} | {money(first[k])} | {money(two[k])} |"
        for title, k in (
            ("Installed railway", "installed"),
            ("Interest during construction", "interest"),
            ("Premium allowance", "premium"),
            ("Arrangement fees", "fee"),
            ("Commitment fees", "undrawn_fee"),
            ("Formation", "seed"),
            ("Operating cash", "working"),
            ("Debt reserve", "debt_reserve"),
            ("Funding to completion", "total"),
            ("Above $2bn", "gap"),
            ("Buyer loan requested", "buyer"),
            ("Iraqi loan requested", "bank"),
            ("Founding subscription", "anchor"),
            ("Other equity needed", "partner"),
        )
    )
    central = contrast(review)
    joint = contrast(review, trial="both")
    delay = contrast(review, trial="joint cost delay")
    slow = contrast(review, trial="crew delay")
    safe = contrast(review, trial="both", funding="bank buffer")
    split = contrast(review, "Order2", "both", "incremental cover")
    (folder / "README.md").write_text(
        f"""# Baghdad | Open the first three lines in sequence

[Investor brief](../Iraqi-Railway-Company/Investor-brief.pdf) · [Delivery and costs](Delivery-and-costs.pdf) · [Workers, factories and reserves](../Reserves/README.md) · [Feeder routes](../Feeders/README.md) · [Machine-readable plan](plan.json)

Start with the {first['km']:.1f} km order for M09, T03 and M15. At the first close fund the sites, independent crews, utilities, proving line, factory and rolling stock together. Open M09 after month {p['routes'][0]['earn_month']} if the route, trains and emergency procedures receive approval. Start the next order only on a separate investment decision at month 12.

**Stage 1 needs {money(first['total'])}.** This includes {money(first['installed'])} installed, or ${first['installed']/first['km']:.2f}m per route kilometre. A $200m founder needs commitments for {money(first['partner'])} more equity in addition to both proposed loans. The quarter {first['first_unfunded']} cash shortfall rules out starting the whole order on the founding subscription alone.

Invite the lead investor to subscribe ${raises.M["lead_cash"]:.1f}m and seek a second ${raises.M["second_cash"]:.1f}m a year later. Set a separate ${raises.TARGET/1000:g}bn funding limit for each order until investors agree any increase. Model the next close {raises.STEP} quarters after the first. Use a {raises.M["premium_share"]:.0%} allowance on buyer principal for the premium and {raises.M["standby_rate"]:.1%} a year on undrawn loans.

## The route decisions

Run trains every {raises.PEAK} seconds at peak. Reserve at least {raises.M["trial_months"]} months to test each order. Allow each line to open earlier only after its full trial and approval.

| Order | Route | km | Calls | Active sets | Bays held | Last dependency | Earliest release month |
|---|---|---:|---:|---:|---:|---|---:|
{routes}

Count {c['sites']} unique stations in Stage 1. A shared station can have more than one platform call. Order {c['fleet']} six-car trains with {c['spare']} spare. Both orders together reach {all_stages['km']:.1f} km, {d['sites']} stations and {d['fleet']} trains. The route dates run from first close. The second order models no new fares until its three routes are ready. No route is released.

Give each site protected work fronts and staged handovers. Use {p['yards']} casting yards and {p['forms']} moulds for the first order. Keep separate track, power and signalling teams. Begin series production at risk while proving the type. Allow two months of margin, then six months of integrated testing after all prerequisites. Resolve the held spans, load paths, access rights, power supply and depot connections before promising dates. Hand over complete road groups. Keep track crews off launcher feed decks until the meeting bay releases. Count existing stabling, early fencing and the separate test road. Reserve workspaces for both orders. See [crew and casting schedules](construction.csv), [track handover](../Reserves/handover.csv), [route dependencies](routes.csv) and [production](../Reserves/production.csv).

## What investors would have to subscribe

Both contracts exceed the proposed $2bn limit. These dollar amounts are **incremental**. The second column of orders buys the additional works only. [Installed items](bills.csv) give each scope in millions of 2026 US dollars. Base construction escalation is zero. The financial tests also price rising construction costs.

| Use or source | Stage 1 | Stage 2 addition |
|---|---:|---:|
{pay}

During the 35-year concession, seek [UK buyer credit](https://www.gov.uk/guidance/buyer-credit-facility) on a proposed {money(first['contract'])} eligible export contract. Identify {money(first['uk'])} UK content within it. The other 80% needs documented origins. Confirm admissibility, the borrower, security, local costs, environmental and social review, country cover and final terms. A guarantee to a bank leaves the borrower responsible for repayment.

The first buyer loan is {first['buyer']/first['installed']:.1%} of installed works. Reserve the full {money(first['deposit'])} deposit in equity. The proposed 10% bank and 5% cash split would put {money(first['ten_percent'])} and {money(first['five_percent'])} into the contract deposit and leave {money(first['works_gap_after_split'])} of works beyond that contract and the founding subscription balance. Obtain lender consent and re-run repayments before changing the equity contribution. [Facilities and timing](facilities.csv) · [Quarterly drawdowns by order](tranches.csv) · [Lender balances](lenders.csv)

## Cash calls and early fares

| Year | Works | Buyer draws | Iraqi draws | Both orders equity | Stage 1 only equity | Both orders fares |
|---|---:|---:|---:|---:|---:|---:|
{cash}

The first order uses {money(first['cash_at_close'])} at close and needs the balance of the first year's equity committed. If a bank reimburses invoices after payment, the temporary liquidity test reaches {money(stand['temporary_shortfall'])} on the first order and {money(all_stages['temporary_shortfall'])} with both. Source that facility before starting. Its cost requires separate terms.

Allow {review["assumptions"]["calendar"]["interim_demand"]:.0%} of ramped fares on each released section. Retain {money(central['early_net_m'])} from {money(central['early_gross_m'])} before the three-line opening, after operating costs and renewal provision. Keep these funds out of construction sources. Confirm that lenders allow principal to start after full completion even if some lines open earlier. [Quarterly accounts](quarterly.csv) · [Annual accounts](annual.csv) · [Lifecycle items](renewals.csv)


## Return on actual capital

Stage 1 tests {num(c['paid'])} paid journeys per day at {price(c['price'])}, including minibuses and excluding commercial receipts. Fare and operating costs each rise {raises.CPI:.0%} annually from full opening. Fixed debt can take a smaller share of rising nominal revenue. Faster cost growth, currency movements or a fare freeze could reverse that benefit.

| 35-year result | First only | With second order |
|---|---:|---:|
| Minimum annual debt service cover | {stand['coverage']:.3f}× | {all_stages['coverage']:.3f}× |
| All equity IRR | {stand['irr']:.2%} | {all_stages['irr']:.2%} |
| Founder IRR on $200m | {stand['lead_irr']:.2%} | {all_stages['lead_irr']:.2%} |
| Founder share at equal subscription prices | {stand['lead_fraction']:.2%} | {all_stages['lead_fraction']:.2%} |
| Equity NPV at {raises.HURDLE:.0%} | {money(stand['npv'])} | {money(all_stages['npv'])} |

These are nominal pre-tax tests on dated shareholder contributions and distributions. [Investor cash flows](subscriptions.csv) · [Alternative issue prices](issues.csv)

- **Shared repayment risk.** Stage 2 covers only {two['incremental_cover']:.3f}× of its own incremental debt service at the weakest year. The combined result relies on the same company applying Stage 1 cash to both orders.
- **Separate lending test.** Limit the extension's local loan to {money(split['local_m'])} and fund {money(split['equity_m'])} in equity to reach {split['incremental_cover']:.3f}× on its own added cash in the demand and solar stress. This is a test of how lenders allocate payments. The railway still shares the factory, network and concession.
- **Pressure on the first order.** With 10% fewer journeys and 25% less sun the first order reaches {joint['cover']:.3f}×. Reducing local borrowing to {money(safe['local_m'])} and committing {money(safe['equity_m'])} of equity lifts that to {safe['cover']:.3f}×.
- **Delayed production.** If jobs take {installation.TERMS["duration_stress"]-1:.0%} longer, allow {money(slow["funding_m"])} and defer receipts to quarter {slow["first_cash_quarter"]} in the full-year funding model. With the original local loan, cost inflation, lower demand, weak sunlight and proof after production, allow {money(delay['funding_m'])}. [All sensitivities](../Reserves/finance-tests.csv) · [Selected order tests](tests.csv)

## Before release

Obtain rent-free rights for the complete term, including depots, proving strips, expansion sites, distribution stations, construction yards and factory land. Survey ground, structures, utilities and station access. Resolve the thermal and emergency tests. Validate paid travel, accessibility, service recovery, crew hiring, supplier capacity and price. Both the funding ceilings and physical release remain open.

[Alignment map](network.svg) · [GIS](network.geojson) · [Order identities](revisions.csv) · [Labour in each order](labour-order.csv) · [Current equipment and wages](../Reserves/README.md)

[Engineering comparison](Reference.md) · [Earlier package estimates and measurement checks](DELIVERY.md) · [Quote comparison](Quote-check.html). These retain the earlier scope to identify missing work and compare offers. Use the current annual and quarterly accounts above to assess investment.
"""
    )


def write(folder, review):
    stage_reader(folder.parent / "Baghdad-stages", review)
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
    choice = "\n".join(
        f"| {x['configuration'].title()} | {x['fleet']} | {x['series_capacity']} | "
        f"{x['pv_mwp']:.1f} | {x['stationary_mwh']:.1f} | {money(x['installed_m'])} | "
        f"{money(x['funding_m'])} | {x['passenger_km_per_usd']:.2f} |"
        for x in review["cases"]["Order1"].values()
    )
    (folder / "README.md").write_text(
        f"""# Iraq | Build for reliability and future growth

[Illustrated review](Reserve-review.pdf) · [Investment plan](../Iraqi-Railway-Company/Investment-plan.pdf) · [Current funding and route dates](../Baghdad-stages/README.md) · [Feeder contracts](../Feeders/README.md)

The proposed Iraqi company would build a battery railway with six-car unattended trains and station charging. The figures here apply to the Iraqi concession study. The passive-wheel development reference remains a separate engineering study. Every estimate requires bids, trials and independent acceptance.

## Pay for quality and retain experienced crews

Guarantee **{q["guarantee"]:g} times the observed Baghdad daily wage** for construction and factory workers. Add {q['retention']:.0%} for staying through verified handovers. Budget an extra {q['extra_shift_premium']:.0%} for the {q['unsocial_share']:.0%} share of shifts assumed to involve unsocial hours. The shift column averages this across all days. The worker receives actual earned pay. Keep leave, breaks and safe hours separate from any premium.

| Eight-hour role | October IQD | Basic IQD | Retention | Shift average | Worker IQD | Employer and site USD |
|---|---:|---:|---:|---:|---:|---:|
{wage}

The final column adds employer and site allowances of {q['employer']:.0%} and {q['site']:.0%} on the wage. No productivity gain is credited for paying more. Verify payroll, relief, safe travel, training, mentoring, rest and cooling with local employers. Reward inspected work and continuity. Protect the right to report defects and stop unsafe work. Operating payroll and the minibus contract are separate.

The first order identifies {num(f['active_hours'])} person-hours. Guaranteed pay is {money(f['guarantee_m'])}, retention {money(f['retention_m'])} and premium shifts {money(f['extra_shifts_m'])}. After employer and site costs allow {money(f['all_in_pay_m'])}. Credit {money(f['covered_m'])} already in prices. Add **{money(f['labour_m'])}** of labour and {money(f['transport_m'])} of operated car transport. Including associated burdens adds {money(f['installed_m'])} to installed cost. The total includes the credits once.

[October 2026 Baghdad wages]({E['market']}) · [Pay by trade](daily-pay.csv) · [Crew allowances](../installation.toml) · [Support and installation basis](installation-basis.csv) · [Work by task](installation.csv) · [IRENA solar labour comparison, table 5]({q['solar_source']})

Match quotations to receiving, lifting, rigging, temporary protection, assembly, electrical work and signed tests. Price excluded items once. Get local returns for every governorate. A reported wage is a proxy for a paid shift. Productivity and retention terms need agreement. Compare the earlier [component and civil checks](../Baghdad-stages/DELIVERY.md) before replacing unit rates.


## The factory must keep feeding the railway

For {r['fleet']} trains, assemble {r['factory_cars']} cars in {w['days']} working days. The test fits {w['capacity_sets']} trains in {w['final_day']:.1f} days with a bay, an end-test lane and a set test road offline. At this build rate, the actual order finishes on day {w['order_day']:.1f}. The enlarged factory provides {w['assembly_bays']} bays and {num(z['floor_m2'])} m² under cover, with a total land request of {z['land_m2']/1e4:.1f} ha. The direct plant provision is {money(r['works_m'])}, including an increase of {money(r['factory_increment_m'])}. The expanded works for both orders cost {money(d['works_m'])} cumulatively. Do not charge the first works twice.

- Plan {z['positions_per_shift']} production and support positions per shift and {z['roster']} workers with relief. Procure {z['body_jigs']} body jigs, {z['bogie_jigs']} bogie jigs, {z['crane_cells']} crane cells, {z['carriers']} carriers and {z['pack_docks']} battery positions. Confirm supplier machining, coating and inspection slots and demonstrate rework on pilot cars.
- Store {z['storage_cars']} complete kits, {z['frame_buffer']} frames and {z['storage_sets']} complete trains clear of production and test roads. Protect floor space for {z['delayed_cars']} kits under the disruption test. Reserve a separate {industrial.T['trial_track_m']/1000:.1f} km proving strip.
- Contract {z['installed_mva']:.0f} MVA for a {z['estimated_peak_kw']/1000:.2f} MW estimated peak and {z['remaining_kw']/1000:.1f} MW with one supply block lost. Standby units cover a {z['shutdown_kw']/1000:.1f} MW shutdown. Pay for {z['production_kwh']/1e6:.1f} GWh during production independently of railway solar power.
- The proposal assumes an accelerated factory start. Challenge that sequence against [Dunnottar]({study['dunnottar']}) and [Hagerstown]({study['hagerstown']}). Their scales and timelines are comparisons. Check building rates against [Baghdad permits]({E['building_permits']}) and [completed buildings]({E['completed']}). The estimating rate allows {industrial.T["building_uplift_year"]:.0%} each year to bring the building comparisons to 2026. Verify that assumption against tenders. Confirm the foundations, slab, crane reactions, ventilation, power, fire protection and test roads with a contractor.

**Protect the first fare date.** Allocate each inspection team a separate slot on the common proving strip. Hold space for {first["max_dispatch"]} trains between factory release and acceptance. Bring protected depot storage into use by month {first["stabling_ready"]:g} for the {first["stabled_before_workshop"]} trains accepted before full workshop access. Prove the connection, isolation and temporary security first. Build the extension in parallel with the first network but start its train batch after the last Stage 1 train. The second batch needs {next_batch["max_dispatch"]} dispatch spaces.

**Track battery wear from first service.** With full duty from month {m09["first_month"]}, M09 reaches {m09["fixed_cycles"]:,.0f} cycles per train by the first funded renewal in month {m09["first_renewal_month"]} if only {m09["working"]} trains work. Rotate at least {m09["required_in_rotation"]} against the {m09["cycle_limit"]:,} cycle allowance. Sharing duty across all {m09["assigned"]} trains brings this to {m09["rotated_cycles"]:,.0f}. Log pack age, heat, commissioning and test duty. Reserve earlier replacement funds if trials, calendar ageing or restricted rotation shorten life. [See every route](rotation.csv).

[Train-by-train release dates](production.csv) · [Train works](train-works.csv) · [Workstation loading](factory-lanes.csv) · [Area allocation](plant-area.csv) · [Itemised equipment](plant-order.csv) · [Basis](../industrial.toml)

## One set of rates, different equipment quantities

| Stage 1 | Sets | Factory test | MWp | Stationary MWh | Installed | All funding | Passenger-km per dollar |
|---|---:|---:|---:|---:|---:|---:|---:|
{choice}

Use the {rs.PREFERRED} order for the investment proposal. Target {chosen["storage_hours"]} hours of storage at average load, {chosen["factory_margin"]:.0%} extra train production capacity and {chosen["critical_spares"]:.0%} critical equipment spares. Keep a {industrial.T["firm_margin"]:.0%} factory power margin after losing one feed. Starting series work in month {timing["first_proven_month"]} before type approval exposes the company to rework. The minimum still has the highest conditional passenger distance per discounted dollar. Value the avoided interruptions before authorising extra equipment. The expansion study tests more capacity. It is not an order. Price permanent structure, platform dimensions and clearances against verified future loads. Reserve space for expansion and specify replaceable equipment with standard connections.

The two opening depots need {r['workshops']} maintenance bays, {(r['depot_m2']+r['access_m2'])/10000:.2f} ha with access and paid workshop equipment. Protect {(r['reserved_depot_m2']+r['reserved_access_m2'])/10000:.2f} ha for {r['land_sets']} trains. Doubling land capacity still leaves a gap to the ultimate {r['ultimate_sets']}-set service, which needs {r['ultimate_land_m2']/10000:.2f} ha. The 20% demand test needs {r['growth_sets']} trains. Reserve space and connections, then verify the depot throat, rescue paths, stabling and platform throughput.

[All 69 comparisons](configurations.csv) · [Line checks](lines.csv) · [Standby provision](standby.csv) · [Shared engineering rules](../../../engineering/operating-reserves.toml) · [Inputs and identities](basis.json)

## A normal day and a difficult one

At {r['pv_mwp']:.1f} MWp and {r['stationary_mwh']:.1f} MWh, the array and battery meet {r['normal_share']:.1%} of modelled electricity demand, or {r['degraded_share']:.1%} with 25% less generation. Changing only those two items adds {money(solar['installed_increment_m'])} before sourcing to the earlier configuration. The full order also buys chargers, spares and production and delivery capacity.

The stress combines heat, dust, unavailable equipment, delayed trains and passenger growth. Storage starts from the simulated state of charge. Only {num(r['covered'])} of {num(r['trials'])} two-hour starts are covered. Provide alternative supplies and a tested emergency response. Keep railway protection and evacuation first. Consider electric feeders, cooling shops, workshops, public charging, water services, computing or export only after operational reserves. No electricity sales are counted.

[Hourly energy](hourly.csv) · [Generation choices](solar.csv) · [Possible secondary uses](secondary.csv) · [Charging and running times](retiming.csv)

The priced 400 kWh per car and 96 kWh emergency provision remain provisional. Check 450 and 500 kWh per car and 150 kWh emergency packs with axle loads, braking, thermal duty, charging, longer stops, service frequency and another train. The two priced 24 kW cooling units per car fail the hot-stop test. Price 45 and 50 kW alternatives after checking weight, local air paths, electrical load and performance with one unit unavailable. No redesigned unit or supporting structure is qualified.

[Train changes](mechanical.csv) · [Duty](battery-service.csv) · [Line margins](battery-lines.csv) · [Cooling tests](cooling.csv) · [Opening fares](opening-fares.csv)

## How to audit the investment

Read [route milestones](concurrent.csv), [crew assignments](crews.csv), [handover lots](handover.csv), [extra site equipment](acceleration.csv), [capital](funding.csv), [cash calls](order-calls.csv), [stage cash](stage-cash.csv), [bills](stage-bill.csv), [renewals](renewals.csv), [quarterly funding](quarterly.csv) and [financing stresses](finance-tests.csv) with the [published plan](../Baghdad-stages/plan.json). The costs of a particular order are incremental. The physical systems at the end of the second order are cumulative. Run `python3 -m cities.Iraq.publish --check` from the root.

Estimates as of 29 December 2026. No wage package, industrial quotation, land grant, engineering release, borrowing or authority to operate is established by this analysis.
"""
    )
