"""Iraq production and infrastructure costs for the mapped concession designs."""

import json
from math import ceil, pi, isclose
import tomllib
from cities.Baghdad import iraq_power
from cities.Baghdad.engineering.mechanical.civil import family_comparison as family

from .factory import (
    BASKET,
    BENCH,
    CAP,
    CAR,
    CASES,
    SHARED_RATE,
    CIVIL,
    ELECTRONICS,
    FX,
    LOCAL,
    POLICY,
    SYSTEM,
    order,
    rail_rates,
)

CONCEPT = tomllib.loads((CIVIL / "concept.toml").read_text())
PLATFORM = json.loads((CIVIL / "section-results.json").read_bytes())["platform"]
GRID = iraq_power.site_estimates(
    iraq_power.read_toml("iraq-power.toml")["equipment"], FX
)
TARIFF = iraq_power.rates()
# Only support and mix inputs from the high-load girder study. No metro price
# for a complete vehicle, station, yard or workshop enters the account.
MIX = iraq_power.read_toml("iraq-capital.toml")["civil"]
SITE = LOCAL["civil_quantities"]
ROUTE = LOCAL["route"]
STATION = LOCAL["station"]
O = LOCAL["operation"]
K = LOCAL["capital"]
SECTION = SYSTEM["power_price_allowances_usd_m"]
STEEL = BASKET["materials"]["reinforcing_steel_iqd_t"] / FX
POWER = SYSTEM["power_assumptions"]


def concrete(mix):
    basket = BASKET["materials"]
    return (
        mix["cement_t_per_m3"] * basket["resistant_cement_iqd_t"]
        + mix["sand_m3_per_m3"] * basket["sand_iqd_m3"]
        + mix["gravel_m3_per_m3"] * basket["crushed_gravel_iqd_m3"]
    ) / FX


def pile_count(n):
    """Extra shafts, rounded separately for the guideway and each station."""
    if (
        n < 0
        or not 0 <= SITE["affected_support_share"] <= 1
        or SITE["bored_length_m"] <= 0
    ):
        raise ValueError("Invalid preliminary foundation quantities")
    return (
        ceil(n * SITE["affected_support_share"])
        * BASKET["ground"]["piles_per_affected_support"]
    )


def station_piers():
    panels, remainder = divmod(
        PLATFORM["panel_count_template"], CONCEPT["platform"]["panels_across"]
    )
    if remainder:
        raise ValueError("Check the station panel count")
    return (panels + 1) * STATION["column_lines"]


def foundation_schedule(q):
    route = q["support_positions"]
    islands = q["station_line_platform_packages"] - q["ground_sites"]
    guideway = pile_count(route)
    platforms = pile_count(station_piers()) * islands
    return dict(
        route_supports=route,
        elevated_platforms=islands,
        extra_guideway_shafts=guideway,
        extra_station_shafts=platforms,
        bored_m=(guideway + platforms) * SITE["bored_length_m"],
        diameter_m=BASKET["ground"]["diameter_m"],
        **SITE,
    )


def foundations(n, i):
    g = BASKET["ground"]
    volume = pile_count(n) * pi * (g["diameter_m"] / 2) ** 2 * SITE["bored_length_m"]
    return (
        volume
        * (concrete(g) + STEEL * g["rebar_t_per_m3"])
        * g["installed_to_material_factor"][i]
    )


def station_cost(q, i):
    # Separate line platforms from street access. A transfer has two or more
    # platforms, one site and a linking circulation allowance.
    p = STATION
    g = SYSTEM["station_geometry"]
    template = PLATFORM["panel_count_template"]
    rows = template // CONCEPT["platform"]["panels_across"]
    length = g["platform_clear_length_m"]
    if (
        not isclose(rows * p["panel_pitch_m"], length)
        or length < SYSTEM["vehicle_geometry"]["train_length_m"]
    ):
        raise ValueError("Platform and train mismatch")
    area = length * g["island_width_m"]
    piers = station_piers()
    b = CONCEPT["pier"]
    support = piers * (
        b["column_width_m"] ** 2 * b["column_height_m"]
        + b["footing_width_m"] ** 2 * b["footing_depth_m"]
    )
    support += (rows + 1) * PLATFORM["head_volume_m3"]
    rate = (
        STEEL * SITE["station_rebar_t_per_m3"]
        + concrete(MIX) * family.TRIALS["material_delivery_multiplier"][i]
    )
    elevated = (
        template
        * (
            PLATFORM["panel_volume_m3"]
            * concrete(MIX)
            * family.TRIALS["material_delivery_multiplier"][i]
            + PLATFORM["counted_straight_stock_kg"]
            * p["steel_detail_factor"]
            * STEEL
            / 1000
            + p["panel_cast_lift"]
        )
        + support * rate
        + piers * p["column_field"]
        + (rows + 1) * p["head_form_work"]
        + foundations(piers, i)
    )
    grade = area * p["slab_depth_m"] * rate * p["slab_install_factor"]
    calls = q["station_line_platform_packages"]
    n = q["station_sites"]
    low = q["ground_sites"]
    doors = CAR["cars_per_train"] * CAR["door_openings_per_car_each_side"] * 2
    if not 0 <= low <= n <= calls or elevated <= grade:
        raise ValueError("Check platform division or cost")
    charges = dict(
        island_and_supports=(calls - low) * elevated,
        ground_structure=low * grade,
        roof_finishes=calls * area * p["shelter"],
        lighting_fire=calls * area * p["lighting_fire_services"],
        access=n * (2 * (p["lift"] + p["stairs"]) + p["covered_approach"]),
        circulation=(calls - n) * p["interchange_link"],
        platform_doors=calls * doors * p["edge_door"],
        distribution=n * p["station_local_distribution"],
        dispatch=calls * ELECTRONICS["station_dispatch_controller"],
    )
    return charges, low * (elevated - grade) / 1e6


def station_quantities(q):
    sites = q["station_sites"]
    upper = q["station_line_platform_packages"] - q["ground_sites"]
    return dict(
        platforms=q["station_line_platform_packages"],
        elevated=upper,
        panels_before_opening_trim=upper * PLATFORM["panel_count_template"],
        accessible_lifts=2 * sites,
        staircases=2 * sites,
        platform_door_openings=q["station_line_platform_packages"]
        * CAR["cars_per_train"]
        * CAR["door_openings_per_car_each_side"]
        * 2,
    )


def civil_cost(q, stock, programme, erection, yard):
    """Use girder materials, moulds, crews and erection bookings once per order.

    Replace the unallocated civil kilometres in the span evaluator with local
    quantities. The shop already includes the casting payroll. Reuse off-site
    moulds and hardstand on subsequent orders.
    """
    out = {}
    d = erection["delivery"]
    prices = erection["prices"]
    shared = programme["shared_offsite_yards"]
    for i, level in enumerate(CASES):
        rates = rail_rates(i)
        girder = sum(r["civil_scope_usd"][level] for r in stock)
        if girder < 0:
            raise ValueError("Deck scope")
        forms = (
            shared
            * d["moulds_per_yard"]
            * family.TRIALS["bed_and_form_usd"][i]
            * 2**0.8
        )
        hardstand = (
            shared * yard["area_m2"] * prices["yard_temporary_hardstand_usd_m2"][i]
        )
        lease = (
            sum(x["calendar_days"] * x["dedicated_yards"] for x in stock)
            * yard["area_m2"]
            * prices["yard_temporary_land_lease_usd_m2_day"][i]
        )
        offsite = (
            programme["shared_offsite_yard_lease_days"]
            * yard["area_m2"]
            * prices["yard_temporary_land_lease_usd_m2_day"][i]
        )
        detail = (q["elevated_m"] + q["ramp_m"]) * ROUTE["evacuation_drainage_m"]
        detailing = (
            q["budget_girders"]
            * BENCH["process_assumptions"][
                "end_joint_drains_lifting_hardware_iqd_per_span"
            ][i]
            / FX
        )
        pile = foundations(q["support_positions"], i)
        run_m = q["service_route_km"] * 1000
        track = 2 * run_m
        welds = sum(
            4
            * (
                ceil(r["route_km"] * 1000 / BENCH["beam"]["span_m"])
                - int(not r.get("loop", False))
            )
            for r in q["route_register"]
        )
        steel = track * rates["rail_kg_m"] * rates["rail"]
        track_cost = (
            steel
            + ceil(track * rates["fasteners_m"]) * rates["fastening"]
            + track * (rates["installation"] + rates["access"])
            + welds * rates["weld"]
        )
        stations, credit = station_cost(q, i)
        scope = dict(
            elevated_civil=(
                girder - lease + forms + hardstand + detail + detailing + pile
            )
            / 1e6,
            stations_access=sum(stations.values()) / 1e6,
            track_walkways=track_cost / 1e6,
            land_utilities_disruption=(
                run_m * ROUTE["access_management_m"]
                + q["service_route_km"] * CAP["utilities_iqd_per_route_km"][i] / FX
            )
            / 1e6,
        )
        bearings = q["bearings"]
        out[level] = dict(
            scope_usd_m=scope,
            station_items_usd=stations,
            ground_station_credit=credit,
            lease_credit_usd_m=dict(terminal=lease / 1e6, offsite=offsite / 1e6),
            annual_civil_inspection_usd_m=(
                bearings * family.TRIALS["annual_inspection_usd_bearing"][i]
                + q["budget_girders"] * family.TRIALS["inspection_usd_span_year"][i]
            )
            / 1e6,
            year20_bearing_renewal_usd_m=bearings
            * (
                family.TRIALS["bearing_purchase_usd_each"][i]
                + family.TRIALS["bearing_renewal_labour_usd"][i]
            )
            / 1e6,
        )
    return out


def upfront(direct, i):
    value = sum(direct.values())
    equipment = sum(
        direct[a]
        for a in (
            "signalling_comms",
            "vehicles",
            "line_traction_supply",
            "grid_charging_buffers",
            "brake_protection_recovery",
            "tooling_recovery",
        )
    )
    design = value * K["design"]
    tests = value * K["test"]
    duties = equipment * K["logistics_and_duty_on_equipment"]
    provision = (value + design + tests + duties) * K["contingency"] + duties
    return dict(
        direct_scope_usd_m=direct,
        direct_total_usd_m=value,
        design_usd_m=design,
        testing_usd_m=tests,
        allowance_usd_m=provision,
        included_logistics_tax_usd_m=duties,
        installed_planning_usd_m=value + design + tests + provision,
    )


def increased_service(direct, ratio, i):
    """Price extra circulation and signalling. Chargers and depot are sized separately."""
    if ratio < 0:
        raise ValueError("Use the service floor for this comparison")
    return ratio * (
        K["station_increment"] * direct["stations_access"]
        + K["systems_increment"]
        * (direct["signalling_comms"] + direct["brake_protection_recovery"])
    )


def operations(i, power, fleet, km, sites, service_km):
    from .energy import charger, plant, SUN, BAT

    case = CASES[i]
    f = fleet["prices"][case]
    quantities = f["direct_usd_m"]
    equip = f["parts_usd"]["vehicles"]
    pv, storage = plant(power, i)
    feed, charging = charger(power, fleet["maintenance_bays"], km, i)
    variable = dict(
        **quantities,
        line_traction_supply=feed + charging,
        grid_charging_buffers=pv + storage,
    )
    service = SYSTEM["operation_rates"]
    life = SYSTEM["comparison_years"]
    labour = O["technician_usd_h"]
    annual = dict(
        vehicles_and_operations=service_km
        * CAR["cars_per_train"]
        * (
            O["vehicle_parts_per_car_km"]
            + labour * O["vehicle_hours_per_1000_car_km"] / 1000
        )
        / 1e6,
        electricity=power["annual_grid_gwh"]
        * TARIFF[SHARED_RATE]["delivered_usd_per_kwh"],
        line_power_maintenance=(pv + storage) * SUN["solar_upkeep"]
        + (feed + charging) * BAT["test_maintenance"],
        works_and_control=(
            quantities["tooling_recovery"] + quantities["depots_control"]
        )
        * O["fixed_upkeep"],
    )
    events = []

    def replace(scope, age, cost):
        if age < 1 or cost <= 0:
            raise ValueError(scope)
        for t in range(age, life, age):
            events.append(dict(year=t, scope=scope, usd_m=cost))

    replace(
        "traction storage and thermal protection",
        power["traction_years"],
        (equip["traction_pack"] + equip["thermal_and_fire"]) / 1e6,
    )
    replace("emergency supply", BAT["emergency_years"], equip["emergency"] / 1e6)
    replace("solar buffer", power["stationary_years"], storage)
    replace("inverters", SUN["inverter_years"], pv * SUN["inverter_share"])
    replace(
        "charger electronics", BAT["electronics_years"], charging * DRIVE_ELECTRONICS
    )
    replace(
        "local distribution",
        25,
        feed * POWER["line_equipment_renewal_fraction_year_25"],
    )
    # Avoid simultaneous replacement of battery items already renewed by age.
    other = sum(
        v
        for k, v in equip.items()
        if k not in ("traction_pack", "thermal_and_fire", "emergency", "spares")
    )
    replace(
        "major fleet renewal",
        25,
        other / 1e6 * service["year_25_fleet_replacement_fraction"],
    )
    return dict(
        scope=variable,
        annual=annual,
        events=events,
        plant_usd_m=dict(
            pv=pv, stationary_storage=storage, feeders=feed, chargers=charging
        ),
    )


DRIVE_ELECTRONICS = POWER["power_electronics_renewal_fraction_year_15"]


def estimate(net, civil, service, power):
    q = civil["quantities"]
    if civil["candidate_id"] != net["candidate_id"] or set(
        service["rolling_stock_lines"]
    ) != set(net["lines"]):
        raise ValueError("Wrong civil or rolling stock order")
    km = q["service_route_km"]
    sites = q["station_sites"]
    ends = sum(1 if x["loop"] else 2 for x in net["lines"].values())
    fleet = order(service["fleet_trainsets"], len(net["lines"]))
    if (
        service["cars"] != fleet["cars"]
        or service["depot_allowances"] != fleet["depots"]
    ):
        raise ValueError("Wrong series order")
    rows = {}
    for i, case in enumerate(CASES):
        c = civil["cost_cases"][case]
        priced = operations(
            i, power, fleet, km, sites, service["running_train_km_year"]
        )
        direct = dict(
            **c["scope_usd_m"],
            **priced["scope"],
            signalling_comms=(
                km
                * (
                    1000 * ROUTE["comms_route_m"]
                    + ELECTRONICS["train_detection_per_route_km"]
                )
                + ends
                * (
                    ROUTE["interlocking_per_end"]
                    + CAP["terminal_layout_iqd_per_end"][i] / FX
                )
            )
            / 1e6,
            brake_protection_recovery=sites * ROUTE["recovery_point"] / 1e6,
        )
        annual = dict(
            **priced["annual"],
            stations=sites * O["station_hours_day"] * 365 * O["technician_usd_h"] / 1e6
            + direct["stations_access"] * O["station_upkeep"],
            civil_inspection=c["annual_civil_inspection_usd_m"],
            track_and_signals=(
                direct["track_walkways"]
                + direct["signalling_comms"]
                + direct["brake_protection_recovery"]
            )
            * O["route_upkeep"],
        )
        renewal = SYSTEM["operation_rates"][
            "year_15_common_systems_replacement_fraction"
        ]
        events = priced["events"] + [
            dict(
                year=15,
                scope="signalling and wayside recovery",
                usd_m=(direct["signalling_comms"] + direct["brake_protection_recovery"])
                * renewal,
            ),
            dict(
                year=20,
                scope="standard bearings",
                usd_m=c["year20_bearing_renewal_usd_m"],
            ),
            dict(
                year=15,
                scope="platform protection and access equipment",
                usd_m=sum(
                    c["station_items_usd"][k]
                    for k in ("platform_doors", "distribution", "dispatch", "access")
                )
                / 1e6
                * renewal,
            ),
        ]
        rows[case] = dict(
            **upfront(direct, i),
            station_items_usd=c["station_items_usd"],
            plant_usd_m=priced["plant_usd_m"],
            annual_operations_usd_m=annual,
            renewal_series=priced["events"],
            renewals=events,
        )
    return dict(
        candidate_id=net["candidate_id"],
        power=power,
        service=service,
        factory=fleet,
        station_templates=station_quantities(q),
        discount_rate=SYSTEM["discount_rate_real"],
        years=SYSTEM["comparison_years"],
        cost_cases=rows,
        basis="Iraq series production, battery traction and hourly solar supply in 2026 USD. Verify duty, cycle life, sites and prices.",
    )
