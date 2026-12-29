"""Cost evidence for the two Baghdad orders. Keep estimates and quotations distinct."""

from . import factory as f
from .delivery import FX, MILLION, SOURCES
from .delivery_reader import money
from .local_cost import MIX


def usd(v):
    return f"${v:,.2f}"


def total(v):
    return money(v / MILLION)


def findings(one, two):
    a, b = (p["verification"] for p in (one, two))
    beam, pier, shafts = a["beam"], a["pier"], a["shafts"]
    field, works = a["trades"], a["works"]
    eq, ac = a["equipment"], a["cooling"]
    e, site, kit, vehicle = (
        SOURCES[k] for k in ("concrete", "site", "industrial", "vehicle")
    )
    local = f.BASKET["materials"]
    room = a["sensitivity"]
    market = one["market"]
    normal, weak, poor = pier["route_trials"]
    wide, resized = pier["wider_cap"], pier["wider_footing"]
    stations = one["components_usd"]["stations_access"]
    numbers = one["components"]
    prices = one["components_usd"]["vehicles"]
    first, second = one["resources"], two["resources"]
    plant = a["yard_duty"]
    warm, hot = ac["summer"]
    changes = room["weaker_ground"]

    def quantity(label, group, key, unit=""):
        def value(x):
            v = x[group][key]
            return f"{v:,.0f}{unit}" if unit else total(v)

        return f"| {label} | {value(a)} | {value(b)} |"

    return f"""## What the cost checks found

**The bill adds up. The contractor still has to prove the price.** In the first order a single change of {usd(room['support_room_usd'])} per standard support, or {usd(room['girder_room_usd'])} per girder, uses the remaining funds. These are separate limits with the original financing and shared allowances. The contingency already sits in the funded amount.

The [unit rates](unit-rates.csv) divide eight direct packages into non-overlapping purchases. Select one order. The second shows additions only. Multiply quantity by the unit price and include the stated initial spares to reproduce each direct amount. The [quote checker](Quote-check.html) replaces those amounts. Leave the separate allowances for special spans, bridges and the M16 yard in place unless their scope changes.

### What passengers receive

| Item | First order allowance | What still needs a price or a test |
|---|---|---|
| Access | {one['stations']['accessible_lifts']} lifts for {total(eq['lifts_usd'])} and {one['stations']['staircases']} fixed stairs for {total(eq['stairs_usd'])} | **Escalators are excluded.** Obtain a separate installed price with structural openings, power, protection and upkeep. Check whether all surface sites need lifts and prove the two accessible routes. |
| Station services | {total(stations['lighting_fire'])} for lighting and fire services, {total(stations['distribution'])} for local power distribution, {total(stations['platform_doors'])} for platform doors | Site loads average {eq['station_design_load_kw']:g} kW in service in the model. Confirm emergency lighting duration, lift rescue, barrier counts and backup power at each site. |
| Network electricity | {one['pv_kw']/1000:.2f} MWp of solar for {money(one['energy_usd_m']['pv'])} and {eq['stationary_kwh']/1000:.3f} MWh of stationary batteries for {money(one['energy_usd_m']['stationary_storage'])} | Shared assets. At {f.ENERGY['solar']['area_m2_kw']:g} m²/kWp even the entire {eq['platform_m2']:,.0f} m² of platforms would cover only {eq['platform_m2']/eq['pv_area_m2']:.1%} of the {eq['pv_area_m2']:,.0f} m² area assumption. Map other land, shade, connections and maintenance access. |
| Running gear | {numbers['Removable powered bogie']:,} bogies and {numbers['Wheelset']:,} driven wheelsets. Wheels, bearings, springs, drives, protection and brakes cost {total(eq['running_equipment_usd'])} | Frame steel, fabrication, assembly and controls sit elsewhere in the same train account. Confirm dampers, stops, fittings, heat and axle loads. |
| Onboard energy | {f.BAT['per_car_kwh']} kWh per car including thermal and fire protection at {usd(eq['traction_protected_usd_car'])} per car. An independent {f.BAT['service_kwh']} kWh service battery per set costs {total(prices['emergency'])} across the order | Test heat, fire isolation, charging, failure and rescue. Chargers and line feeders are network items. |
| Powered doors | {numbers['Door opening and controller']:,} openings for {total(prices['door'])} plus {total(eq['door_controls_usd'])} of controllers | Train doors cost {usd(eq['doors_and_controls_usd_car'])} per car including control. Verify both sides against the separate platform hardware. |
| Glass, seats and interior | {usd(f.V['enclosure_interior'])} per car includes skin, glazing, insulation, floor, seating and accessible fittings. The [comparison layout](../../Baghdad/VEHICLE.md) calls for {vehicle['seats_per_car']} seats and {vehicle['wheelchairs_per_car']} wheelchair places per car | Obtain a glazing schedule, {eq['seat_target']:,} seat and {eq['wheelchair_target']:,} wheelchair-place details, masses, fixings and prices. Demonstrate the {ac['occupants']}-place train with access and egress. The [separate Airport saloon trial](../../Baghdad/engineering/simulation/vehicle-audit-guide.md) illustrates the space constraint. |
| Air conditioning, ventilation and heat | {numbers['Roof HVAC module']:,} roof units at {usd(f.V['hvac'])} each. {usd(f.V['harness_cooling_auxiliaries'])} per car also covers wiring, cooling services, fire protection, lighting and announcements | Air conditioning is part of HVAC. Agree the boundaries for ducts, filters, compressor drives, fluids and maintenance. |

### Can the priced example cool a full train?

At {warm['ambient_c']}°C the [Airport heat calculation](../../Baghdad/engineering/simulation/passenger-guide.md) gives only {warm['margin_kw']:.1f} kW thermal to spare for {ac['occupants']} people. At {hot['ambient_c']}°C and {hot['relative_humidity']:.0%} relative humidity, it calls for {hot['required_kw']:.1f} kW to hold {hot['indoor_c']:g}°C inside. Twelve nominal {vehicle['catalogue_kw_thermal']} kW units would deliver {hot['trial_kw']:.1f} kW after derating. **The example falls short by {-hot['margin_kw']:.1f} kW.** The estimated {hot['auxiliary_demand_electric_kw']:.1f} kW electrical demand for all auxiliaries is within the {ac['hot_allowance_electric_kw']} kW battery model allowance. Electrical capacity alone cannot cool the cabin.

The [Jingyi reference]({f.ENERGY['leads']['air']}) lists a non-independent bus unit. Under the same assumed derating each of twelve modules would need at least {hot['min_rated_kw_per_unit']:.1f} kW nameplate with no reserve. [TKT lists a {vehicle['electric_kw_thermal']} kW electric bus unit]({vehicle['electric_url']}). Treat that as an enquiry lead. The [NTCAC range]({kit['air']}) at {usd(kit['air_usd_set'][0])} to {usd(kit['air_usd_set'][1])} per set covers other bus duties. Neither listing establishes a matched price. Test the actual car in dust and humidity, with timed door openings and a unit out of service. Recalculate mass, clearance, electrical loads, fleet and spares after a selection.

### Concrete and prestressing

| Purchased quantity or direct amount | First order | Additions |
|---|---:|---:|
{quantity("Single-track girders including reserved stock","beam","count"," pieces")}
{quantity("Paid girder length, both tracks","beam","length_m"," m")}
{quantity("Girder concrete","beam","concrete_m3"," m³")}
{quantity("Reinforcing bars and links","beam","bar_t"," t")}
{quantity("Prestressing strand","beam","strand_t"," t")}
| Concrete ingredients | {total(beam['material_usd']['concrete'])} | {total(b['beam']['material_usd']['concrete'])} |
| Bars and links | {total(beam['material_usd']['bar'])} | {total(b['beam']['material_usd']['bar'])} |
| Strand | {total(beam['material_usd']['strand'])} | {total(b['beam']['material_usd']['strand'])} |
{quantity("Fabrication before road haul","beam","fabrication_usd")}
| Final stressing | {total(first['decks_usd']['stressed_after_landing'])} | {total(second['decks_usd']['stressed_after_landing'])} |
{quantity("**Girders including final stressing**","beam","subtotal_usd")}

- **Ingredients.** The [October 2026 Iraqi tables]({SOURCES['market'].split('#')[0]}#page=1) list resistant cement at {local['resistant_cement_iqd_t']:,} IQD/t, black sand at {local['sand_iqd_m3']:,} IQD/m³, crushed gravel at {local['crushed_gravel_iqd_m3']:,} IQD/m³ and reinforcing bar at {local['reinforcing_steel_iqd_t']:,} IQD/t. With {MIX['cement_t_per_m3']*1000:g} kg cement, {MIX['sand_m3_per_m3']:g} m³ sand and {MIX['gravel_m3_per_m3']:g} m³ gravel the model pays {sum(a['mix']['iqd_m3'].values()):,.0f} IQD or {usd(a['mix']['usd_m3'])}/m³. A [Kut prestressed slab study]({e['mix']}) used {e['kut_cement_kg_m3']} kg of ordinary cement per m³. A different shape, mix and process still need trial batches and testing before release.
- **Quantities.** Use {beam['area_m2']:.3f} m² times paid length plus {beam['thickening_m3']:.3f} m³ per piece at the ends. The average length is {beam['mean_m']:.2f} m. A 20 m envelope governs handling. Each piece carries {beam['straight']} straight strands for handling and {beam['profiled']} profiled strands for stressing after landing. [15.2 mm strand indications]({e['strand']}) of ${e['strand_fob_usd_t'][0]} to ${e['strand_fob_usd_t'][1]}/t FOB China exclude delivery and qualification. The model allows {usd(beam['strand_usd_t'])}/t.
- **Manufacture.** The {usd(beam['starting_rate_usd'])} starting rate for the earlier 10 m box excludes standard haul. The calculation gives equal weight to piece count and concrete volume relative to 13.404 m³. Final stressing includes {total(beam['fixed_post_usd'])} by piece and {total(beam['variable_post_usd'])} by strand length. Obtain a cage schedule, actual tendon profiles, tails, anchors, ducts, grout, equipment, curing, proof tests, losses and a reject allowance. Strand metres cannot establish duct metres.
- **Scope.** The subtotal equals {usd(beam['mean_usd'])} per average piece or {usd(beam['usd_m3'])} per m³ including reinforcement, fabrication and final stressing. Moulds, bearings, transport, erection and premiums for short, curved and special spans have separate lines. [Dijla lists Iraqi bridge beams]({e['beams']}) up to 25 m. Ask for a U-section trial and a volume offer.

### Foundations and pillars

| Support scope | First order | Additions |
|---|---:|---:|
{quantity("Shared route supports","pier","count"," positions")}
{quantity("Route support concrete","pier","concrete_m3"," m³")}
{quantity("Route reinforcing steel","pier","steel_t"," t")}
{quantity("Route materials inside the deck material line","pier","material_usd")}
| Route field work | {total(first['decks_usd']['supports'])} | {total(second['decks_usd']['supports'])} |
{quantity("Separate platform columns","shafts","platform_columns"," columns")}
{quantity("Platform supports before shafts","shafts","platform_shallow_usd")}
| Extra guideway / station shafts | {shafts['route_shafts']} / {shafts['platform_shafts']} | {b['shafts']['route_shafts']} / {b['shafts']['platform_shafts']} |
| Extra drilling including steel and placement | {total(shafts['route_usd']+shafts['platform_usd'])} | {total(b['shafts']['route_usd']+b['shafts']['platform_usd'])} |
{quantity("Additional water foundation allowances","shafts","water_foundation_premium_usd")}
{quantity("**Identifiable foundations and supports**","shafts","identifiable_supports_usd")}

These amounts are already in civil, station and crossing packages. The standard support includes a {normal['width_m']:.2f} m square footing {normal['depth_m']:.2f} m thick ({pier['footing_m3']:.2f} m³), a {pier['column_m']:.1f} m square pillar {pier['height_m']:g} m tall ({pier['column_m3']:.2f} m³) and a head of {pier['cap_m3']:.2f} m³. Raw concrete and {pier['steel_t']/pier['count']:.2f} t of steel cost {usd(pier['material_usd_each'])}. Field work adds {usd(pier['field_usd_each'])}. Bearings and shafts sit outside the {usd(pier['usd_each'])} total.

**What fits inside the field rate?** [Interviews on Iraqi housing work]({site['study']}) give {site['bar_iqd_t']:,} IQD/t for fixing bars and {site['form_iqd_m2']:,} IQD/m² for roof formwork. On {pier['contact_m2']:.2f} m² of exposed sides and cap underside, these two tests use {usd(field['fixing_usd'])} and {usd(field['forming_usd'])}. Allowing only the water, admixture, plant, crew and truck headings in [IBAR’s C25 illustration for Iraq]({e['batch']}) uses another {usd(field['batch_and_delivery_usd'])}. That leaves **{usd(field['remainder_each_usd'])} per support** for excavation, dewatering, disposal, blinding, placing, curing, backfill, inspection, overhead and profit. A contractor may use different methods and scope. Obtain a pilot cost. Do not add those comparisons to the inclusive rate.

At {site['bar_t_day']:g} t per day with {site['crew']} people, bar fixing alone takes {field['fixing_h']:.0f} person-hours per position against {field['listed_h']:.1f} identified paid support hours. The same manual rate would require {field['beam_fixing_h']:,.0f} hours on girder steel against {field['beam_casting_h']:,} hours recorded for all casting trades. Require a cage-line time study, plant list and crew return. Prefabrication shifts labour between site and factory.

### How much can ground conditions change the bill?

1. **Shallow footings.** The priced case reaches {normal['peak_kpa']:.1f} kPa against {normal['kpa']} kPa assumed. Repeating the same load check at {weak['kpa']} kPa throughout enlarges each footing to {weak['width_m']:g} m square and {weak['depth_m']:g} m thick. The first order would need {total(weak['material_change_usd'])} more material, or {money(changes['installed_change_m'])} with the existing project allowances. At fixed finance the total rises to {money(changes['funded_m'])}, **{money(-changes['remaining_m'])} over the limit**, before additional field costs. This tests exposure. Only investigations can say how many positions need treatment.
2. **Where to investigate.** A [2024 Baghdad mapping study]({site['ground']}) reports {min(site['central_kpa'])} to {max(site['central_kpa'])} kPa in parts of the centre. At {poor['kpa']} kPa the project's 2.5 to 25 m shallow footing search finds no solution. The map cannot establish capacity at a pier. Check actual depths, load basis, water, settlement, liquefaction and utilities. Survey short bays and adjacent foundations. Obtain baseline and targeted boreholes, tests and a priced alternative before borrowing.
3. **Stations.** At {one['geometry']['station_pitch_m']:.2f} m track centres the wider cap on the old footing gives {wide['minimum_kpa']:.1f} to {wide['peak_kpa']:.1f} kPa. Both fall outside the model limits of zero to {normal['kpa']} kPa. A {resized['width_m']:.2f} m square footing passes the pressure check alone. Materials for the cap and footing together add {total(resized['material_change_usd'])} for {resized['count']} positions. Replace the cap-only test when using this figure. At equal level and chainage the original footing already overlaps the projected platform footing by {pier['transverse_overlap_m']:.3f} m across the track. Require a combined foundation and transition drawing.
4. **Piles.** The budget adds two {shafts['length_m']} m shafts of {shafts['diameter_m']:g} m diameter at about {f.LOCAL['civil_quantities']['affected_support_share']:.0%} of route supports, rounded up over each cumulative order. Platform allowances round separately on each island. Retain the shallow allowance until pile caps are designed. The price of {usd(shafts['usd_m'])}/m uses an installation multiplier. [Fen Zemin’s large-order example]({site['piles']}) of ${site['pile_usd_m']}/m for this diameter and length outside Türkiye would add {money(room['drilling']['installed_change_m'])} with shared allowances at unchanged metres. Each further pair would cost {usd(room['per_extra_pair_usd'])} with those allowances. Check casing, paid length from working platform, tests, local taxes, caps, connections and any credits.

### Are the factories fully funded?

**Train assembly.** Each bay uses {works['assembly_allowance_m2']:,.0f} m² times {works['floor_factor']:g} for storage and circulation. First-order equipment and jigs cost {total(works['equipment_usd'])} including {total(works['qualification_usd'])} for frame setup and qualification. This covers {works['frame_purchase']['vehicle-body-bed']} body jigs, {works['frame_purchase']['vehicle-bogie-bed']} bogie jigs and {works['frame_purchase']['vehicle-arc-set']} welding and extraction sets. Machining, coating, inspections and lifting include hired services inside the train account. Running rails and fasteners are purchases. There is no allowance for opening a steel mill.

The first hall costs {total(one['components_usd']['tooling_recovery']['hall'])} at {usd(one['hall_usd_m2'])}/m². A [supplier’s steel kit example]({kit['kit']}) for a 24 m workshop with crane provision costs ${kit['kit_usd_m2'][0]} to ${kit['kit_usd_m2'][1]}/m² ex works, or {total(works['kit_usd'][0])} to {total(works['kit_usd'][1])} across this area. That covers frame, cladding and fixings. Check foundations, floor loading, erection, freight, cranes, utilities, fire protection, battery isolation, drainage and the test road. The comparison cannot price an operating factory.

The {kit['factory_count']} new factories in the reporting governorates average {works['all_reporting_iqd_m2']:,.0f} IQD/m² by area, including Baghdad. Using just the [Baghdad permit rate]({SOURCES['building_permits']}) gives {total(works['permit_hall_usd'])} for the hall, or **{total(works['permit_factory_usd'])} for train works** before rescue vehicles. The planned hall alone exceeds the area in all {SOURCES['factories']} Baghdad permits combined. Request bids for the actual building. If both factory and depot buildings follow local permits, only {money(market['remaining_room_m'])} remains. At fixed finance that would cover extra materials at {weak['kpa']} kPa on at most {room['support_count_after_buildings']:,} standard supports before other changes.

**Girder manufacture.** The civil order includes {total(works['yard_direct_usd'])} for {works['yards']} yards and {works['moulds']} moulds. The additions require {b['works']['yards']} more yards and {b['works']['moulds']} moulds. M16's separate yard already includes shared allowances. Reserve {second['casting_posts']} casting posts and {second['drivers_day']} daytime and {second['drivers_afternoon']} afternoon drivers at peak overlap. These are concurrent positions. Paid hours are based on actual bookings.

Placing the first order in {plant['shifts']:,} paid yard shifts takes {plant['mean_m3_h']:.2f} m³/h on average and {plant['peak_section_m3_h']:.2f} m³/h on the busiest section. One {SOURCES['casting']['gross_m3_h']} m³/h feed per yard from the older box study would need at least {plant['at_reference_extra_shifts']} further shifts across the sections. [IBAR lists a 60 m³/h batch plant]({e['plant']}) for {usd(e['plant_usd'])}. One per first-order yard would amount to {total(works['batch_plant_test_usd'])} before silos, shipping and fleet. Check whether fabrication already includes these services. Prove net hourly placement at the mould, handling and curing with one full production shift."""
