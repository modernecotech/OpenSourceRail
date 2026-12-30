"""Scope and readiness checks for the two Baghdad orders.

Amounts in the financing ledger are USD millions. The equipment return is
in dollars. Calendar months are measured from the first financial close.
These enquiries never confer authority to build or operate.
"""

from collections import Counter
from functools import lru_cache
from itertools import chain
from heapq import heapreplace
from math import ceil, floor, fsum, isclose
import json
import tomllib
from pathlib import Path

from engineering.station_rail.common import identity
from engineering.design_search.line_benchmark_civil import PARAMETERS
from . import cost_check, factory, stage_resources
from .capital import write_csv
from .factory import BASIS, BAT, FX, LAND, LOCAL, SHOP
from .inputs import HERE
from .finance import P
from .local_cost import K
from .stage_access import RULES

P_EXPORT = P["rates"][-1]
SPEC = HERE / "delivery.toml"
CONFIG = tomllib.loads(SPEC.read_text())
TIMING = CONFIG["programme"]
SOURCES = CONFIG["evidence"]
MANDATE = RULES["mandate"]
TABLES = SHOP / "infrastructure/civil-resources.toml"
RATES = SHOP / "shop-rates.toml"
MONTH = 365 / 12
MILLION = 1_000_000


def inputs():
    from .quote_check import TEMPLATE

    return [
        SPEC,
        *factory.sources(),
        stage_resources.gd.erection.ASSUMPTIONS,
        *(
            Path(p.__file__)
            for p in (
                stage_resources.gd.erection,
                stage_resources.gd.family,
                stage_resources.gd.beams,
            )
        ),
        cost_check.RIG,
        cost_check.FITOUT,
        factory.BG / "VEHICLE.md",
        cost_check.passengers.SYSTEM,
        cost_check.passengers.TRIAL,
        cost_check.passengers.DOOR,
        factory.BG / "engineering/simulation/passengers.py",
        TABLES,
        RATES,
        TEMPLATE,
        HERE / "mandate.toml",
        HERE.parents[1] / "engineering/design_search/line_benchmark_civil.py",
        SHOP / "factory-routes.json",
        factory.BG / "iraq-market.toml",
        factory.BG / "airport-works.toml",
    ]


def delta(values, old):
    """Incremental order after subtracting all earlier physical items once."""
    if old and set(old) != set(values):
        raise ValueError("Reconcile scope before comparing orders")
    return {key: value - old.get(key, 0) for key, value in values.items()}


def priced_packages(order, before, facility):
    """Return the component bill behind each order, preserving common costs."""
    a = order["delivery"]
    if before and any(
        before["delivery"][k] != before[k]
        for k in ("assembly", "candidate", "evaluation")
    ):
        raise ValueError("Mixed earlier order or evaluation")
    b = before["delivery"] if before else {}
    if (
        any(a[k] != order[k] for k in ("candidate", "assembly", "evaluation"))
        or facility["order"] != a["assembly"]
    ):
        raise ValueError("Mixed physical order or evaluation")
    f, prior = a["vehicle"], b.get("vehicle", {})
    pieces = f["prices"][BASIS]["parts_usd"]
    previous = prior["prices"][BASIS]["parts_usd"] if prior else {}
    stations = delta(a["station_usd"], b.get("station_usd", {}))
    breakdown = dict(stations_access=stations)
    for k, v in pieces.items():
        breakdown[k] = delta(v, previous.get(k, {}))
    base = order["rates"][BASIS]["build"]
    earlier = before["rates"][BASIS]["build"] if before else {}
    bill = delta(base, earlier)
    if not isclose(fsum(bill.values()), facility["base"]):
        raise ValueError("Construction and financing cover different works")
    for name, amounts in breakdown.items():
        # The second order may reuse equipment. Keep any actual credits visible.
        if not isclose(fsum(amounts.values()), bill[name] * MILLION, abs_tol=0.01):
            raise ValueError("Unreconciled package " + name)
    duty = a["duties"] - b.get("duties", 0)
    contingency = bill["risk_and_freight"] - duty
    components = {k: bill[k] for k in breakdown}
    stations = delta(a["stations"], b.get("stations", {}))
    counts = delta(f["components"], prior.get("components", {}))

    def more(key):
        return f[key] - prior.get(key, 0)

    if (
        more("fleet") * factory.CAR["cars_per_train"] != more("cars")
        or counts["Wheelset"] != counts["Axle drive module"]
        or stations["accessible_lifts"] != facility["sites"] * 2
    ):
        raise ValueError("Check station and vehicle counts")
    stock = a["stock"]
    earlier_lines = b.get("stock", {})
    if any(stock.get(k) != v for k, v in earlier_lines.items()):
        raise ValueError("The extension changes a previously priced stop")
    existing = set(chain.from_iterable(earlier_lines.values()))
    new = [s for k, ids in stock.items() if k not in earlier_lines for s in ids]
    if (
        len(set(new) - existing) != facility["sites"]
        or len(new) != stations["platforms"]
        or len(set(new)) + len(existing - set(new)) != order["sites"]
    ):
        raise ValueError("Check new, shared and existing station sites")
    amounts = {
        "stations": ("stations_access", "new site", facility["sites"]),
        "trains": ("vehicles", "six-car set", more("fleet")),
        "depots": ("depots_control", "depot", more("depots")),
        "factory": ("tooling_recovery", "order", 1),
    }
    packages = {}
    room = -facility["gap"]
    from .quote_check import factor

    for label, (key, unit, n) in amounts.items():
        value = components[key]
        packages[label] = dict(
            unit=unit,
            units=n,
            direct_m=value,
            average_usd=MILLION * value / n,
            remaining_per_unit_usd=room * MILLION / (n * factor(key, bill)),
        )
    direct_m = fsum(components.values())
    vehicles = breakdown["vehicles"]
    workshop = breakdown["tooling_recovery"]
    depots = breakdown["depots_control"]
    factory_m = components["tooling_recovery"] - workshop["recovery"] / MILLION
    control_m = depots["control"] / MILLION
    depot_m = components["depots_control"] - control_m
    kg = factory.BASKET["materials"]
    q = a["quantities"]
    old = b.get("quantities", {})
    civil = {
        k: q[k] - old.get(k, 0)
        for k in (
            "budget_girders",
            "support_positions",
            "held_bays",
            "ramp_m",
            "ground_m",
            "held_m",
            "budget_bays",
            "loaded_beam_trips",
            "access_packages",
            "major_bridges",
            "ground_culverts",
        )
    }
    energy = delta(a["energy_usd_m"], b.get("energy_usd_m", {}))
    pv_kw = 1000 * (order["solar_mwp"] - (before["solar_mwp"] if before else 0))
    if not isclose(
        energy["pv"] * MILLION, pv_kw * factory.ENERGY["solar"]["pv_per_kw"]
    ):
        raise ValueError("Different solar order")
    extra = {
        k: q[k] - old.get(k, 0)
        for k in (
            "ground_earth_m3",
            "ground_concrete_m3",
            "ground_rebar_t",
            "road_shift_bookings",
            "temporary_track_km",
            "bearings",
        )
    }
    civil.update(
        extra,
        bored_m=a["foundation"]["bored_m"] - b.get("foundation", {}).get("bored_m", 0),
    )
    return dict(
        stage=facility["stage"],
        candidate=a["candidate"],
        assembly=a["assembly"],
        evaluation=a["evaluation"],
        build_m=bill,
        annual_m=delta(
            order["rates"][BASIS]["upkeep"],
            before["rates"][BASIS]["upkeep"] if before else {},
        ),
        quantities=civil,
        site_count=facility["sites"],
        work_sites=len(set(new)),
        existing_sites=len(existing & set(new)),
        stations=stations,
        fleet=more("fleet"),
        cars=more("cars"),
        components=counts,
        hall_m2=more("vehicle_floor_m2"),
        new_bays=more("assembly_bays"),
        workshop_m2=more("workshop_m2"),
        depot_m2=more("depot_m2"),
        maintenance_bays=more("maintenance_bays"),
        approaches=more("approaches"),
        approach_m=more("approach_length_m"),
        depots=more("depots"),
        control_centres=more("centres"),
        sidings_m=more("storage_m"),
        turnouts=more("turnouts"),
        direct_m=direct_m,
        components_usd=breakdown,
        packages=packages,
        factory_m=factory_m,
        control_m=control_m,
        depot_m=depot_m,
        recovery_m=workshop["recovery"] / MILLION,
        per_car_usd=components["vehicles"] * MILLION / more("cars"),
        per_platform_usd=components["stations_access"]
        * MILLION
        / stations["platforms"],
        pack_kwh=more("cars") * BAT["per_car_kwh"],
        pack_usd_kwh=(vehicles["thermal_and_fire"] + vehicles["traction_pack"])
        / (more("cars") * BAT["per_car_kwh"]),
        hall_usd_m2=workshop["hall"] / more("vehicle_floor_m2"),
        workshop_usd_m2=depots["workshops"] / more("workshop_m2"),
        pv_kw=pv_kw,
        energy_usd_m=energy,
        material_rates=dict(
            steel_iqd_t=kg["reinforcing_steel_iqd_t"],
            cement_iqd_t=kg["resistant_cement_iqd_t"],
        ),
        freight_and_duty_allowance_m=duty,
        contingency_m=contingency,
        extra_yard_m=bill["extra_yard"],
        price_room_m=room,
        installed_m=facility["base"],
        financed_m=facility["total"],
        installed_per_km=facility["base"] / facility["km"],
        funded_per_km=facility["total"] / facility["km"],
        max_installed_per_km=(room + facility["base"]) / facility["km"],
        route_km=facility["km"],
        bank_rate=facility["bank_rate"],
        four_scope_increase=room
        / fsum(components[key] * factor(key, bill) for key in components),
        full_draw_quarter_m=(
            facility["buyer"] * P_EXPORT + facility["bank"] * facility["bank_rate"]
        )
        / 4,
    )


def comparison(package):
    """Use the rates once. Permit estimates and market averages inform questions only."""
    ev = SOURCES
    factory_rate = ev["factory_thousand_iqd"] * 1000 / ev["factory_m2"]
    workshop_rate = ev["workshop_thousand_iqd"] * 1000 / ev["workshop_m2"]
    hall = package["hall_m2"] * (factory_rate / FX - package["hall_usd_m2"]) / MILLION
    shed = (
        package["workshop_m2"]
        * (workshop_rate / FX - package["workshop_usd_m2"])
        / MILLION
    )
    # Apply the same marginal rail-wide allowances as the current build,
    # leaving the size, defence of origin, bank terms and working cash alone.
    factor = 1 + K["design"] + K["test"]
    goods = factor + K["logistics_and_duty_on_equipment"]
    risk = 1 + K["contingency"]
    increase = (hall * goods + shed * factor) * risk
    return dict(
        factory_permit_iqd_m2=factory_rate,
        workshop_permit_iqd_m2=workshop_rate,
        completed_iqd_m2=ev["completed_thousand_iqd"] * 1000 / ev["completed_m2"],
        hall_difference_m=hall,
        workshop_difference_m=shed,
        building_allowance_change_m=increase,
        remaining_room_m=package["price_room_m"] - increase,
        pv_allowance_usd_kw=package["energy_usd_m"]["pv"] * MILLION / package["pv_kw"],
        pv_with_shared_allowances_usd_kw=package["energy_usd_m"]["pv"]
        * MILLION
        / package["pv_kw"]
        * goods
        * risk,
        local_hall_iqd_m2=package["hall_usd_m2"] * FX,
        local_workshop_iqd_m2=package["workshop_usd_m2"] * FX,
    )


def station_fit(order, package):
    """A quantity check on a wider shared cap, not a support design or award."""
    from .construction import beams
    from .girder_delivery import handling_stock, SPAN, MATERIALS
    from .local_cost import SITE

    geometry = factory.SYSTEM["station_geometry"]
    # Reuse this order's shared support envelope on the longest section.
    n = (
        max(
            r["budget_girders"]
            for r in order["programme"]
            if r["stage"] == package["stage"]
        )
        // 2
    )
    cap = handling_stock(n)["support"]
    space = geometry["straight_track_centre_spacing_m"]
    extra = space - beams.PITCH_M
    platform = geometry["platform_clear_length_m"]
    if extra <= 0 or not isclose(
        space,
        geometry["island_width_m"] + 2 * geometry["straight_platform_edge_offset_m"],
    ):
        raise ValueError("Reassess the station trial for this track pitch")
    positions = (ceil(platform / SPAN) - 1) * package["stations"]["elevated"]
    volume = positions * extra * cap["cap_along_track_m"] * cap["cap_depth_m"]
    steel = volume * SITE["station_rebar_t_per_m3"]
    return dict(
        template_m=platform,
        reservation_m=beams.PLATFORM_M,
        pitch_m=beams.PITCH_M,
        station_pitch_m=space,
        standard_cap_m=cap["cap_cross_track_m"],
        trial_cap_m=cap["cap_cross_track_m"] + extra,
        interior_positions=positions,
        extra_concrete_m3=volume,
        extra_steel_t=steel,
        extra_materials_m=(volume * MATERIALS["concrete"] + steel * MATERIALS["bar"])
        / MILLION,
        installed_price=None,
        accepted=False,
    )


@lru_cache(maxsize=1)
def panel_plant():
    """Carry over the nominal cell, never its historical order size."""
    spec = tomllib.loads(TABLES.read_text())
    res = {r["id"]: r for r in spec["resource"]}
    table, hook = (res["civil-panel-" + k] for k in ("table", "hook"))
    prices = tomllib.loads(RATES.read_text())["rates"]
    cells = prices["civil-panel-table"]
    hire = prices["civil-panel-hook"]
    if (cells["basis"], hire["basis"]) != (
        "units",
        "shift",
    ) or factory.SHARED_RATE != "low":
        raise ValueError("Check the panel enquiry basis")
    return dict(
        bank=table["minimum"],
        cycle_h=table["load"][0]["hours"],
        hook_h=hook["load"][0]["hours"] * hook["load"][0]["multiplier"],
        hours=spec["hours_per_day"] * spec["utilisation"],
        bank_usd=table["minimum"] * cells["usd"][0],
        hook_usd=hire["usd"][0],
    )


def station_batches(package, months, timing):
    """Size separate station fronts and panel cells for a contractor enquiry.

    Groups of platforms release together. Allocate elevated platforms to the
    first waves as a conservative demand on the tables. Count every platform
    before trimming openings. Tables cannot start before the pilot is ready.
    """
    ready, period = timing["factory_months"], timing["station_months"]
    finish = months - MANDATE["trial_months"]
    if period <= timing["station_fit_months"] or ready >= finish:
        raise ValueError("No panel production time")
    waves = floor((finish - ready) / period)
    if not waves:
        raise ValueError("No complete station wave before acceptance")
    stations = package["stations"]
    teams = ceil(stations["platforms"] / waves)
    upper = stations["elevated"]
    if upper <= 0:
        raise ValueError("No raised platform in this order")
    panels, remainder = divmod(stations["panels_before_opening_trim"], upper)
    if remainder:
        raise ValueError("Unmatched station panels")
    cell = panel_plant()
    max_tables = slow_tables = hooks = shifts = total = 0
    previous = 0
    plans = []
    for w in range(waves):
        begin = ready + w * period
        # Require panels before the last months of fit-out, stairs, lifts and doors.
        due = begin + period - timing["station_fit_months"]
        count = min(teams, stations["platforms"] - w * teams)
        if count <= 0:
            break
        high = min(upper, count)
        upper -= high
        demand = high * panels
        total += demand
        productive = floor((due - ready) / 12 * LAND["workdays"] * LAND["utilisation"])
        if productive <= previous:
            raise ValueError("Station production window")
        per = productive - previous

        def tables(cycle):
            turns = floor(24 * per / cycle)
            if not turns:
                raise ValueError("Panel mould cycle")
            return cell["bank"] * ceil(demand / (cell["bank"] * turns))

        # Tables may cast the next batch after this deadline. Book a separate hook.
        booking = ceil(demand * cell["hook_h"] / cell["hours"])
        shifts += booking
        max_tables = max(max_tables, tables(cell["cycle_h"]))
        slow_tables = max(slow_tables, tables(cell["cycle_h"] * 2))
        hooks = max(hooks, ceil(booking / per))
        previous = productive
        plans.append(
            dict(
                batch=w + 1,
                begin=begin,
                panels_due=due,
                finish=begin + period,
                platforms=count,
                elevated=high,
                panels=demand,
                available_days=per,
                tables=tables(cell["cycle_h"]),
                hook_shifts=booking,
            )
        )
    if total != stations["panels_before_opening_trim"] or upper:
        raise ValueError("Missing station manufacturing slot")
    included = package["components_usd"]["stations_access"]["island_and_supports"]
    booked = total * LOCAL["station"]["panel_cast_lift"]
    enquiry = (
        cell["bank_usd"] * (max_tables // cell["bank"]) + shifts * cell["hook_usd"]
    )
    if booked > included:
        raise ValueError("Panel handling counted twice")
    return dict(
        waves=plans,
        teams=teams,
        tables=max_tables,
        slower_tables=slow_tables,
        hooks=hooks,
        hook_shifts=shifts,
        cell=cell,
        included_panel_handling_m=booked / MILLION,
        table_and_yard_hook_m=enquiry / MILLION,
        handling_margin_m=(booked - enquiry) / MILLION,
        first_platform_month=plans[0]["finish"],
        last_platform_month=plans[-1]["finish"],
    )


def inspection_queue(tools, cars, bays):
    """Release complete cars to end checks, then complete trains to set tests.

    Workdays are cumulative productive shifts including utilisation. Release
    one car out of each active bay per full cycle. Retain the assembly cycle,
    then queue each test on the next lane, including the last partial wave.
    """
    width = factory.CAR["cars_per_train"]
    sets, rest = divmod(cars, width)
    if rest or not sets:
        raise ValueError("No full formation")

    def station(name, units):
        (cfg,) = (t for t in tools if t["resource"] == name)
        return (
            [cfg["setup_h"] / cfg["per_shift"]] * cfg["required"],
            cfg["hours"] / units / cfg["per_shift"],
        )

    def run(queue, duration, start):
        finish = max(start, queue[0]) + duration
        heapreplace(queue, finish)
        return finish

    end, car_time = station("vehicle-end-test", cars)
    final, train_time = station("vehicle-set-test", sets)
    cycle = LAND["assembly_days_per_car"] / LAND["utilisation"]
    departures = []
    for n in range(sets):
        done = max(
            run(end, car_time, (1 + k // bays) * cycle)
            for k in range(n * width, (n + 1) * width)
        )
        departures.append(run(final, train_time, done))
    return dict(
        first_set_day=departures[0],
        last_set_day=max(departures),
        last_bay_day=ceil(cars / bays) * cycle,
        last_end_check=max(end),
        per_car_days=car_time,
        per_train_days=train_time,
    )


def production_window(package, order, prior):
    """Book the first shop and the incremental build as two successive lots.

    Check discrete car completion and lane utilisation, including setup. The
    later order can borrow existing resources only after the first lot ends.
    Hours measure capacity, not proof of a valid car-by-car routing.
    """
    now = order["delivery"]["vehicle"]
    old = prior["delivery"]["vehicle"] if prior else {}
    n = package["cars"]
    days = now["production_years"] * LAND["workdays"]
    per_bay = floor(days * LAND["utilisation"] / LAND["assembly_days_per_car"])
    if per_bay < 1:
        raise ValueError("Cannot complete a car")
    needed = ceil(n / per_bay)
    # The retained floor-area estimate can buy too few bays for the last
    # partial wave. Run only the purchased bays and carry all late work into
    # the comparison calendar. The live factory is sized in industrial.py.
    booked = min(needed, now["assembly_bays"])
    if booked < 1:
        raise ValueError("No assembly bays")
    plant = {r["id"]: r for r in factory.article()[0]["resources"]}
    tools = []
    prices = factory.article()[2]["rates"]
    for name, book in now["fitout_bookings"].items():
        installed = now["fitout_lanes"][name]
        extra = installed - old.get("fitout_lanes", {}).get(name, 0)
        shift = plant[name]["usable_hours_per_day"]
        previous = old.get("fitout_bookings", {}).get(name, {})
        hours = book["hours"] - previous.get("hours", 0)
        setup = book["setup"] / installed
        # The price difference assumes existing kit stays set up and any
        # partly used hire shifts carry to the next order. Screen throughput
        # with setup repeated even if this credit is subsequently refused.
        count = ceil(hours / (days * shift - setup))
        if count > installed or count <= 0 or extra < 0:
            raise ValueError("Insufficient finishing equipment " + name)
        credited = book["setup"] - previous.get("setup", 0)
        renewed = max(0, count - extra) * setup
        if not isclose(credited, extra * setup):
            raise ValueError("Tool setup changed")
        charged = book["shifts"] - previous.get("shifts", 0)
        independent = ceil((hours + credited) / shift)
        repeated = ceil((hours + credited + renewed) / shift)
        rate = prices[name]
        exposure = (
            rate["usd"][0]
            * {"units": 0, "hours": renewed, "shift": repeated - charged}[rate["basis"]]
        )
        tools.append(
            dict(
                resource=name,
                installed=installed,
                incremental=extra,
                required=count,
                reused=max(count - extra, 0),
                hours=hours,
                per_shift=shift,
                setup_h=setup,
                setup_in_price_h=credited,
                repeat_setup_h=renewed,
                charged_shift_change=charged,
                separate_shifts=independent,
                repeat_shifts=repeated,
                repeat_hire_difference_usd=exposure,
                workdays=ceil((hours / count + setup) / shift),
                incremental_only_days=(
                    ceil((hours / extra + setup) / shift) if extra else None
                ),
            )
        )
    queue = inspection_queue(tools, n, booked)
    extra_days = max(0, ceil(queue["last_set_day"] - days))
    direct = now["direct_hours"] - old.get("direct_hours", 0)
    return dict(
        cars=n,
        annual_cars=n / now["production_years"],
        tools=tools,
        days=days,
        months=now["production_years"] * 12,
        routing=queue,
        extra_days=extra_days,
        release_months=now["production_years"] * 12
        + extra_days * 12 / LAND["workdays"],
        repeated_setup_h=fsum(t["repeat_setup_h"] for t in tools),
        extra_hire_usd=fsum(t["repeat_hire_difference_usd"] for t in tools),
        per_bay=per_bay,
        needed_bays=needed,
        booked_bays=booked,
        shortfall_bays=needed - booked,
        reuse_bays=max(0, booked - package["new_bays"]),
        direct_hours=direct,
        final_checks=n * factory.V["final_test_hours"],
        incremental_capacity=package["new_bays"] * per_bay,
        planned_bays=now["assembly_bays"],
        booked_frame_shifts=now["shift_days_with_tail"],
        available_frame_shifts=now["available_shift_days"],
    )


def track_plan(line, first, last, target, timing):
    """Bound the crews for rolling handover in ten lots per line.

    Test only the measured length and the assumed handover. Use complete
    shifts. Split the labour over lots without rounding the bill up ten times.
    A last lot cannot be taken into possession until the last deck releases.
    """
    count = timing["track_lots"]
    shifts = ceil(
        line["double_track_km"] * 1000 / PARAMETERS["rail_track_m_per_shift"][0]
    )
    if not 1 <= count <= shifts or last < first or timing["track_shifts_year"] <= 0:
        raise ValueError("Check the track possessions")
    lots = []
    for j in range(count):
        length = line["double_track_km"] * 1000
        per_shift = PARAMETERS["rail_track_m_per_shift"][0]
        # Keep the billed line shifts. Cut lots at whole shifts and release
        # the last part-shift only on full deck handover.
        before = (j * shifts // count) * per_shift
        installed = min(((j + 1) * shifts // count) * per_shift, length)
        take = first + (last - first) * (installed / length)
        days = ceil((installed - before) / per_shift)
        lots.append(dict(release=take, shifts=days, track_m=installed - before))
    if (
        not isclose(fsum(t["track_m"] for t in lots), length)
        or sum(t["shifts"] for t in lots) != shifts
    ):
        raise ValueError("Lost a track shift")
    # Additional lanes have no effect once a single workday clears each lot.
    for lanes in range(1, 1 + max(row["shifts"] for row in lots)):
        done = first
        for lot in lots:
            begin = max(lot["release"], done)
            done = (
                begin + ceil(lot["shifts"] / lanes) * 12 / timing["track_shifts_year"]
            )
            lot.update(start=begin, end=done)
        if done + timing["tie_in_months"] <= target:
            break
    return dict(
        line=line["line"],
        shifts=shifts,
        lanes=lanes,
        lots=lots,
        equal_lot_shifts=count * ceil(length / count / per_shift),
        single_possession_margin=target
        - timing["tie_in_months"]
        - last
        - ceil(shifts / lanes) * 12 / timing["track_shifts_year"],
        start=lots[0]["start"],
        end=done,
        connected=done + timing["tie_in_months"],
        margin=target - done - timing["tie_in_months"],
    )


def calendar(orders, packages, case, timing=TIMING):
    """Compare equivalent scopes. No award or claim of a certified critical path."""
    if (
        timing["factory_months"] + timing["vehicle_proof_months"]
        != 12 * LAND["non_production_years"]
        or not timing["site_months"] < timing["factory_months"] < timing["depot_months"]
        or min(timing.values()) <= 0
    ):
        raise ValueError("Check mobilisation, production and test allowances")
    lanes = Counter()
    factory_free = 0
    prev = None
    result = []
    if not len(orders) == len(case["facilities"]) == len(packages):
        raise ValueError("Wrong number of financed orders")
    for index, (order, package, facility) in enumerate(
        zip(orders, packages, case["facilities"]), 1
    ):
        if (
            facility["order"] != order["assembly"]
            or package["assembly"] != order["assembly"]
            or index != package["stage"]
        ):
            raise ValueError("Schedule and financing refer to different orders")
        start = facility["start"] * 3
        end = facility["opening"] * 3
        duration = end - start
        site = start + timing["site_months"]
        trials = end - MANDATE["trial_months"]
        jobs = []
        for row in order["programme"]:
            if row["stage"] != index:
                continue
            lane = (
                "road" if row["method"].startswith("road_") else "pair",
                row["crew"],
            )
            begin = max(site, lanes[lane])
            finish = begin + (row["finish_day"] - row["begin_day"]) / MONTH
            if finish <= begin:
                raise ValueError("Impossible deck handover")
            lanes[lane] = finish
            jobs.append(
                dict(
                    section=row["section"],
                    line=row["line"],
                    mode=row["method"],
                    crew=row["crew"],
                    start=begin,
                    end=finish,
                    held=row["held_bays"],
                )
            )
        last = max(jobs, key=lambda j: j["end"])
        if sum(j["held"] for j in jobs) != package["quantities"]["held_bays"]:
            raise ValueError("Lost a deck restriction")
        tracks = []
        for line in order["delivery"]["quantities"]["route_register"]:
            if prev and line["line"] in prev["codes"]:
                continue
            dates = [row for row in jobs if row["line"] == line["line"]]
            tracks.append(
                track_plan(
                    line,
                    min(row["start"] for row in dates),
                    max(row["end"] for row in dates),
                    trials,
                    timing,
                )
            )
        shifts = order["delivery"]["support_and_track"]["permanent_track_shifts"] - (
            prev["delivery"]["support_and_track"]["permanent_track_shifts"]
            if prev
            else 0
        )
        if shifts != sum(t["shifts"] for t in tracks):
            raise ValueError("Reconcile double track shifts")
        series = package["manufacture"]
        stations = station_batches(package, duration, timing)
        hall = start + timing["factory_months"]
        depot = start + timing["depot_months"]
        pilot = hall + timing["ramp_months"]
        if pilot >= depot:
            raise ValueError("Check the early depot and prototype sequence")
        acceptance = pilot + timing["prototype_checks_months"]
        begin = max(acceptance, factory_free)
        factory_free = begin + series["release_months"]
        starter_sets = ceil(package["fleet"] * max(depot - begin, 0) / series["months"])
        if starter_sets > package["fleet"]:
            raise ValueError("Depot handover after production")
        handoff = {
            "train proof": factory_free + timing["vehicle_proof_months"],
            "depots": depot,
            "stations": start + stations["last_platform_month"],
            "track and controls": max(t["connected"] for t in tracks),
        }
        ready = max(handoff.values())
        slack = trials - ready
        # One illustrative service pickup per concurrent station front, track
        # crew, active production yard, depot and assembly campus. No count of
        # hired beam transport or rail rescue vehicles in this enquiry.
        gangs = sum(t["lanes"] for t in tracks)
        vehicles = (
            stations["teams"]
            + gangs
            + order["yards"]
            - (prev["yards"] if prev else 0)
            + package["depots"]
            + int(index == 1)
        )
        result.append(
            dict(
                stage=index,
                duration=duration,
                start=start,
                site=site,
                end=end,
                year_first_fare=end // 12 + 1,
                opening_quarter=facility["opening"] + 1,
                jobs=jobs,
                deck=last["end"],
                critical=last["section"],
                no_lead_lower_bound=last["end"] - site + MANDATE["trial_months"],
                tracks=tracks,
                shifts=shifts,
                gangs=gangs,
                earliest_track=min(t["start"] for t in tracks),
                last_track=max(t["end"] for t in tracks),
                track_margin=min(t["margin"] for t in tracks),
                hall=hall,
                starter_depot=pilot,
                full_depot=depot,
                starter_sets=starter_sets,
                prototype_gate=acceptance,
                series_start=begin,
                assembly_window_end=begin + series["months"],
                series_end=factory_free,
                equal_lot_shifts=sum(t["equal_lot_shifts"] for t in tracks),
                single_possession_margin=min(
                    t["single_possession_margin"] for t in tracks
                ),
                stations=stations,
                handover=handoff,
                governing=max(handoff, key=handoff.get),
                ready=ready,
                trial_start=trials,
                margin=slack,
                calendar_fits=slack >= 0,
                site_pickups=vehicles,
                field_vehicle_test_m=vehicles * SOURCES["pickup_iqd"] / FX / MILLION,
                quoted_acceleration_cost_m=None,
                construction_release=False,
            )
        )
        prev = order
    return result


def enquiries(package, facility):
    """Independent checks on embedded amounts. Never total them as a surcharge."""
    team = CONFIG["enquiry"]
    day = fsum(n * SOURCES["wage_" + k] for k, n in team.items())
    days = ceil(TIMING["station_months"] * LAND["workdays"] / 12)
    labour = package["resources"]["operating"]
    pay = labour["staff_pay_m"] * MANDATE["trial_months"] / 12
    bill = package["build_m"]
    more = package["financed_m"] - package["installed_m"]
    financing = {
        k: facility[k]
        for k in (
            "fee",
            "premium",
            "interest",
            "bridge_interest",
            "undrawn_fee",
            "working",
            "debt_reserve",
            "seed",
        )
    }
    if not isclose(fsum(financing.values()), more):
        raise ValueError("Review funded cost")
    return dict(
        crew_size=sum(team.values()),
        day_iqd=day,
        day_usd=day / FX,
        days_per_front=days,
        one_front_m=day * days / FX / MILLION,
        stations_m=day * days * package["stations"]["platforms"] / FX / MILLION,
        trial_pay_m=pay,
        testing_if_included_m=bill["testing"] - pay,
        funding_cost_m=more,
        financing_m=financing,
    )


def review(plan):
    orders = plan["order"]
    cases = plan["cases"]
    packages = []
    previous = None
    for order, facility in zip(orders, plan["full"]["facilities"], strict=True):
        p = priced_packages(order, previous, facility)
        p.update(
            resources=stage_resources.included(order, previous, p, SOURCES),
            manufacture=production_window(p, order, previous),
            geometry=station_fit(order, p),
            market=comparison(p),
        )
        p["enquiry"] = enquiries(p, facility)
        p["verification"] = cost_check.verify(order, previous, p, SOURCES)
        packages.append(p)
        previous = order
    dates = {
        key: calendar(orders, packages, cases[key])
        for key in ("two closes", "earlier resized loans", "second delayed")
    }
    timed = {}
    for key in (
        "two closes",
        "earlier fixed loans",
        "earlier resized loans",
        "second delayed",
        "build inflation",
        "earlier escalation",
    ):
        c = cases[key]
        timed[key] = dict(
            lead_irr=c["terms"]["lead_irr"],
            cover=min(t["stress_cover"] for t in c["facilities"]),
            annual_equity_first_m=c["annual"][0]["equity"],
            annual_equity_second_m=c["annual"][1]["equity"],
            final_renewal_m=c["annual"][-1]["renewal_bill"],
            orders=[
                {
                    k: f[k]
                    for k in (
                        "stage",
                        "start",
                        "opening",
                        "buyer",
                        "bank",
                        "total",
                        "interest",
                        "equity",
                        "gap",
                    )
                }
                for f in c["facilities"]
            ],
        )
    bundle = dict(
        guidance=CONFIG,
        source_orders=[p["assembly"] for p in packages],
        packages=packages,
        calendars=dates,
        cash=timed,
        fx_iqd_usd=FX,
        accepted=False,
        physical_release=False,
        contractor_bids=False,
    )
    return dict(bundle, review_id=identity(bundle))


def publish(folder, plan):
    from .delivery_reader import write

    book = review(plan)
    (folder / "delivery.json").write_text(
        json.dumps(book, allow_nan=False, indent=2, sort_keys=True) + "\n"
    )
    # Each row of the CSV is either a parent or a traced subline. Totalling
    # only depth zero reproduces the requirement through opening.
    rows = []
    hours = []
    for p in book["packages"]:
        r = p["resources"]

        def append(parent, amounts, depth=0, scale=1):
            for component, v in amounts.items():
                rows.append(
                    dict(
                        stage=p["stage"],
                        order=p["assembly"],
                        depth=depth,
                        package=parent,
                        item=component,
                        amount_usd=round(v * scale, 4),
                    )
                )

        append("installed", p["build_m"], scale=MILLION)
        append("through opening", p["enquiry"]["financing_m"], scale=MILLION)
        for parent, parts in p["components_usd"].items():
            append(parent, parts, 1)
        append("elevated_civil", r["decks_usd"], 1)
        append("track_walkways", r["track_usd"], 1)
        for k in ("frame_tools", "finishing_tools"):
            append(
                "tooling_recovery." + ("assembly_kit" if k == "finishing_tools" else k),
                {k: r["works_usd"][k]},
                2,
            )
        for name, parts in {
            "frame_work": (
                "frame_hire",
                "frame_wages",
                "frame_consumables",
                "frame_quote_rounding",
            ),
            "assembly": ("finishing_hire", "finishing_wages"),
            "trial_checks": ("test_wages",),
        }.items():
            append("vehicles." + name, {k: r["works_usd"][k] for k in parts}, 2)
        for source, group in [
            ("construction and production", r["hours"]),
            (
                "embedded in track supply",
                {k: r["track"][k] for k in ("rail_hours", "fastener_hours")},
            ),
            (
                "annual operations",
                {k: r["operating"][k] for k in ("car_hours", "station_hours")},
            ),
        ]:
            for k, v in group.items():
                hours.append(
                    dict(
                        stage=p["stage"],
                        order=p["assembly"],
                        scope=source,
                        activity=k,
                        person_hours=round(v, 3),
                    )
                )
    write_csv(folder / "package-costs.csv", rows)
    write_csv(folder / "labour.csv", hours)
    write_csv(
        folder / "milestones.csv",
        [
            dict(
                case=key,
                **{k: v for k, v in c.items() if not isinstance(v, (list, dict))},
                station_teams=c["stations"]["teams"],
                panel_tables=c["stations"]["tables"],
                **{k.replace(" ", "_"): v for k, v in c["handover"].items()},
            )
            for key, pair in book["calendars"].items()
            for c in pair
        ],
    )
    from . import quote_check

    quote_check.write(folder, book)
    write(folder, book)
    return book
