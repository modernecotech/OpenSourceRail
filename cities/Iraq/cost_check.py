"""Independent quantity, rate and inclusion tests for the Baghdad bid.

Read the funded lots without changing them. Money is direct 2026 USD except
where named _m (millions of USD). The comparisons are not supplier offers.
"""

import csv
from math import ceil, floor, fsum, isclose, pi, sqrt
import tomllib

from cities.Baghdad.engineering.simulation import passengers

from . import factory as f, girder_delivery as gd, local_cost as lc
from .stage_resources import check

M = 1_000_000
RIG = f.CIVIL.parent / "quotation.toml"
FITOUT = f.SHOP / "vehicle-factory/installed-fitout-bom.csv"
TRIAL = gd.family.TRIALS
INDEX = gd.INDEX


def mix_cost(mix):
    """Rebuild from IQD inputs, keeping supply and installation apart."""
    m = f.BASKET["materials"]
    ingredients = dict(
        cement=mix["cement_t_per_m3"] * m["resistant_cement_iqd_t"],
        sand=mix["sand_m3_per_m3"] * m["sand_iqd_m3"],
        crushed_gravel=mix["gravel_m3_per_m3"] * m["crushed_gravel_iqd_m3"],
    )
    if min(ingredients.values()) <= 0 or f.FX <= 0:
        raise ValueError("Missing price or mix quantity")
    usd = fsum(ingredients.values()) / f.FX
    check(usd, lc.concrete(mix), "concrete basket")
    return dict(iqd_m3=ingredients, usd_m3=usd, delivered_rate=None)


def beams(p, jobs, stock, concrete):
    """The 20 m section governs handling. Buy actual lengths plus hold stock."""
    deck = p["resources"]["decks_usd"]
    sec, a = stock["section"], stock["actions"]
    if not (
        all(j["civil_physical_id"] == stock["physical_id"] for j in jobs)
        and sec["shape"] == "U"
        and a["profiled_second_stage"]
        and a["segments"] == 1
        and stock["shared_pier"]
        and stock["load_case_train_kg"]["high"] == f.BAT["high_kg"]
    ):
        raise ValueError("Recheck section, loading and stressing sequence")
    n = sum(j["budget_girders"] for j in jobs)
    length = fsum(j["budget_girder_m"] for j in jobs)
    if (
        n != p["quantities"]["budget_girders"]
        or not 0 < length <= n * stock["span_m"] + 1e-6
    ):
        raise ValueError("Check girder purchase lengths")
    area = sec["width_m"] * sec["floor_m"] + 2 * sec["web_m"] * (
        sec["depth_m"] - sec["floor_m"]
    )
    if not isclose(area, sec["area_m2"]):
        raise ValueError("Check U-section area")
    volume = area * length + n * sec["local_thickening_m3"]
    main = volume * TRIAL["rebar_kg_per_m3"] / 1000
    links = (
        a["shear_links_demand_mm2_per_m"]
        * 1e-6
        * length
        * sec["depth_m"]
        * lc.CONCEPT["materials"]["steel_mass_kg_m3"]
        / 1000
    )
    initial = a["straight_handling_strands"]
    post = a["strand_count"] - initial
    steel = length * (initial + post) * stock["strand_kg_m"] / 1000
    material = dict(
        concrete=volume * concrete,
        bar=(main + links) * lc.STEEL,
        strand=steel * TRIAL["strand_usd_kg"][INDEX] * 1000,
    )
    # Recover the inherited 10 m starting rate and its volume scaling. This
    # verifies the transfer, not a measured cycle time for the new section.
    starting_rate = (
        lc.MIX["beam_fabrication_and_delivery_usd_each"][INDEX]
        - gd.SHOP["civil-haul"]["usd"][INDEX]
    )
    fabrication = starting_rate * (n + volume / 13.404) / 2
    fixed = n * TRIAL["staged_pt_per_girder_usd"][INDEX]
    length_cost = post * length * TRIAL["duct_grout_stressing_usd_per_strand_m"][INDEX]
    check(fabrication, deck["fabrication"], "fabrication excluding haul")
    check(fixed + length_cost, deck["stressed_after_landing"], "second stressing")
    total = fsum(material.values()) + fabrication + fixed + length_cost
    return dict(
        physical_id=stock["physical_id"],
        count=n,
        length_m=length,
        mean_m=length / n,
        area_m2=area,
        thickening_m3=sec["local_thickening_m3"],
        concrete_m3=volume,
        main_t=main,
        links_t=links,
        bar_t=main + links,
        straight=initial,
        profiled=post,
        profiled_strand_m=post * length,
        strand_t=steel,
        strand_usd_t=material["strand"] / steel,
        material_usd=material,
        fabrication_usd=fabrication,
        starting_rate_usd=starting_rate,
        fixed_post_usd=fixed,
        variable_post_usd=length_cost,
        subtotal_usd=total,
        mean_usd=total / n,
        usd_m3=total / volume,
        qualified_mix=None,
        installed_anchor_count=None,
        duct_m=None,
    )


def pressure(stock, pitch, side, depth, column_m):
    """Recheck the two independent end-reaction bounds on a common footing.

    Price no changes to the column, bearing group or reinforcement intensity.
    The widened-cap test only varies track pitch, cap length and footing size.
    """
    cap = stock["support"]
    height = lc.CONCEPT["pier"]["column_height_m"]
    mat = lc.CONCEPT["materials"]
    factor = TRIAL["braking_m_s2"] / mat["gravity_m_s2"] + TRIAL["grade_fraction"]
    cap_m = cap["cap_cross_track_m"] + pitch - TRIAL["track_pitch_m"]
    volume = (
        side**2 * depth
        + column_m**2 * height
        + cap_m * cap["cap_along_track_m"] * cap["cap_depth_m"]
    )
    weight = volume * mat["rc_unit_weight_kn_m3"]
    pressures = []
    for a in stock["load_case_actions"].values():
        for active in (1, 2):
            live = 2 * active * a["dynamic_live_reaction_kn"]
            normal = weight + 4 * a["dead_track_reaction_kn"] + live
            moments = (
                live * factor * (height + cap["cap_depth_m"] + depth)
                + (live * pitch / 2 if active == 1 else 0)
                + 2 * active * abs(a["end_torque_knm"])
            )
            pressures.extend(
                (normal + sign * 6 * moments / side) / side**2 for sign in (-1, 1)
            )
    return dict(
        width_m=side,
        depth_m=depth,
        concrete_m3=volume,
        peak_kpa=max(pressures),
        minimum_kpa=min(pressures),
    )


def foundation_trial(stock, pitch, kpa, column_m, count, rate):
    """Same width and thickness grid as family_comparison.support."""
    if count <= 0 or kpa <= 0 or rate <= 0:
        raise ValueError("Check footing test")
    for step in range(10, 101):
        side = step / 4
        trial = pressure(stock, pitch, side, max(1.0, ceil(side) / 4), column_m)
        if trial["minimum_kpa"] >= 0 and trial["peak_kpa"] <= kpa:
            extra = trial["concrete_m3"] - stock["support"]["concrete_m3"]
            return dict(
                trial,
                kpa=kpa,
                count=count,
                material_change_usd=extra * count * rate,
                passes_pressure_only=True,
                installed_change_usd=None,
            )
    return dict(
        kpa=kpa,
        count=count,
        width_m=None,
        depth_m=None,
        concrete_m3=None,
        passes_pressure_only=False,
        material_change_usd=None,
        installed_change_usd=None,
    )


def supports(p, stock, concrete, ev):
    b = stock["support"]
    n = p["quantities"]["support_positions"]
    height = lc.CONCEPT["pier"]["column_height_m"]
    side, depth = b["footing_width_m"], b["footing_depth_m"]
    w, d, h = (b[k] for k in ("cap_cross_track_m", "cap_along_track_m", "cap_depth_m"))
    footing, head = side**2 * depth, w * d * h
    stem = b["concrete_m3"] - footing - head
    column = sqrt(stem / height)
    trial = p["geometry"]
    pitch = trial["pitch_m"]
    weak, soil, _ = lc.CONCEPT["pier"]["soil_pressures_kpa"]
    base = pressure(stock, pitch, side, depth, column)
    if not all(
        isclose(x, y)
        for x, y in (
            (column, 1.4),
            (pitch, TRIAL["track_pitch_m"]),
            (base["peak_kpa"], b["peak_soil_kpa"]),
            (base["minimum_kpa"], b["minimum_soil_kpa"]),
        )
    ):
        raise ValueError("Pressure check differs from priced pier")
    intensity = lc.MIX["rebar_t_per_m3"][INDEX]
    volume = n * b["concrete_m3"]
    material_rate = concrete + lc.STEEL * intensity
    rate = lc.MIX["support_works_usd_each"][INDEX] * 1.25
    material = volume * material_rate
    check(n * rate, p["resources"]["decks_usd"]["supports"], "support works only")
    route = [
        foundation_trial(stock, pitch, k, column, n, material_rate)
        for k in (soil, weak, max(ev["central_kpa"]))
    ]
    if not route[0]["passes_pressure_only"] or route[0]["width_m"] != side:
        raise ValueError("Priced trial is outside support family")
    for row in route[:2]:
        if (
            row["width_m"]
            != stock["soil_sensitivity"][str(row["kpa"])]["footing_width_m"]
        ):
            raise ValueError("Footing grid differs from the source family")
    station = trial["station_pitch_m"]
    unchanged = pressure(stock, station, side, depth, column)
    upgraded = foundation_trial(
        stock, station, soil, column, trial["interior_positions"], material_rate
    )
    offset = tomllib.loads(RIG.read_text())["platform"]["bent_column_lateral_m"]
    overlap = side / 2 + lc.CONCEPT["pier"]["footing_width_m"] / 2 - offset
    # Form the four vertical footing and column faces, four head sides and
    # its exposed underside. No top form or second charge for the column.
    faces = 4 * (side * depth + column * height) + 2 * h * (w + d) + w * d - column**2
    return dict(
        count=n,
        footing_m3=footing,
        column_m=column,
        height_m=height,
        column_m3=stem,
        cap_length_m=w,
        cap_width_m=d,
        cap_depth_m=h,
        cap_m3=head,
        contact_m2=faces,
        concrete_m3=volume,
        steel_t=volume * intensity,
        material_usd=material,
        material_usd_each=material / n,
        field_usd_each=rate,
        usd_each=material / n + rate,
        subtotal_usd=material + n * rate,
        route_trials=route,
        wider_cap=unchanged,
        wider_footing=upgraded,
        platform_column_offset_m=offset,
        platform_footing_width_m=lc.CONCEPT["pier"]["footing_width_m"],
        transverse_overlap_m=overlap,
        coordinated_design=False,
        foundation_accepted=False,
    )


def foundations(p, now, before, pier, concrete, ev):
    """Rebuild the shallow allowance and additional shafts in separate accounts."""
    from .construction import DEFAULTS, crossing

    g = f.BASKET["ground"]
    station = lc.STATION
    prior = before.get("foundation", {})
    schedule = now["foundation"]
    for order in (now, before):
        if order and order["foundation"] != lc.foundation_schedule(order["quantities"]):
            raise ValueError("Shaft count, rounding or paid length changed")

    def extra(k):
        return schedule[k] - prior.get(k, 0)

    route = extra("extra_guideway_shafts")
    islands = extra("elevated_platforms")
    shafts = extra("extra_station_shafts")
    length, dia = schedule["bored_length_m"], schedule["diameter_m"]
    metres = (route + shafts) * length
    if (
        metres != p["quantities"]["bored_m"]
        or islands != p["stations"]["elevated"]
        or dia != 1
        or not 0 < length <= 18
    ):
        raise ValueError("Recheck pile quantities or contractor comparison scope")
    area = pi * (dia / 2) ** 2
    steel = g["rebar_t_per_m3"]
    rate = (
        area
        * (mix_cost(g)["usd_m3"] + steel * lc.STEEL)
        * g["installed_to_material_factor"][INDEX]
    )
    guideway = route * length * rate
    check(guideway, p["resources"]["decks_usd"]["extra_shafts"], "guideway drilling")
    # Rebuild the entire elevated island bill to verify the portion attributable
    # to separate column lines, footings, crossheads and station piles.
    geom = lc.CONCEPT["pier"]
    columns = islands * lc.station_piers()
    heads = columns // station["column_lines"]
    template = lc.PLATFORM
    platform = (
        columns
        * (
            geom["column_width_m"] ** 2 * geom["column_height_m"]
            + geom["footing_width_m"] ** 2 * geom["footing_depth_m"]
        )
        + heads * template["head_volume_m3"]
    )
    bar = platform * lc.SITE["station_rebar_t_per_m3"]
    platform_usd = (
        platform * concrete
        + bar * lc.STEEL
        + columns * station["column_field"]
        + heads * station["head_form_work"]
    )
    panel = (
        template["panel_volume_m3"] * concrete
        + template["counted_straight_stock_kg"]
        * station["steel_detail_factor"]
        * lc.STEEL
        / 1000
        + station["panel_cast_lift"]
    )
    platform_shafts = shafts * length * rate
    check(
        platform_usd
        + platform_shafts
        + p["stations"]["panels_before_opening_trim"] * panel,
        p["components_usd"]["stations_access"]["island_and_supports"],
        "elevated platforms",
    )
    q, old = now["quantities"], before.get("quantities", {})
    check(
        (crossing(q, INDEX) - (crossing(old, INDEX) if old else 0)) * M,
        p["build_m"]["special_bridge_increment"] * M,
        "bridge premium",
    )
    water = (q["bridge_supports"] - old.get("bridge_supports", 0)) * DEFAULTS[
        "bridge_foundation_extra_usd_support"
    ][INDEX] + M * p["build_m"]["minor_water_supports"]
    return dict(
        route_shafts=route,
        platform_shafts=shafts,
        length_m=length,
        diameter_m=dia,
        metres=metres,
        volume_m3=metres * area,
        bar_t=metres * area * steel,
        usd_m=rate,
        route_usd=guideway,
        platform_usd=platform_shafts,
        price_test_usd=metres * (ev["pile_usd_m"] - rate),
        platform_columns=columns,
        platform_heads=heads,
        platform_concrete_m3=platform,
        platform_bar_t=bar,
        platform_shallow_usd=platform_usd,
        water_foundation_premium_usd=water,
        identifiable_supports_usd=pier["subtotal_usd"]
        + guideway
        + platform_usd
        + platform_shafts
        + water,
        support_concrete_m3=pier["concrete_m3"] + platform + metres * area,
        support_bar_t=pier["steel_t"] + bar + metres * area * steel,
        pile_group_design=None,
        priced_share_verified=False,
    )


def trade_test(p, pier, beam, ev):
    """How much of the field rate remains at two local proxy rates?

    The contractor may combine these headings. Do not add their value to the
    budget. The bar-fixing interview gives team output, not per-person output.
    """
    site, mix = ev["site"], ev["concrete"]
    n = pier["count"]
    bar, volume = pier["steel_t"] / n, pier["concrete_m3"] / n
    team_hours = site["crew"] * p["resources"]["shift_hours"]
    fix = bar * site["bar_iqd_t"] / f.FX
    form = pier["contact_m2"] * site["form_iqd_m2"] / f.FX
    other = (
        fsum(
            mix[k]
            for k in (
                "water_and_admixture",
                "batch_and_driver_pay",
                "delivery_and_mixer",
                "plant_and_loader",
            )
        )
        / f.FX
    )
    rem = pier["field_usd_each"] - fix - form - volume * other
    return dict(
        fixing_usd=fix,
        forming_usd=form,
        batch_and_delivery_usd=volume * other,
        extra_mix_usd_m3=other,
        remainder_each_usd=rem,
        remainder_usd_m3=rem / volume,
        fixing_h=team_hours * bar / site["bar_t_day"],
        forming_h=team_hours * pier["contact_m2"] / site["form_m2_day"],
        listed_h=p["resources"]["hours"]["support"] / n,
        beam_fixing_h=team_hours * beam["bar_t"] / site["bar_t_day"],
        beam_casting_h=p["resources"]["hours"]["casting"],
        verified_field_cost=None,
    )


def thermal(p, interval, evidence, dwell):
    """Replay the Airport thermal assumptions with the order at full load."""
    v = evidence["vehicle"]
    count = p["components"]["Roof HVAC module"] / p["cars"]
    if not count.is_integer() or count <= 0:
        raise ValueError("Uneven roof allocation")

    def run(size):
        case = passengers.evaluate(
            dict(
                cars=f.CAR["cars_per_train"],
                busiest_departure_load=f.CAR["normal_places_per_train"],
                normal_places_per_train=f.CAR["normal_places_per_train"],
                dwell_s=dwell,
                headway_min=interval / 60,
                assumed_cooling_kw_per_car=count * size,
            )
        )
        return case["summer_cases"]

    budget = run(v["catalogue_kw_thermal"])
    electric = run(v["electric_kw_thermal"])
    rows = []
    for k, case in budget.items():
        demand = case["required_cooling_kw_thermal"]
        output = case["trial_derated_cooling_kw_thermal"]
        high = electric[k]
        check(high["required_cooling_kw_thermal"], demand, "same cabin load")
        rows.append(
            dict(
                ambient_c=case["ambient_c"],
                indoor_c=case["setpoint_c"],
                relative_humidity=case["outdoor_relative_humidity"],
                required_kw=demand,
                trial_kw=output,
                margin_kw=output - demand,
                min_rated_kw_per_unit=demand / output * v["catalogue_kw_thermal"],
                electric_test_kw=high["trial_derated_cooling_kw_thermal"],
                auxiliary_demand_electric_kw=case["thermal_target_auxiliary_kw"],
            )
        )
    return dict(
        source="Airport summer comparison at the Baghdad order headway, dwell and full load",
        dwell_s=dwell,
        occupants=f.CAR["normal_places_per_train"],
        modules_per_car=int(count),
        summer=rows,
        hot_allowance_electric_kw=f.BAT["hot_auxiliary_kw"],
        equipment_selected=False,
        matched_price_usd=None,
    )


def fitout(p, now, before, evidence):
    """Split access, energy and train items once, in the paying account."""
    st = p["stations"]
    site = p["components_usd"]["stations_access"]
    n = p["site_count"]
    cfg = lc.STATION
    geom = f.SYSTEM["station_geometry"]
    area = st["platforms"] * geom["platform_clear_length_m"] * geom["island_width_m"]
    lifts = st["accessible_lifts"] * cfg["lift"]
    stairs = st["staircases"] * cfg["stairs"]
    check(
        lifts + stairs + n * cfg["covered_approach"], site["access"], "station access"
    )
    check(
        area * cfg["lighting_fire_services"], site["lighting_fire"], "lighting and fire"
    )
    check(
        st["platform_door_openings"] * cfg["edge_door"],
        site["platform_doors"],
        "platform doors",
    )
    sun = f.ENERGY["solar"]
    energy = p["energy_usd_m"]
    storage = (now["stationary_mwh"] - before.get("stationary_mwh", 0)) * 1000
    check(
        energy["stationary_storage"] * M,
        storage * sun["storage_per_kwh"],
        "network battery",
    )
    check(
        (energy["stationary_storage"] + energy["pv"]) * M,
        p["build_m"]["grid_charging_buffers"] * M,
        "stationary power",
    )
    check(
        (energy["feeders"] + energy["chargers"]) * M,
        p["build_m"]["line_traction_supply"] * M,
        "line power",
    )
    # The historical opening quantities in the fit-out enquiry are for a
    # different lot. Only check the per-car evidence used by this order.
    with FITOUT.open() as source:
        stock = {
            r["group"]: r
            for r in csv.DictReader(source)
            if r["source_scope"] == "installed allocation"
        }
    units = p["components"]
    cars = p["cars"]
    for name in (
        "Roof HVAC module",
        "Door opening and controller",
        "Removable powered bogie",
        "Wheelset",
    ):
        if int(stock[name]["per_car"]) * cars != units[name]:
            raise ValueError("Check mechanical allocation for " + name)
    saloon = stock["Floor, skin, glazing, seats, wheelchair fittings and insulation"]
    if saloon["per_car"] or stock["Drive and HVAC cooling circuits"]["per_car"]:
        raise ValueError(
            "Revisit the interior and cooling allowances against new quantities"
        )
    car = p["components_usd"]["vehicles"]
    for k, name in (
        ("hvac", "Roof HVAC module"),
        ("door", "Door opening and controller"),
        ("wheelset", "Wheelset"),
        ("brake_per_bogie", "Removable powered bogie"),
        ("motor_gear", "Axle drive module"),
    ):
        check(car[k], units[name] * f.V[k], k)
    door_controls = (
        units["Door opening and controller"] * f.ELECTRONICS["door_controller"]
    )
    check(
        car["traction_pack"] + car["thermal_and_fire"],
        p["pack_kwh"]
        * (f.BAT["pack_per_kwh"] + f.BAT["thermal_fire_enclosure_per_kwh"]),
        "protected propulsion packs",
    )
    check(
        car["emergency"],
        p["fleet"] * f.BAT["service_kwh"] * f.BAT["emergency_per_kwh"],
        "train backup",
    )
    check(car["enclosure_interior"], cars * f.V["enclosure_interior"], "car envelope")
    check(
        car["spares"],
        f.V["spares_share"]
        * fsum(
            total
            for k, total in car.items()
            if k not in ("spares", "steel", "frame_work", "assembly", "trial_checks")
        ),
        "initial equipment spares",
    )
    running = fsum(
        car[k]
        for k in (
            "wheelset",
            "axlebox",
            "primary",
            "secondary",
            "brake_per_bogie",
            "motor_gear",
            "drive_module",
            "mounting_protection",
        )
    )
    target = evidence["vehicle"]
    if (
        target["wheelchairs_per_car"] != 2
        or f"{target['seats_per_car']} seats, two wheelchair places"
        not in (f.BG / "VEHICLE.md").read_text()
    ):
        raise ValueError("Passenger target changed")
    return dict(
        lifts_usd=lifts,
        stairs_usd=stairs,
        approaches_usd=n * cfg["covered_approach"],
        platform_m2=area,
        escalators_in_budget=False,
        escalator_offer_usd=None,
        stationary_kwh=storage,
        pv_area_m2=p["pv_kw"] * sun["area_m2_kw"],
        station_backup_kwh=None,
        station_design_load_kw=lc.O["station_aux_kw"],
        hvac_usd_car=car["hvac"] / cars,
        door_controls_usd=door_controls,
        doors_and_controls_usd_car=(car["door"] + door_controls) / cars,
        traction_protected_usd_car=(car["traction_pack"] + car["thermal_and_fire"])
        / cars,
        emergency_kwh=p["fleet"] * f.BAT["service_kwh"],
        running_equipment_usd=running,
        seat_target=cars * target["seats_per_car"],
        wheelchair_target=cars * target["wheelchairs_per_car"],
        confirmed_seats_each=None,
        glazing_m2=None,
        cooling_duty_verified=False,
    )


def industry(p, order, previous, ev, beam, civil_factor):
    """Check purchased facilities separately from hired production services."""
    works = p["components_usd"]["tooling_recovery"]
    settings = f.CAP
    area = ceil(
        p["new_bays"]
        * settings["assembly_bay_area_m2"]
        * settings["factory_storage_area_factor"]
    )
    check(area, p["hall_m2"], "gross assembly area")
    check(
        area * settings["factory_building_iqd_per_m2"][INDEX] / f.FX,
        works["hall"],
        "train building",
    )
    machines = p["resources"]["frame_resources"]
    lots = order["delivery"]["vehicle"]["frame_orders"]
    old = previous["delivery"]["vehicle"]["frame_orders"] if previous else []

    def welders(lot):
        return max(3, lot["machines"]["body"] + lot["machines"]["bogies"])

    # The cumulative machine count can include equipment in service on
    # the prior order. Take only this purchase, as in the factory ledger.
    fixed = {
        "vehicle-body-bed": machines["body"],
        "vehicle-bogie-bed": machines["bogies"],
        "vehicle-arc-set": sum(map(welders, lots)) - sum(map(welders, old)),
        "vehicle-prep": machines["prep"],
        "vehicle-saw": machines["saw"],
        "vehicle-stores": len(lots) - len(old),
    }
    rates = f.article()[2]["rates"]
    fit = {
        t["resource"]: t["incremental"]
        for t in p["manufacture"]["tools"]
        if rates[t["resource"]]["basis"] == "units"
    }

    def cost(group):
        return fsum(n * f.LOCAL["workshop"][k] for k, n in group.items())

    check(cost(fit), works["assembly_kit"], "purchased finishing equipment")
    # The remainder must reconcile to the shared CNC first-off and jig
    # allowance in rapid-production/compare.py, once per frame lot.
    qualification = works["frame_tools"] - cost(fixed)
    check(qualification, (len(lots) - len(old)) * 17_000, "frame qualification")
    check(
        (cost(fixed) + qualification + cost(fit) + works["hall"] + works["article"]),
        p["factory_m"] * M,
        "train works excluding rescue",
    )
    # One dedicated M16 yard is already loaded with allowances outside
    # elevated_civil. Strip those once for a like-scope quantity check.
    decks = p["resources"]["decks_usd"]
    yard_count = order["yards"] - (previous["yards"] if previous else 0)
    moulds = yard_count * gd.D["moulds_per_yard"]
    supply = fsum(
        decks[k]
        for k in (
            "two_yard_forms",
            "shared_yard_forms",
            "terminal_yard_temporary_hardstand",
            "shared_yard_hardstand",
        )
    )
    extra = p["extra_yard_m"] * M / civil_factor
    expected = (
        moulds * TRIAL["bed_and_form_usd"][INDEX] * 2**0.8
        + yard_count
        * gd.YARD["area_m2"]
        * gd.PRICES["yard_temporary_hardstand_usd_m2"][INDEX]
    )
    check(supply + extra, expected, "mould and hardstand purchases")
    industrial = ev["industrial"]
    published = industrial["factory_thousand_iqd"] * 1000 / industrial["factory_m2"]
    return dict(
        assembly_allowance_m2=settings["assembly_bay_area_m2"],
        floor_factor=settings["factory_storage_area_factor"],
        frame_purchase=fixed,
        assembly_purchase=fit,
        qualification_usd=qualification,
        equipment_usd=cost(fixed) + cost(fit) + qualification,
        permit_hall_usd=p["market"]["factory_permit_iqd_m2"] * area / f.FX,
        permit_factory_usd=(p["factory_m"] + p["market"]["hall_difference_m"]) * M,
        all_reporting_iqd_m2=published,
        kit_usd=[v * area for v in industrial["kit_usd_m2"]],
        yards=yard_count,
        moulds=moulds,
        in_civil_usd=supply,
        extra_direct_usd=extra,
        yard_direct_usd=expected,
        batch_plant_test_usd=yard_count * ev["concrete"]["plant_usd"],
        average_concrete_day_m3=gd.D["cast_pieces_per_yard_day"]
        * beam["concrete_m3"]
        / beam["count"],
        accepted_installed_cost=None,
    )


def yard_duty(p, jobs, beam, ev):
    """Minimum flow averaged over paid yard shifts, by construction section."""
    example = ev["casting"]["gross_m3_h"]
    path = f.SHOP / "infrastructure/civil-resources.toml"
    (resource,) = (
        r
        for r in tomllib.loads(path.read_text())["resource"]
        if r["id"] == "civil-placement"
    )
    if not resource["specification"].startswith(f"Trial {example:g} m³/h"):
        raise ValueError("Confirm the placement comparison")
    records = []
    for j in jobs:
        volume = (
            beam["area_m2"] * j["budget_girder_m"]
            + beam["thickening_m3"] * j["budget_girders"]
        )
        shifts = p["resources"]["casting_shifts"][j["section"]]
        records.append(
            dict(
                section=j["section"],
                volume_m3=volume,
                shifts=shifts,
                rate_m3_h=volume / (shifts * gd.SHIFT),
                extra_shifts_at_reference=max(
                    0, ceil(volume / (example * gd.SHIFT)) - shifts
                ),
            )
        )
    n = sum(r["shifts"] for r in records)
    additional = sum(r["extra_shifts_at_reference"] for r in records)
    check(fsum(r["volume_m3"] for r in records), beam["concrete_m3"], "yard volume")
    return dict(
        shifts=n,
        mean_m3_h=beam["concrete_m3"] / (n * gd.SHIFT),
        peak_section_m3_h=max(r["rate_m3_h"] for r in records),
        at_reference_extra_shifts=additional,
        extra_hours_if_full_crew=additional
        * gd.SHIFT
        * sum(gd.E["yard_crew"].values()),
        sections=records,
        confirmed_net_placement_m3_h=None,
    )


def verify(order, previous, p, evidence):
    """Reject different lots, then compare against each purchased item once."""
    from .quote_check import factor

    now = order["delivery"]
    before = previous["delivery"] if previous else {}
    for k in ("candidate", "evaluation", "assembly"):
        if (
            p[k] != now[k]
            or now[k] != order[k]
            or (previous and before[k] != previous[k])
        ):
            raise ValueError("Mixed quantity and cost identities")
    old = before.get("sections", [])
    if now["sections"][: len(old)] != old:
        raise ValueError("Route changed between orders")
    jobs = now["sections"][len(old) :]
    stock = gd.handling_stock(max(j["budget_bays"] for j in jobs))
    mix = mix_cost(lc.MIX)
    concrete = mix["usd_m3"] * TRIAL["material_delivery_multiplier"][INDEX]
    if not isclose(concrete, mix["usd_m3"]):
        raise ValueError("Reconcile delivery before comparing installation rates")
    beam = beams(p, jobs, stock, concrete)
    site = evidence["site"]
    pier = supports(p, stock, concrete, site)
    check(
        fsum(beam["material_usd"].values()) + pier["material_usd"],
        p["resources"]["decks_usd"]["materials"],
        "girder and pier materials",
    )
    shaft = foundations(p, now, before, pier, concrete, site)
    trade = trade_test(p, pier, beam, evidence)
    civil = factor("elevated_civil", p["build_m"])
    hall = industry(p, order, previous, evidence, beam, civil)
    # Isolated quote tests at original financing terms. Do not credit any
    # contingency draw, settle UK content, or combine incompatible footings.
    reserve = p["price_room_m"] * M
    left = p["market"]["remaining_room_m"] * M
    weaker = pier["route_trials"][1]["material_change_usd"]
    wider = pier["wider_footing"]["material_change_usd"]

    def changed(extra):
        if extra is None:
            return None
        return dict(
            installed_change_m=extra * civil / M,
            remaining_m=(reserve - extra * civil) / M,
            funded_m=p["financed_m"] + extra * civil / M,
        )

    sensitivity = dict(
        civil_factor=civil,
        weaker_ground=changed(weaker),
        wider_station=changed(wider),
        drilling=changed(shaft["price_test_usd"]),
        per_extra_pair_usd=civil
        * shaft["length_m"]
        * site["pile_usd_m"]
        * f.BASKET["ground"]["piles_per_affected_support"],
        support_room_usd=reserve / civil / pier["count"],
        support_room_after_buildings_usd=left / civil / pier["count"],
        girder_room_usd=reserve / civil / beam["count"],
        mix_room_usd_m3=reserve / civil / (beam["concrete_m3"] + pier["concrete_m3"]),
        support_count_after_buildings=(
            floor(left / civil / (weaker / pier["count"]))
            if weaker and weaker > 0 and left >= 0
            else None
        ),
        finance_unchanged=True,
    )
    return dict(
        mix=mix,
        beam=beam,
        pier=pier,
        shafts=shaft,
        trades=trade,
        equipment=fitout(p, now, before, evidence),
        cooling=thermal(
            p,
            order["interval"],
            evidence,
            max(l["dwell_s"] for l in order["delivery"]["supply"]["lines"].values()),
        ),
        yard_duty=yard_duty(p, jobs, beam, evidence),
        works=hall,
        sensitivity=sensitivity,
        arithmetic_reconciled=True,
        installed_price_confirmed=False,
    )
