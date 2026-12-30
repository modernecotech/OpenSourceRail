"""Readable decision and bid guide for the same Baghdad orders as the cash book."""

from . import factory
from .delivery import FX, LAND, MANDATE, MILLION, SOURCES, TIMING, BAT


def money(v):
    return f"${v:,.2f}m"


def write(folder, book):
    from .cost_reader import findings

    a, b = book["packages"]
    estimates = book["calendars"]
    one, two = estimates["two closes"]
    quick, ring = estimates["earlier resized loans"]
    cash = book["cash"]
    base = cash["two closes"]
    early = cash["earlier resized loans"]
    original, expanded = base["orders"]
    faster, later = early["orders"]
    failed = cash["earlier fixed loans"]
    prices = a["packages"]
    totals = a["build_m"]
    market = a["market"]
    enquiry = a["enquiry"]
    fund = enquiry["financing_m"]
    m = a["manufacture"]
    q = a["quantities"]
    geometry = a["geometry"]
    r = a["resources"]
    op = r["operating"]
    deck = r["decks_usd"]
    rates = r["rates_usd_h"]
    track = r["track"]
    data = SOURCES

    def row(label, fn, suffix=""):
        return f"| {label} | {fn(a)}{suffix} | {fn(b)}{suffix} |"

    def scope(label, k):
        return row(label, lambda p: money(p["packages"][k]["direct_m"]))

    def pay(label, k):
        return row(label, lambda p: f"{p['resources']['hours'][k]:,.0f}")

    def date(item):
        stations = item["stations"]
        return (
            f"| {item['stage']} | {item['start']} | {item['critical']} by {item['deck']:.1f} | "
            f"{stations['teams']} / {stations['tables']} | {item['gangs']} | "
            f"{item['trial_start']} | {item['end']} | {item['opening_quarter']} |"
        )

    text = f"""# Baghdad | Component checks and earlier engineering comparison

**For investment use the [current programme and accounts](README.md).** The new [delivery review](PRODUCTION.md) prices concurrent sites, premium labour, field installation, reserves, factory capacity and early fares. Read [how the current budget works](../Iraqi-Railway-Company/Investor-brief.pdf#page=20).

## Earlier matched programme

The following text and bills keep the original construction sequence and measured scope for comparing prices. Their totals, dates, factory floor and pay assumptions have been superseded.

**Request two delivery bids on one bill.** A contractor can price six years for the first order and seven for the optional second, then quote the cost of saving a year on each. The second clock starts a year later. The first trains could carry passengers in year {one['year_first_fare']} on the original schedule, or year {quick['year_first_fare']} if the shorter bid holds. No site or equipment has approval to proceed.

**Use these figures only for matched quotations.** This exercise allows {money(a['installed_per_km'])}/route-km for installed works and {money(a['funded_per_km'])}/route-km through opening. The former {money(MANDATE['stage_target'])} reference falls short by {money(-a['price_room_m'])}. The investment raises the amount required for all four lines. A single extra quarter at full borrowing costs about {money(a['full_draw_quarter_m'])} in interest alone. Obtain fixed terms or agree who funds overruns before signing.

[Try a quote](Quote-check.html) · [Financing and routes](README.md) · [Unit rates](unit-rates.csv) · [Full costs](package-costs.csv) · [Work hours](labour.csv) · [Calendar](milestones.csv) · [Calculations](delivery.json)

**[Read the cost checks](#what-the-cost-checks-found).** The train factory needs a site quotation. An extra {money(a['verification']['sensitivity']['weaker_ground']['installed_change_m'])} in materials and project allowances appears in the {a['verification']['pier']['route_trials'][1]['kpa']} kPa footing test across all route supports. The platform foundations need redesign. The component schedule covers lifts and stairs, excludes escalators and leaves hot-weather cooling unresolved.

## SWOT for the first investment

| Inside the company | Outside the company |
|---|---|
| **Strengths.** Four connected lines share a factory, standard station kits and maintenance skills. Fares alone fund the operating test. | **Opportunities.** Prove the first bay and platform, then reuse tooling. Secure public land and compete for Iraqi assembly and UK supply. Trial stores, services and adverts with their own profit accounts. |
| **Weaknesses.** Both orders exceed the former reference budget. An early opening needs parallel teams and earlier equity. Neither field demand nor installed unit prices have been proved. | **Threats.** Utility conflicts, heat, transport clearances, land disputes, duties, currency conversion or a delayed credit decision can raise funding needs. Survey, obtain binding terms and retain a right to stop after the first order. |

## Why the dates differ

Month zero is the first financial close. The first two rows are the financing allowances. The next two rows test faster delivery of exactly the same assets. Each order reserves {MANDATE['trial_months']} months of integrated testing. The concession expires in year 35 in either case.

| Order | Close month | Last standard deck | Station teams / tables | Track crews | Start trials | End month | First fare quarter |
|---|---:|---|---:|---:|---:|---:|---:|
{date(one)}
{date(two)}
{date(quick)}
{date(ring)}

- **Civil works.** The [girder programme](reference/construction.csv) measures deck work from day one. Its longest sections take {one['deck']-one['site']:.1f} and {two['deck']-two['site']:.1f} months. Even without site preparation, adding trials needs {one['no_lead_lower_bound']:.1f} and {two['no_lead_lower_bound']:.1f} months. Four and five years therefore fail on those tasks alone. The seven-year allowance buys time for M16, a separate road team and the rest of the railway. It does not come from measuring a seven-year construction operation.
- **Sites and track.** Allow {TIMING['site_months']} months for rights, services and access. Hold the same crews and erection durations. Release track in {TIMING['track_lots']} assumed lots per line, the last after the final deck. Divide the length at whole-shift boundaries. Independently rounding equal lengths instead needs {one['equal_lot_shifts']:,} and {two['equal_lot_shifts']:,} shifts. A single possession after the last deck misses the faster targets by {-quick['single_possession_margin']:.1f} and {-ring['single_possession_margin']:.1f} months. At {TIMING['track_shifts_year']} shifts per team per year, price {one['shifts']:,} and {two['shifts']:,} shifts. Reserve {TIMING['tie_in_months']} month for final connections. M16 needs two track crews to bring service forward. Then track and controls have {quick['track_margin']:.2f} and {ring['track_margin']:.2f} months to spare. Prove actual possessions, ground runs, utility moves and testing with each station.
- **Stations.** Start at month {TIMING['factory_months']} of each order. Allow {TIMING['station_months']} months per platform, including the last {TIMING['station_fit_months']} months for fit-out. Order 1 needs {a['stations']['panels_before_opening_trim']:,} panels before cutting openings. A 48-hour mould cycle in place of 24 hours takes the faster order from {quick['stations']['tables']} to {quick['stations']['slower_tables']} tables. The original first order uses all available time. The faster second order misses its target by {-ring['margin']:.2f} months. Treat that earlier closing and its cash flow as a failed schedule until a contractor demonstrates recovery.
- **Train works.** Allow through month {one['hall']} for the first hall and {TIMING['ramp_months']} more for setup. Reserve {TIMING['prototype_checks_months']} months for witnessed prototype checks on the starter test road. Require prior off-site evidence and actual acceptance. Series runs including final tests occupy months {one['series_start']:.1f}–{one['series_end']:.1f} and {two['series_start']:.1f}–{two['series_end']:.1f}, with {TIMING['vehicle_proof_months']} months of vehicle proving after each batch. At {LAND['assembly_days_per_car']} productive days per car, {LAND['workdays']} days a year and {LAND['utilisation']:.0%} utilisation, {a['new_bays']} bays have {m['incremental_capacity']} whole-car slots for {a['cars']} cars. The next {b['new_bays']} bays yield {b['manufacture']['incremental_capacity']} slots for {b['cars']} cars. This reference order uses {m['booked_bays']} assembly bays against {m['needed_bays']} needed in two years. The finished sets and inspection queue take {m['extra_days']} additional workdays. The second purchase can reuse {b['manufacture']['reuse_bays']} earlier bays and their equipment after release. Prove shift rosters, stock, inspection and rework capacity on a pilot.
- **Handover.** Queue complete cars for end checks and complete formations for train tests. The last bay releases by day {m['routing']['last_bay_day']:g}, the last end check by day {m['routing']['last_end_check']:g} and train checks by day {m['routing']['last_set_day']:g}. Add {m['extra_days']} and {b['manufacture']['extra_days']} workdays respectively to the two {m['days']}-day production runs. Retaining machine settings and pooling part shifts saves {b['manufacture']['repeated_setup_h']:g} hours of setup and an estimated ${b['manufacture']['extra_hire_usd']:,.0f} of hire on the second run. Verify access to equipment during testing of the previous order. Price repeat setup, labour and any extra time if shared resources cannot be released.
- **Depots.** Get first test access by month {one['starter_depot']} and the whole depot by month {one['full_depot']}. Until then make space for {one['starter_sets']} sets at uniform output. Include a powered test road, safe storage, battery isolation, recovery and crew training. Free land still needs title, drainage, roads, services and security.

## The cash cost of opening sooner

| Conditional calculation | Original dates | One year earlier |
|---|---:|---:|
| First order through opening | {money(original['total'])} | {money(faster['total'])} |
| Second order through opening | {money(expanded['total'])} | {money(later['total'])} |
| First commercial loan | {money(original['bank'])} | {money(faster['bank'])} |
| Equity paid at formation | {money(base['annual_equity_first_m'])} | {money(early['annual_equity_first_m'])} |
| Month 12 equity across both orders | {money(base['annual_equity_second_m'])} | {money(early['annual_equity_second_m'])} |
| First investor annual pre-tax return after expansion | {base['lead_irr']:.2%} | {early['lead_irr']:.2%} |
| Final-year renewal bill | {money(base['final_renewal_m'])} | {money(early['final_renewal_m'])} |

The earlier start needs {money(early['annual_equity_first_m']-base['annual_equity_first_m'])} alongside the founder on day one. Without it the first account runs short in quarter 4. Total equity called by month 12 rises from {money(base['annual_equity_first_m']+base['annual_equity_second_m'])} to {money(early['annual_equity_first_m']+early['annual_equity_second_m'])}.

Keep the original loans and cover at 90% traffic falls to {failed['cover']:.3f}×. Resize the bank loans to restore {early['cover']:.2f}×. Rephase the same payment shares over fewer quarters, retain the deposits and start fare and running-cost indexation at first opening. The apparent savings of {money(original['total']-faster['total'])} and {money(expanded['total']-later['total'])} are before any acceleration premium. Of the first saving, {money(failed['orders'][0]['total']-faster['total'])} follows from resizing the loans. Total first-order equity falls by {money(original['equity']-faster['equity'])}. Earlier calls and an extra renewal cycle matter. At 3% annual construction escalation, even the faster orders need {money(cash['earlier escalation']['orders'][0]['total'])} and {money(cash['earlier escalation']['orders'][1]['total'])}. Read [cash by quarter](reference/quarterly.csv) and the [annual accounts](reference/annual.csv) before setting a price.
"""

    text += f"""
## What the price buys

Amounts are USD at 2026 prices. Order 2 shows only additions to Order 1, including work at {b['existing_sites']} existing stations. The four package rows include the control centre and rescue fleet once. Shared project costs follow separately.

| Bill or quantity | First order | Second order |
|---|---:|---:|
{row("New sites / line platforms",lambda p:str(p["site_count"])+" / "+str(p["stations"]["platforms"]))}
{scope("Stations and access","stations")}
{row("Six-car sets / cars",lambda p:str(p["fleet"])+" / "+str(p["cars"]))}
{scope("Trains and initial spares","trains")}
{row("Depots / maintenance bays",lambda p:str(p["depots"])+" / "+str(p["maintenance_bays"]))}
{scope("Depots and control","depots")}
{row("Hall floor / assembly bays",lambda p:format(p["hall_m2"],",")+" m² / "+str(p["new_bays"]))}
{scope("Factory, first article and rescue","factory")}
{row("Four direct packages",lambda p:money(p["direct_m"]))}
{row("All other installed costs",lambda p:money(p["installed_m"]-p["direct_m"]))}
{row("Installed works",lambda p:money(p["installed_m"]))}
{row("Financing, formation, reserves and working cash",lambda p:money(p["enquiry"]["funding_cost_m"]))}
{row("Required through opening",lambda p:money(p["financed_m"]))}

- **Stations** average {money(prices['stations']['average_usd']/MILLION)} per new first-order site. That buys {a['stations']['accessible_lifts']} lifts, {a['stations']['staircases']} stairs and {a['stations']['platform_door_openings']:,} door openings across the order as well as platforms, shelter, fire systems, access, distribution and dispatch. The main track structure sits in the civil bill.
- **Trains** average {money(prices['trains']['average_usd']/MILLION)} per set or ${a['per_car_usd']:,.0f} per car. This is the six-car, 700-place Iraqi battery design. It includes powered bogies, brakes, controls, climate equipment, doors, safety systems and {money(a['components_usd']['vehicles']['spares']/MILLION)} for spares. Obtain tested hot-weather duty, production yield, supplier warranty and a complete installed mass.
- **Depots** average {money(a['depot_m']/a['depots'])} each. Include {a['sidings_m']/1000:,.2f} km of sidings, {a['turnouts']} turnouts, {a['approaches']} approaches, {a['workshop_m2']:,.0f} m² of workshops and {money(a['components_usd']['depots_control']['workshop_kit']/MILLION)} of maintenance equipment across {a['depots']} depots. This comparison precedes the current allowance for main-line joins and crossovers. Control adds {money(a['control_m'])}.
- **The train works** cost {money(a['factory_m'])} including hall, purchased tooling and the first article. The same budget line includes a further {money(a['recovery_m'])} for {a['depots']} rescue vehicles. Beam yards and hired production machinery are charged elsewhere.

The former funding limit is below the cost of the remaining works even if train prices were set to zero. Use the pages above to challenge quantities and supplier exclusions. Recalculate the [current investment](../FUNDING.md) after a change. Negative differences in the comparison files record the gap to the former limit.

{findings(a,b)}

## Who is paid and where

| Identified person-hours | First order | Second order |
|---|---:|---:|
{pay("Casting in the fabrication rate","casting")}
{pay("Launch crews on payroll","launch")}
{pay("Operated cranes and haul","road_and_haul")}
{pay("Standard supports","support")}
{pay("Ground works and crossings","ground")}
{pay("Permanent track","permanent_track")}
{pay("Frames inside car assembly","frame")}
{pay("Remaining train assembly","finishing")}
{pay("Final train inspection","final_test")}
{row("Construction and trains covered above",lambda p:format(p["resources"]["identified_hours"],",.0f"))}
{row("Rail and fastener supply inside bought rates",lambda p:format(p["resources"]["track"]["rail_hours"]+p["resources"]["track"]["fastener_hours"],",.0f"))}

First-order labour that can be isolated in money comes to {money(r['explicit_payroll_m'])}. This covers train production and testing ({money(r['shop_pay_m'])}), launcher crews ({money(deck['launcher_payroll']/MILLION)}) and track laying ({money(track['field_wages_usd']/MILLION)}). Casting, road crews and multiple trades are inside contractor rates. **Total installed payroll remains unknown.** Each extra dollar an hour over the identified construction and train hours alone would add {money(r['one_dollar_hour_change_m'])} at unchanged productivity.

Using the project exchange rate of {FX:,} IQD per dollar, an eight-hour conversion of the [October Baghdad wages]({data['market']}) gives ${rates['unskilled']:.2f}/h for helpers, ${rates['semi_skilled']:.2f} semi-skilled, ${rates['skilled']:.2f} skilled and ${rates['engineer']:.2f} for engineers. Compare the model's ${rates['frame']:.2f} for frame work, ${rates['finishing']:.2f} for finishing and ${rates['launcher_base']:.2f} before shift premiums for launching. Ask for leave, insurance, welfare, training, transport, overtime, supervision and employer contributions. Day pay is only one part of a contractor rate.

**Test a station crew.** One engineer, three skilled workers, two semi-skilled workers and four helpers cost {enquiry['day_iqd']:,.0f} IQD/day on that comparison. One team per platform for {enquiry['days_per_front']} paid days would put {money(enquiry['stations_m'])} of raw wages inside the first order. This illustrative crew excludes specialist lifts, electrical, fire and commissioning teams. Obtain their rosters and check the installed rates before adding anything.

## Machinery, construction traffic and service vehicles

| First-order resource | Where to find it | Included |
|---|---|---:|
| {q['loaded_beam_trips']:,} loaded trips, up to {r['haul_units']} low-loaders | Operated haul and return, including late shifts | {money(deck['haul']/MILLION)} |
| {q['road_shift_bookings']:,} road bookings | Crane erection per girder, including late shifts | {money(deck['erection']/MILLION)} |
| Two launchers and two flatbeds, {r['launcher_machine_days']:,.0f} paired front-days | Mobilisation and dry hire | {money(r['launcher_and_flatbed_m'])} |
| Four beam yards, {r['moulds_in_use']} moulds | Forms and prepared ground | {money(sum(deck[k] for k in ('two_yard_forms','terminal_yard_temporary_hardstand','shared_yard_forms','shared_yard_hardstand'))/MILLION)} |
| Panel casting and lifting | Inside elevated station structure | {money(one['stations']['included_panel_handling_m'])} |
| Track machines and geometry checks | Within installation per track metre | {money((track['field_machine_usd']+track['field_geometry_usd'])/MILLION)} |
| Vehicle jigs and purchased tools | Train works | {money(r['machinery_and_jigs_m'])} |
| Frame and fit-out hire | Manufacturing within the train price | {money(r['machine_hire_m'])} |

**Check the rate behind the total.** There are {q['loaded_beam_trips']:,} road placements, several in a single booking. The averages are ${deck['erection']/q['loaded_beam_trips']:,.2f} per girder placed and ${deck['haul']/q['loaded_beam_trips']:,.2f} per loaded trip with return. One launcher with one flatbed costs ${(deck['launcher_dry_use']+deck['flatbed_dry_use'])/r['paired_front_days']:,.0f} per day before mobilisation and payroll. In the [quote check](Quote-check.html), select unit rates to test these amounts, track installation per metre, hourly pay and the cost of each rescue vehicle. Keep the same crew, load and duty when comparing rates. Save one CSV comparison per offer. Its direct and extra rows show how the quote changes cash needed at opening.

These are **parts of the bill**. Do not add them again. The panel tables and yard crane alone would use {money(one['stations']['table_and_yard_hook_m'])} of the panel handling allowance. Price trucking and installation separately within that allowance. Measure the four-hour beam round trip, test rigging and crane charts on the actual site, and quote escorts, street closures, relocation, standby, fuel, lifting platforms, repairs and insurance. The price per girder does not rise automatically when a site takes longer.

For a fleet check, try one pickup per concurrent station team, track crew, yard, depot and assembly campus. That gives {one['site_pickups']} for Order 1, or {quick['site_pickups']} on the faster programme. At one [Baghdad advertised price]({data['pickup']}) of {data['pickup_iqd']:,} IQD each that is {money(one['field_vehicle_test_m'])} or {money(quick['field_vehicle_test_m'])} before fitting out, driving and maintenance. This is an example of a missing quotation. First establish which contractors supply their own. Also price minibuses, mobile workshops, inspection and battery-response vehicles.

## What else the company must cover

The installed figure includes {money(totals['design'])} for design, {money(totals['testing'])} for testing, {money(a['freight_and_duty_allowance_m'])} for equipment freight and duties, and {money(a['contingency_m'])} for risk. Get a customs classification, construction insurance, safety case, owner's staff budget and a bill for utility relocation. The land assumption covers free rights for 35 years. It does not settle existing claims or pay to make sites usable.

Funding through first service adds {money(fund['interest'])} interest, {money(fund['fee']+fund['premium']+fund['undrawn_fee'])} fees and premium, {money(fund['debt_reserve'])} debt reserve, {money(fund['working'])} working cash and {money(fund['seed'])} formation costs. Reserves remain committed cash. Loan proceeds are funding sources. Check reimbursement timing and the temporary cash bridge separately.

First-year operation costs {money(op['annual_m'])} before renewals. Driverless service still needs {op['security_fte']} security, {op['controller_fte']} control, {op['response_fte']} response and {op['admin_fte']} administration full-time equivalents. Their pay is {money(op['staff_pay_m'])}. Vehicle and station support include {op['car_hours']+op['station_hours']:,.0f} additional hours. Identifiable annual pay totals {money(op['identifiable_pay_m'])}. Test night cover and accessible assistance. Hiring the roster six months early would require {money(enquiry['trial_pay_m'])} before service. Check this against testing before increasing the bill. Retail expenses and receipts stay together outside the fare-only case.
"""

    text += f"""
## Before accepting a price

| Ask | Evidence that changes the decision |
|---|---|
| Civil engineer and Iraqi authorities | Survey {q['held_m']/1000:.2f} km of held bays in Order 1 and {b['quantities']['held_m']/1000:.2f} km more. Price piles from boreholes. First-order allowances include {q['bored_m']:,} m of extra drilling and {q['ground_earth_m3']:,.0f} m³ of earthwork. Obtain rig, excavator, truck, spoil, pump and batching cycles. |
| Station designer | Reconcile the {geometry['template_m']:g} m platform with the {geometry['reservation_m']:g} m reservation and {geometry['station_pitch_m']:.2f} m station centres with the {geometry['pitch_m']:.1f} m route spacing. Widening {geometry['interior_positions']} shared caps alone could add {geometry['extra_concrete_m3']:,.0f} m³ of concrete and {geometry['extra_steel_t']:,.0f} t of steel worth {money(geometry['extra_materials_m'])}. Foundations, transitions and erection are unresolved. |
| Transport supplier | The T03 load is wider than the clear channel and its mean axle load exceeds the operating reference. Price a raised cradle, a suitable transporter or road delivery. Require an engineered handling method, axle distribution, route permits, ground capacity and lift chart. |
| Vehicle and power suppliers | Check protection, charging time, connectors, heat, cooling, fire isolation and degradation together. The model allows ${BAT['pack_per_kwh']:,.0f}/kWh for packs and ${a['pack_usd_kwh']:.0f} with thermal and fire protection. [Surveyed LFP packs]({data['packs']}) averaged ${data['lfp_pack_usd_kwh']}/kWh across applications. Solar allows ${market['pv_allowance_usd_kw']:.0f}/kW direct or ${market['pv_with_shared_allowances_usd_kw']:.0f} with shared allowances, near [China's ${data['pv_installed_usd_kw']}/kW utility average]({data['pv']}). Neither comparison prices a Baghdad installation. |
| Industrial partner | Price the assembly hall and workshops from drawings, utilities, floor loads, cranes and hardstanding. [2025 Baghdad permits]({data['building_permits']}) imply {market['factory_permit_iqd_m2']:,.0f} IQD/m² across {data['factories']} factories versus {market['local_hall_iqd_m2']:,.0f} here, and {market['workshop_permit_iqd_m2']:,.0f} for one small workshop versus {market['local_workshop_iqd_m2']:,.0f}. [2024 completed-building estimates]({data['completed']}) give {market['completed_iqd_m2']:,.0f} for {data['completed_count']} factories. These records describe mixed buildings and estimates. Only drawings and matching bids can establish the railway price. |
| Investment committee | Applying the two permit rates only to floor area, with project allowances and unchanged finance, adds {money(market['building_allowance_change_m'])} to the comparison estimate. Ask for origin, price date, taxes, logistics, labour, insurance, warranty, life and exclusions on every bid. Replace the matching amount once, then rerun borrowing, timing, renewals and shareholder returns. |

Exchange convention from the [Central Bank of Iraq]({factory.iraq_power.read_toml('iraq-market.toml')['currency']['source']}). Market comparisons checked {data['checked']}. See [assumptions and source tables](../delivery.toml) for units, samples and the [one cost basis](../COSTS.md). The comparisons do not alter the funded order.

**Audit trail.** Sum depth 0 of [the bill](package-costs.csv) for each order. Depth 1 breaks down selected lines and depth 2 separates factory hire from materials and wages. Hour figures cover the recorded tasks only. Reproduce the review with `python3 -m cities.Iraq.publish --check`. The [machine-readable file](delivery.json) includes both assembly identities, crews, batches, equipment loads, quarter references and the review identifier `{book["review_id"]}`.
"""
    (folder / "DELIVERY.md").write_text(text)
