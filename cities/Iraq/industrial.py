"""Size a production campus before pricing an Iraqi commercial train order.

The plant target is additional capacity. Only vehicles actually ordered incur
materials, production labour and energy. All areas are planning envelopes.
"""

import heapq
import tomllib
from collections import Counter
from functools import lru_cache
from math import ceil, floor, fsum, isclose, sqrt, isfinite
from pathlib import Path

from . import factory as f
from .factory import BASIS, CAR, LAND, FX, V

SPEC = Path(__file__).with_name("industrial.toml")
T = tomllib.loads(SPEC.read_text())
WIDTH = CAR["cars_per_train"]
END = "vehicle-end-test"
ROAD = "vehicle-set-test"
CRANE = "vehicle-shop-crane"
REPAIR = "vehicle-repair"
BILL = "factory_completion"
M = 1e6


@lru_cache(maxsize=360)
def frame_route(n):
    """Re-use the controlled cut, jig, inspection and subcontract operations."""
    shop, cam, rates, tubes, *_ = f.article()
    result = f.RAPID.quote(shop, rates, cam, tubes, n, "shared_cnc")
    if result["machine_counts"] != f.frames(n)["machines"]:
        raise ValueError("Frame lane revision")
    return result["operations"]


def frame_calloff(lots, slots):
    """Schedule cut-to-coating backwards from need dates, preserving job order.

    Lots have independent lanes. Interleave releases in proportion to lot size
    so a small last lot does not have to perform at a 360-car lot's rate.
    Reverse FIFO over individual jobs. Each cell has to finish setup before
    its first assigned operation. Time is in days of two productive shifts.
    """
    dates = sorted(
        ((k + 0.5) / lot["cars"], i)
        for i, lot in enumerate(lots)
        for k in range(lot["cars"])
    )
    per_day = f.RAPID.SHIFT_HOURS * f.RAPID.AVAILABILITY * V["shifts"]
    early = []
    for i, lot in enumerate(lots):
        ops = frame_route(lot["cars"])
        cells = {x["key"]: [-float("inf")] * x["cells"] for x in ops}
        jobs = [
            day - T["frame_buffer_days"]
            for day, (_, j) in zip(slots, dates, strict=True)
            if j == i
        ]
        for deadline in reversed(jobs):
            latest = {}
            for op in reversed(ops):
                k = op["key"]
                until = min(latest.get(k, deadline), -cells[k][0])
                start = until - op["h"] / per_day
                heapq.heapreplace(cells[k], -start)
                for parent in op["predecessors"]:
                    latest[parent] = min(start, latest.get(parent, deadline))
        early.extend(-max(cells[op["key"]]) - op["setup"] / per_day for op in ops)
    return min(early)


def queue(slots, lanes, losses, bookings, plant):
    """Simulate individual car tests and complete six-car static releases."""
    tests = {}
    for name in (END, ROAD):
        count = lanes[name] - losses[name]
        if count < 1:
            raise ValueError("No inspection capacity after outage")
        tests[name] = [0.0] * count

    def book(k, arrival, units):
        line = tests[k]
        last = (
            max(line[0], arrival)
            + bookings[k]["hours"] / units / plant[k]["usable_hours_per_day"]
        )
        heapq.heapreplace(line, last)
        return last

    days = LAND["assembly_days_per_car"] / LAND["utilisation"]
    finish = []
    for start in range(0, len(slots), WIDTH):
        ready = max(
            book(END, release + days, len(slots))
            for release in slots[start : start + WIDTH]
        )
        finish.append(book(ROAD, ready, len(slots) // WIDTH))
    return finish


def flow(shop, control, enhanced, *, actual=None):
    """Run a paced assembly line with two shifts upstream and independent tests.

    Fit-out cells have one productive shift per workday. Book their workload
    by rate with a further occupancy limit and test the actual inspection
    queues. Internal fit-out sequences remain subject to a production trial.
    """
    n = shop["cars"]
    days = control["days"]
    loss = Counter()
    loss[END] = control["lost_lanes"]
    if enhanced:
        loss[ROAD] = T["spare_test_roads"]
        loss[CRANE] = 1
        loss[REPAIR] = 1
    first = T["days_first_bay"]
    guard = T["days_handover"]
    cycle = LAND["assembly_days_per_car"] / LAND["utilisation"]
    # Allow time beyond the last bay for car and formation integration.
    budget = days - first - guard - cycle - 4
    if budget <= 0 or WIDTH < 1 or n % WIDTH:
        raise ValueError("No viable production window")
    maximum_pitch = budget / n
    stations = {x["id"]: x for x in f.article()[0]["resources"]}
    loads = shop["fitout_bookings"]
    lanes = {}
    needs = []
    equipment = 0.0
    cont_hire = 0.0
    actual = actual or shop
    original = shop["fitout_lanes"]
    rates = f.article()[2]["rates"]
    bays = max(
        control["assembly_bays"], ceil(cycle / maximum_pitch) + control["lost_bays"]
    )
    pitch = cycle / (bays - control["lost_bays"])
    for k, b in loads.items():
        daily = stations[k]["usable_hours_per_day"]
        effort = b["hours"] / n
        if k == REPAIR:
            effort = max(effort, T["repair_h_per_car"])
        setup = b["setup"] / original[k]
        fraction = T["normal_lot_share"] if k not in (END, ROAD) else 1.0
        if setup > first * daily:
            raise ValueError("Prepare earlier " + k)
        pace = effort / (daily * fraction)
        needed = ceil(pace / maximum_pitch)
        count = lanes[k] = max(original[k], needed + loss[k])
        pitch = max(pitch, pace / (count - loss[k]))
        price = rates[k]["usd"][0]
        owns = rates[k]["basis"] == "units"
        delta = count - original[k]
        equipment += price * delta if owns else 0
        # Credit the hours or pooled shifts paid on the purchased fleet,
        # which may have fewer lanes than the throughput target. Only
        # designated hired backup resources receive standby shifts.
        funded = actual["fitout_bookings"][k]
        if not isclose(funded["setup"], setup * actual["fitout_lanes"][k]):
            raise ValueError("Inconsistent setup hours")
        extra_setup = max(0, setup * count - funded["setup"])
        standby = loss[k] * T["standby_shifts"] if k in (CRANE, ROAD) else 0
        hire = 0
        if not owns:
            if rates[k]["basis"] == "shift":
                added = (
                    ceil((funded["hours"] + setup * count) / daily) - funded["shifts"]
                )
                hire = price * (max(0, added) + standby)
            elif rates[k]["basis"] == "hours":
                hire = price * (extra_setup + standby * daily)
            else:
                raise ValueError("Unknown hire unit")
            cont_hire += hire
        needs.append(
            dict(
                resource=k,
                initial=original[k],
                ordered=count,
                unavailable=loss[k],
                extra=count - original[k],
                unit=rates[k]["basis"],
                per_day_h=daily,
                setup_h=setup,
                funded_setup_h=funded["setup"],
                extra_setup_h=extra_setup,
                standby_shifts=standby,
                additional_hire_usd=hire,
                productive_h=effort * n,
                max_share=fraction,
                additional_kit_usd=price * delta if owns else 0.0,
            )
        )
    if pitch > maximum_pitch + 1e-9:
        raise ValueError("Production pitch infeasible")

    # Keep a uniform feed to avoid storing hundreds of completed frames.
    # A small residual lot can govern the high-throughput pitch.
    def release(gap):
        z = [first + i * gap for i in range(n)]
        return z, frame_calloff(shop["frame_orders"], z)

    starts, margin = release(pitch)
    if margin < 0:
        starts, margin = release(maximum_pitch)
        pitch = maximum_pitch
    finish = queue(starts, lanes, loss, loads, stations)
    for k in needs:
        k["utilisation"] = (
            k["productive_h"]
            / n
            / pitch
            / k["per_day_h"]
            / (k["ordered"] - k["unavailable"])
        )
        if k["utilisation"] > k["max_share"] + 1e-8:
            raise ValueError("Inadequate production lane")
    return dict(
        assembly_bays=bays,
        fitout_lanes=lanes,
        lanes=needs,
        added_kit_usd=equipment,
        hire_reserve_usd=cont_hire,
        preparation_days=first,
        first_frame_day=margin,
        slot_interval_days=pitch,
        cars_day=1 / pitch,
        first_set_day=finish[0],
        set_days=finish,
        final_day=max(finish),
        reserve_days=days - max(finish),
        tested_resources=len(needs),
        passes_queue=bool(margin >= 0 and max(finish) + guard <= days),
        lost_test_roads=loss[ROAD],
        lost_bays=control["lost_bays"],
        lost_lanes=loss[END],
        shift_load_limit=T["normal_lot_share"],
    )


def campus(shop, schedule, order_cars, enhanced):
    """Net blocks, service corridors, open apron and separate non-revenue track."""
    z = T["space"]
    lanes = schedule["fitout_lanes"]
    beds = schedule["assembly_bays"]
    lots = shop["frame_orders"]
    frames = Counter()
    for batch in lots:
        frames.update(batch["machines"])
    # Staff to the faster slot rate, not average deliveries per calendar day.
    output = schedule["cars_day"]
    skills = (
        f.article()[4]["direct_assembly_labour"]["hours_per_car"]
        + V["final_test_hours"]
    )
    peak = ceil(output * skills / T["shift_hours"])
    extra = ceil(peak * T["support_share"])
    roster = ceil((peak + extra) / T["person_availability"])
    stores = ceil(z["stores_days"] * output)
    buffer = ceil(output * T["frame_buffer_days"]) + 1
    parts = sum(q for k, q in lanes.items() if k not in (END, ROAD, CRANE, REPAIR))
    occupied = ceil((peak + extra) / V["shifts"])
    areas = dict(
        frames=frames["body"] * z["body_bed"]
        + frames["bogies"] * z["bogie_bed"]
        + len(lots) * z["frame_prep_per_lot"],
        assembly=beds * z["fit_bay"],
        subassembly=parts * z["parts_lane"],
        integration=lanes[END] * z["end_test"]
        + lanes[ROAD] * z["set_test"]
        + lanes[REPAIR] * z["repair"],
        batteries=beds * z["battery_per_bay"] + stores * z["pack_store_per_car"],
        incoming=stores * z["kit_store_per_car"],
        frames_in_queue=buffer * z["frame_slot"],
        support=occupied * z["people_and_plant_per_shift"],
    )
    nominal = ceil(
        beds * f.CAP["assembly_bay_area_m2"] * f.CAP["factory_storage_area_factor"]
    )
    net = sum(areas.values())
    aisles = ceil(net * z["cross_aisles"])
    # Prove that bought material could wait while a vendor is delayed.
    delay = ceil(T["rollout_days"] * output)
    extra_area = ceil(
        (delay - stores)
        * (z["kit_store_per_car"] + z["pack_store_per_car"])
        * (1 + z["cross_aisles"])
    )
    demand = net + aisles + (extra_area if enhanced else 0)
    fraction = z["free_floor"] if enhanced else 0.0
    floor_m2 = max(nominal, ceil(demand / (1 - fraction) / 100) * 100)
    areas.update(cross_aisles=aisles, free_bays=floor_m2 - net - aisles)
    # Hold a separate strip. Do not count a storage siding as proving distance.
    main = ceil(floor_m2 / z["plot_coverage"])
    spare_plot = ceil(main * z["expansion_land"]) if enhanced else 0
    apron = ceil((main - floor_m2) * z["paved_open_share"])
    sidings = max(
        T["buffer_sets"], ceil(output * T["dispatch_days"] / WIDTH) + int(enhanced)
    )
    clear = f.CAP["depot_bay_length_m"]
    siding_area = sidings * clear * f.CAP["depot_bay_width_m"]
    if siding_area > apron:
        raise ValueError("Missing finished stock space")
    track = T["trial_track_m"] * T["trial_corridor_width_m"]
    moves = T["moves_per_car"] * output
    carriers = ceil(moves / T["moves_per_handler_day"]) + int(enhanced)
    if T["moves_per_handler_day"] * T["move_h"] > T["shift_hours"]:
        raise ValueError("Check carrier shifts")
    years = shop["production_years"]
    annual_aux = T["kwh_m2_year"] * floor_m2
    production = T["kwh_per_car"] * order_cars + years * annual_aux
    peak_kw = (T["kwh_per_car"] * output + annual_aux / LAND["workdays"]) / (
        T["load_factor"] * T["shift_hours"] * V["shifts"]
    )
    required_kw = peak_kw * (1 + (T["firm_margin"] if enhanced else 0))
    firm = ceil(required_kw / T["power_factor"] / T["supply_unit_kva"])
    blocks = firm + (T["supply_spare"] if enhanced else 0)
    after = (blocks - 1) * T["supply_unit_kva"] * T["power_factor"]
    backups = ceil(peak_kw * T["critical_share"] / T["emergency_kw_per_unit"])
    packs = ceil(output * T["battery_hours_car"] / T["shift_hours"]) + int(enhanced)
    # The installed site must meet the full schedule after a single unit loss.
    if enhanced and (
        after < required_kw
        or (carriers - 1) * T["moves_per_handler_day"] < moves
        or (packs - 1) * T["shift_hours"] < output * T["battery_hours_car"]
    ):
        raise ValueError("Insufficient reserve for manufacturing")
    return dict(
        areas=areas,
        floor_m2=floor_m2,
        plot_m2=main,
        apron_m2=apron,
        track_strip_m2=track,
        land_m2=main + track + spare_plot,
        additional_plot_m2=spare_plot,
        storage_cars=stores,
        frame_buffer=buffer,
        delayed_cars=delay,
        extra_storage_m2=extra_area,
        delay_fits=extra_area <= areas["free_bays"],
        storage_sets=sidings,
        storage_track_m=clear * sidings,
        direct_shifts_day=peak,
        support_shifts_day=extra,
        roster=roster,
        positions_per_shift=occupied,
        support_hours=order_cars
        * skills
        * T["support_share"]
        / T["person_availability"],
        body_jigs=frames["body"],
        bogie_jigs=frames["bogies"],
        crane_cells=frames["crane_handover"],
        suppliers_coat=frames["coating"],
        suppliers_cnc=frames["machining"],
        carriers=carriers,
        pack_docks=packs,
        peak_moves=moves,
        production_kwh=production,
        substation_blocks=blocks,
        installed_mva=blocks * T["supply_unit_kva"] / 1000,
        estimated_peak_kw=peak_kw,
        required_firm_kw=required_kw,
        post_loss_margin_kw=after - peak_kw,
        remaining_kw=after,
        power_after_loss=after >= peak_kw,
        shutdown_units=backups,
        shutdown_kw=backups * T["emergency_kw_per_unit"],
    )


def budget(s, shop, plan, c):
    from .delivery import SOURCES
    from . import local_cost as lc

    n = plan["assembly_bays"]
    extra = T["extra"]
    plant = shop["prices"][BASIS]["parts_usd"]["tooling_recovery"]
    carried = s["prices"][BASIS]["parts_usd"]["tooling_recovery"]
    items = []

    def add(k, q, unit, rate, scope, credit=0.0, repeat=False):
        price = rate * q
        if (
            not all(isfinite(x) and x >= 0 for x in (q, rate, price, credit))
            or price < credit - 1e-6
        ):
            raise ValueError("Negative or non-finite order for " + k)
        items.append(
            dict(
                item=k,
                scope=scope,
                quantity=q,
                unit=unit,
                usd_each=rate,
                usd=price,
                already_in_order_usd=credit,
                addition_usd=max(0.0, price - credit),
                renew=repeat,
            )
        )

    rate = (
        max(
            f.CAP["factory_building_iqd_per_m2"][0],
            SOURCES["factory_thousand_iqd"]
            * 1000
            / SOURCES["factory_m2"]
            * (1 + T["building_uplift_year"]),
            SOURCES["completed_thousand_iqd"]
            * 1000
            / SOURCES["completed_m2"]
            * (1 + T["building_uplift_year"]) ** 2,
        )
        / FX
    )
    add(
        "building",
        c["floor_m2"],
        "m²",
        rate,
        "Enclosed production, stores, ordinary services and access",
        carried["hall"],
    )
    add(
        "access",
        c["apron_m2"],
        "m²",
        f.CAP["depot_earthworks_iqd_per_m2"][0] / FX,
        "External circulation, receipts and dispatch apron",
    )
    for key in ("frame_tools", "assembly_kit", "article"):
        charge = max(carried[key], plant[key]) + (
            plan["added_kit_usd"] if key == "assembly_kit" else 0.0
        )
        add(
            key,
            1,
            "package",
            charge,
            "Plant for target series including additional lanes",
            carried[key],
        )
    add(
        "standby",
        1,
        "package",
        plan["hire_reserve_usd"],
        "Booked backup shifts and setup",
    )
    add(
        "trial_track",
        T["trial_track_m"],
        "track m",
        T["trial_track_usd_m"],
        "Dedicated ground test strip",
    )
    add(
        "trial_checks",
        1,
        "site",
        T["trial_instrumentation"],
        "Fixed track measurement and isolations",
    )
    add(
        "dispatch",
        c["storage_track_m"],
        "track m",
        T["trial_track_usd_m"],
        "Separate finished stock roads",
    )
    add(
        "points",
        c["storage_sets"] + plan["fitout_lanes"][ROAD] + 2,
        "turnout",
        f.LOCAL["yard"]["turnout"],
        "Factory leads, bypass and ladder",
    )
    add(
        "production_power",
        c["production_kwh"],
        "kWh",
        lc.TARIFF[f.SHARED_RATE]["delivered_usd_per_kwh"],
        "Build-period electricity including lighting",
    )
    add(
        "indirect",
        c["support_hours"],
        "h",
        T["support_usd_h"],
        "Store, logistics, calibration, tool and production staff",
    )
    a = c["areas"]
    qty = dict(
        air=a["frames"] + a["assembly"] + a["subassembly"] + a["integration"],
        protection=c["floor_m2"],
        high_voltage=c["substation_blocks"],
        emergency=c["shutdown_units"],
        battery=c["pack_docks"],
        handler=c["carriers"],
        racks=a["incoming"],
        forklift=ceil(n * T["forklifts_per_bay"]),
        qa=ceil(n / T["skills_block_bays"]),
        routes=ceil(n / T["runway_bays"]),
        roads=plan["fitout_lanes"][ROAD],
        repairs=plan["fitout_lanes"][REPAIR],
        welfare=len(shop["frame_orders"]),
        run_in=len(shop["frame_orders"]),
        perimeter=ceil(4 * sqrt(c["plot_m2"]) + 2 * T["trial_track_m"]),
    )
    if qty.keys() != extra.keys():
        raise ValueError("Omitted factory items")
    for k, v in qty.items():
        cost, unit, label = extra[k]
        add(k, v, unit, cost, label, repeat=k in ("handler", "forklift", "battery"))
    included = fsum(x["already_in_order_usd"] for x in items)
    direct = fsum(x["usd"] for x in items)
    working = fsum(
        x["addition_usd"]
        for x in items
        if x["item"] in ("production_power", "indirect", "standby", "run_in")
    )
    if not isclose(included, fsum(carried.values()) - carried["recovery"]):
        raise ValueError("Check factory scope")
    return dict(
        items=items,
        direct_m=direct / M,
        original_m=included / M,
        add_m=(direct - included) / M,
        building_rate=rate,
        fixed_add_m=(direct - included - working) / M,
        replace_m=fsum(x["usd"] for x in items if x["renew"]) / M,
    )


def completion(s, shop, control, enhanced):
    pattern = flow(shop, control, enhanced, actual=s)
    space = campus(shop, pattern, s["cars"], enhanced)
    cost = budget(s, shop, pattern, space)
    # The first required cars only. Check the actual smaller lot schedule
    # against exactly the frame-cell order bought for the capacity series.
    target = shop["fleet"]
    trial = dict(control, **pattern)
    trial.update(
        vehicle_floor_m2=space["floor_m2"],
        original_day=control["final_day"],
        original_bays=control["assembly_bays"],
        original_floor=control["vehicle_floor_m2"],
        order_day=pattern["set_days"][s["fleet"] - 1],
        capacity_sets=target,
    )
    return dict(
        revision=T["revision"], plan=trial, site=space, bill=cost, approved=False
    )
