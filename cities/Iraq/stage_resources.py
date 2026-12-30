"""Trace Baghdad people, plant and transport to the existing priced packages.

No new rates enter the project. Labour inside a supplied or operated rate
cannot also be charged as payroll. Money here is in individual USD.
"""

from collections import Counter
from math import ceil, fsum, isclose

from . import girder_delivery as gd, factory, local_cost as lc
from .factory import BASIS, FX, SHARED_RATE
from .girder_delivery import D, E, INDEX, PRICES, SHIFT, YARD


def check(total, target, label):
    if not isclose(total, target, abs_tol=0.01, rel_tol=1e-11):
        raise ValueError(f"Check {label} against the works bill ({total}, {target})")


def method(job):
    """Unpack the paired or operated method and reconcile to the selected job."""
    n = job["budget_bays"]
    kind, hours = gd.erection.METHODS[job["selected_planning_method"]]
    stock = gd.handling_stock(n)
    if stock["physical_id"] != job["civil_physical_id"]:
        raise ValueError("Different girder or design load")
    act = gd.erection.compare_method(
        kind,
        hours,
        bays=n,
        residual_m=0,
        stock=stock,
        params=E,
        exclusion_pct=D["overhead_exclusion_pct"],
        yard=YARD,
        shared_offsite_yard=kind != "rail",
    )
    base = act["cases"][SHARED_RATE]
    parts = Counter(base["common_scope_breakdown_usd"])
    del parts["common_elevated_scope"]
    parts.update(base["road_allowance_usd"])
    parts.update(base["temporary_and_other_costs_usd"])
    adj = dict(job["measured_adjustment_usd"])
    parts["road_occupation"] += adj.pop("lane_shifts")
    days = 0
    if kind == "rail":
        road = stock["standard_only_cost_cases"][SHARED_RATE]["installed_breakdown_usd"]
        added = job["added_road_trips"]
        for field in ("haul", "erection"):
            parts[field] += added * road[field] / (2 * n)
        parts["supplies"] -= (
            added * PRICES["power_consumables_usd_per_launched_girder"][INDEX]
        )
        adj.pop("interface_road_fallback")
        rate = fsum(
            PRICES[k + "_dry_use_usd_day_each"][INDEX] for k in ("launcher", "flatbed")
        )
        extra = adj.pop("hire") / rate
        days = act["launcher_dry_hire_days_across_fronts"] + extra
        for field in ("launcher_dry_use", "flatbed_dry_use"):
            parts[field] += extra * PRICES[field + "_usd_day_each"][INDEX]
        parts["launcher_payroll"] += adj.pop("payroll")
        parts["terminal_yard_temporary_land_lease"] += adj.pop("lease")
    # Re-evaluate the actual lengths and close a loop once. Resolve the net
    # adjustments into materials, fabrication, site operations and supports.
    length = job["budget_girder_m"] / stock["beams"]
    sec = stock["section"]
    cut = dict(
        stock,
        span_m=length,
        section=dict(
            sec, volume_m3=length * sec["area_m2"] + sec["local_thickening_m3"]
        ),
        supports=job["support_positions"],
    )
    amounts = gd.family.cost(cut, lc.MIX, gd.SHOP, gd.MATERIALS, [])[SHARED_RATE][
        "installed_breakdown_usd"
    ]
    for name in ("materials", "fabrication", "stressed_after_landing", "supports"):
        parts[name] = amounts[name]
    adj.pop("measured_stock")
    adj.pop("seam")
    if "late_shift" in adj:
        ratio = adj.pop("late_shift") / (parts["haul"] + parts["erection"])
        for k in ("haul", "erection"):
            parts[k] *= 1 + ratio
    parts.update(adj)
    check(fsum(parts.values()), job["civil_scope_usd"][BASIS], job["section"])
    check(
        parts["road_occupation"],
        job["road_shift_bookings"] * gd.family.TRIALS["closure_usd_shift"][INDEX],
        "lane bookings",
    )
    return dict(parts), days


def viaduct(o):
    a = o["delivery"]
    q = a["quantities"]
    parts = Counter()
    casting = {}
    plant_days = 0
    lease = 0
    for job in a["sections"]:
        row, days = method(job)
        kind, shift_length = gd.erection.METHODS[job["selected_planning_method"]]
        crews = gd.erection.crews(
            E,
            kind == "rail",
            days,
            job["road_shift_bookings"],
            shift_length,
            job["loaded_beam_trips"],
            1,
        )
        yard_hours = job["paid_total_method_and_casting_hours"] - fsum(
            t["paid_hours"] for t in crews
        )
        shifts, spare = divmod(yard_hours, SHIFT * sum(E["yard_crew"].values()))
        if spare or shifts <= 0 or job["section"] in casting:
            raise ValueError("Check the booked shifts for " + job["section"])
        casting[job["section"]] = int(shifts)
        parts.update(row)
        plant_days += days
        if days:
            lease += (
                job["calendar_days"]
                * 2
                * YARD["area_m2"]
                * PRICES["yard_temporary_land_lease_usd_m2_day"][INDEX]
            )
    check(parts.pop("terminal_yard_temporary_land_lease", 0), lease, "free yard land")
    count = a["yard_plan"]["shared_yards_in_elevated_civil"]
    parts.update(
        shared_yard_forms=count
        * D["moulds_per_yard"]
        * gd.family.TRIALS["bed_and_form_usd"][INDEX]
        * 2**0.8,
        shared_yard_hardstand=count
        * YARD["area_m2"]
        * PRICES["yard_temporary_hardstand_usd_m2"][INDEX],
        drains_and_evacuation=(q["elevated_m"] + q["ramp_m"])
        * lc.ROUTE["evacuation_drainage_m"],
        joint_hardware=q["budget_girders"]
        * factory.BENCH["process_assumptions"][
            "end_joint_drains_lifting_hardware_iqd_per_span"
        ][INDEX]
        / FX,
        extra_shafts=lc.foundations(q["support_positions"], INDEX),
    )
    check(
        fsum(parts.values()),
        o["rates"][BASIS]["build"]["elevated_civil"] * 1e6,
        "viaduct",
    )
    return parts, plant_days, casting


def workshop(o):
    """Trace setup, hire, consumables and wages separately, including overlap."""
    f = o["delivery"]["vehicle"]
    parts = f["prices"][BASIS]["parts_usd"]
    batches = [factory.frames(t["cars"]) for t in f["frame_orders"]]
    machine_counts = Counter()
    frame = Counter()
    rounding = 0
    for row in batches:
        # The workshop quote rounds four components and their total
        # independently to whole USD. Keep the total and show the residual.
        quote = row["price"][BASIS]
        residual = quote["total_usd"] - sum(
            quote[k]
            for k in (
                "setup_tooling_usd",
                "hours_and_shifts_hire_usd",
                "direct_local_labour_usd",
                "consumables_upkeep_allowance_usd",
            )
        )
        if not -2 <= residual <= 2:
            raise ValueError("Frame price exceeds the rounding bound")
        rounding += residual
        machine_counts.update(row["machines"])
        frame.update(row["price"][BASIS])
    setup = frame["setup_tooling_usd"]
    check(setup, parts["tooling_recovery"]["frame_tools"], "frame setup")
    labour = factory.article()[4]["direct_assembly_labour"]
    hour_rate = labour["cases"][SHARED_RATE]["usd_per_car"] / labour["hours_per_car"]
    kit, hire, lanes, log = factory.fitout(f["cars"], f["production_years"], INDEX)
    check(kit, parts["tooling_recovery"]["assembly_kit"], "fit-out tools")
    if lanes != f["fitout_lanes"] or log != f["fitout_bookings"]:
        raise ValueError("Check production tools")
    costs = Counter(
        frame_tools=setup,
        frame_quote_rounding=rounding,
        frame_hire=frame["hours_and_shifts_hire_usd"],
        frame_wages=frame["direct_local_labour_usd"],
        frame_consumables=frame["consumables_upkeep_allowance_usd"],
        finishing_tools=kit,
        finishing_hire=hire,
        finishing_wages=(f["direct_hours"] - f["frame_hours"]) * hour_rate,
        test_wages=factory.V["final_test_hours"] * f["cars"] * hour_rate,
    )
    check(
        fsum(costs.values()),
        setup
        + kit
        + fsum(
            parts["vehicles"][k] for k in ("assembly", "frame_work", "trial_checks")
        ),
        "train work",
    )
    return costs, machine_counts


def included(order, before, package, source):
    deck, days, casting = viaduct(order)
    shop, machines = workshop(order)
    a = order["delivery"]
    b = before["delivery"] if before else {}
    f = a["vehicle"]
    if before:
        old, previous, earlier = viaduct(before)
        for k, v in earlier.items():
            check(casting.pop(k), v, "previous casting shifts")
        deck.subtract(old)
        days -= previous
        old, other = workshop(before)
        shop.subtract(old)
        machines.subtract(other)
    work = a["workforce"]
    previous = b.get("workforce", {})
    wage_keys = {
        "casting": "paid_casting_hours",
        "launch": "paid_rail_fed_erection_hours",
        "road_and_haul": "paid_road_erection_and_haul_hours",
    }
    hours = {k: work[key] - previous.get(key, 0) for k, key in wage_keys.items()}
    check(
        fsum(hours.values()),
        work["paid_deck_and_casting_hours"]
        - previous.get("paid_deck_and_casting_hours", 0),
        "deck hours",
    )
    where = {
        "support": "standard_support_paid_person_hours_at_75pct",
        "permanent_track": "permanent_track_paid_person_hours",
        "ground": "ground_paid_hours",
    }
    other = {
        k: a["support_and_track"][key] - b.get("support_and_track", {}).get(key, 0)
        for k, key in where.items()
    }
    check(
        sum(casting.values()) * sum(E["yard_crew"].values()) * SHIFT,
        hours["casting"],
        "paid yard shifts",
    )
    yards = a["yard_plan"]
    check(yards["purchased_yard_sites"], order["yards"], "funded yards")
    check(order["yards"] * YARD["area_ha"], order["yard_ha"], "funded yard area")
    if yards["concurrent_yard_sites"] > order["yards"]:
        raise ValueError("Calendar uses more sites than the order paid for")
    frame = f["frame_hours"] - b.get("vehicle", {}).get("frame_hours", 0)
    left = f["direct_hours"] - b.get("vehicle", {}).get("direct_hours", 0) - frame
    tests = package["cars"] * factory.V["final_test_hours"]
    hours.update(other, frame=frame, finishing=left, final_test=tests)
    depot = depot_parts(f)
    if before:
        depot.subtract(depot_parts(b["vehicle"]))
    hours["depot_track"] = depot["priced_field_hours"]
    people = fsum(hours.values())
    if any(v < 0 for v in hours.values()):
        raise ValueError("Review cumulative crew shifts")
    road = deck["haul"] + deck["erection"]
    launch = fsum(
        deck[key]
        for key in (
            "launcher_mobilisation",
            "launcher_dry_use",
            "flatbed_mobilisation",
            "flatbed_dry_use",
        )
    )
    track = track_parts(a["quantities"])
    operating = staff(order)
    if before:
        track.subtract(track_parts(b["quantities"]))
        operating.subtract(staff(before))
    field = {
        k: v for k, v in track.items() if k.startswith("field_") and k.endswith("_usd")
    }
    remaining = package["build_m"]["track_walkways"] * 1e6 - fsum(field.values())
    check(track["track_m"], 2000 * package["route_km"], "track metres")
    if remaining <= 0:
        raise ValueError("Track installation exhausts the rail and walkway allowance")
    rates = {
        key: source["wage_" + key] / (SHIFT * FX)
        for key in ("skilled", "semi_skilled", "unskilled", "engineer")
    }
    rates.update(
        frame=shop["frame_wages"] / frame,
        finishing=shop["finishing_wages"] / left,
        launcher_base=PRICES["effective_paid_labor_usd_hour"][INDEX],
        service_technician=lc.O["technician_usd_h"],
    )
    return dict(
        hours=hours,
        track=dict(track),
        depot_track=dict(depot),
        track_usd=dict(field, rails_fasteners_welds_access=remaining),
        operating=dict(operating),
        including_track_factory_hours=people
        + track["rail_hours"]
        + track["fastener_hours"]
        + depot["rail_hours"]
        + depot["fastener_hours"],
        identified_hours=people,
        shift_hours=SHIFT,
        hours_coverage="partial",
        decks_usd=dict(deck),
        works_usd=dict(shop),
        road_plant_m=road / 1e6,
        launcher_and_flatbed_m=launch / 1e6,
        paired_front_days=days,
        launcher_machine_days=days,
        flatbed_machine_days=days,
        frame_resources=dict(machines),
        casting_shifts=casting,
        moulds_in_use=yards["concurrent_moulds"],
        haul_units=yards["haul_vehicles"],
        drivers_day=yards["drivers_day"],
        drivers_afternoon=yards["drivers_afternoon"],
        casting_posts=work["peak_covered_posts_envelope"]["casting_day"],
        rates_usd_h=rates,
        explicit_payroll_m=(
            deck["launcher_payroll"]
            + shop["frame_wages"]
            + shop["finishing_wages"]
            + shop["test_wages"]
            + track["field_wages_usd"]
            + depot["field_wages_usd"]
        )
        / 1e6,
        shop_pay_m=(shop["frame_wages"] + shop["finishing_wages"] + shop["test_wages"])
        / 1e6,
        machine_hire_m=(shop["frame_hire"] + shop["finishing_hire"]) / 1e6,
        machinery_and_jigs_m=(shop["frame_tools"] + shop["finishing_tools"]) / 1e6,
        one_dollar_hour_change_m=people / 1e6,
        all_in_labour_m=None,
        support_vehicle_m=None,
    )


def depot_parts(stock):
    length = (
        stock["storage_m"]
        + stock["maintenance_bays"] * factory.CAP["depot_bay_length_m"]
    )
    return track_parts(dict(service_route_km=length / 2000))


def track_parts(q):
    """Track factory hours are inside the steel and fastener rates.

    Round the purchases over each gross order as in civil_cost. Field crew
    planning rounds per line, while the paid unit rate is continuous per m.
    """
    m = 2000 * q["service_route_km"]
    rates = factory.rail_rates(INDEX)
    p = factory.BENCH["process_assumptions"]

    def get(k):
        return p[k][INDEX]

    kg = m * rates["rail_kg_m"]
    sets = ceil(m * rates["fasteners_m"])
    shifts = m / get("rail_track_m_per_shift")
    wage = factory.BENCH["unit_rates"][SHARED_RATE]["loaded_two_shift_wage_iqd_h"]
    machine = shifts * get("rail_install_machine_iqd_per_8h_shift") / FX
    survey = shifts * get("rail_geometry_quality_iqd_per_shift") / FX
    pay = shifts * get("rail_install_crew") * 8 * wage / FX
    check(machine + survey + pay, rates["installation"] * m, "track installation")
    return Counter(
        track_m=m,
        rail_kg=kg,
        fastener_sets=sets,
        rail_hours=kg * get("rail_process_h_per_kg"),
        fastener_hours=sets * get("fastener_process_h_per_set"),
        priced_field_hours=shifts * get("rail_install_crew") * 8,
        field_machine_usd=machine,
        field_geometry_usd=survey,
        field_wages_usd=pay,
    )


def staff(order):
    from .automation import roster

    o = lc.O
    terms = order["rates"][BASIS]
    n = order["sites"]
    team, _ = roster(
        dict(
            sites=n,
            lines=len(order["codes"]),
            build=0,
            bid=dict(workforce=0, opex=terms["opex"]),
        ),
        (0, 0),
        "lean",
    )
    check(team["rail_change"], terms["upkeep"]["automation_staff"], "staffing")
    annual = order["delivery"]["train_km_year"] * factory.CAR["cars_per_train"]
    car_hours = annual * o["vehicle_hours_per_1000_car_km"] / 1000
    parts = annual * o["vehicle_parts_per_car_km"]
    check(
        parts + car_hours * o["technician_usd_h"],
        terms["upkeep"]["vehicles_and_operations"] * 1e6,
        "service",
    )
    extra = n * o["station_hours_day"] * 365
    return Counter(
        {k: v for k, v in team.items() if k.endswith(("_posts", "_fte"))},
        car_hours=car_hours,
        station_hours=extra,
        annual_m=terms["opex"],
        staff_pay_m=team["rail_payroll"],
        system_support_m=team["systems_support"],
        identifiable_pay_m=team["rail_payroll"]
        + (car_hours + extra) * o["technician_usd_h"] / 1e6,
    )
