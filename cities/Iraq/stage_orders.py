"""Matched stage orders for the same Baghdad geography and propulsion system."""

from functools import lru_cache
from math import ceil, floor, isclose
from .automation import roster
from cities.Baghdad.engineering.mechanical.civil import family_comparison as family
from .construction import CASES, CONTROL, price, E, YARD, DELIVERY
from .local_cost import upfront
from engineering.station_rail.common import identity
from .finance import P
from .first_cash import D, O
from .inputs import PROFILE, export_lines
from .local_cost import increased_service
from .stage_access import NETWORK, RULES, load, stages, smaller_scopes

M = RULES["mandate"]


def peak_plan(case, reach, interval):
    """Allocate one linked fare to the nearest line. Retain transfer workload.

    The section factor converts average passenger-km into a busiest section.
    This uses the published mobility model, with no tourism or growth assumed.
    """
    if interval <= 0 or 3600 % interval or interval > CONTROL["headway_s"]:
        raise ValueError("Invalid stages interval")
    peak = 3600 // interval
    floor_tph = int(3600 / CONTROL["headway_s"])
    periods = [
        peak,
        max(floor_tph, ceil(peak * D["shoulder_load"])),
        max(floor_tph, ceil(peak * D["quiet_load"])),
    ]
    hours = (
        D["peak_hours"]
        + D["shoulder_hours"] * D["shoulder_load"]
        + (18 - D["peak_hours"] - D["shoulder_hours"]) * D["quiet_load"]
    )
    usable = O["places"] * O["usage"] * O["availability"] * peak
    if reach["candidate"] != case["net"]["candidate_id"]:
        raise ValueError("Access from different lines")

    def passenger_test(k, line):
        walk = reach["lines"][k]
        homes = walk["near"] + O["outer_walk_weight"] * (walk["reached"] - walk["near"])
        journeys = homes * D["journeys"] * O["illustrative_capture"]
        paid = journeys * PROFILE["collection_fraction"]
        gaps = len(line["station_ids"]) - int(not line["loop"])
        fraction = max(1 / gaps, min(0.35, D["max_boarding_km"] / line["one_way_km"]))
        use = (
            journeys
            * PROFILE["boardings_per_linked_trip"]
            * fraction
            / (hours * (1 + D["reverse"]) * D["section"])
        )
        return dict(
            line=k,
            km=line["one_way_km"],
            calls=len(line["station_ids"]),
            walk_800=walk["near"],
            walk_1300=walk["reached"],
            boarding_km=line["one_way_km"] * fraction,
            paid=paid,
            peak=use,
            usable=usable,
            ratio=use / usable,
        )

    flows = [passenger_test(k, l) for k, l in case["net"]["lines"].items()]
    total = sum(x["paid"] for x in flows)
    busiest = max(flows, key=lambda x: x["ratio"])
    return dict(
        bands=periods,
        lines=flows,
        paid=total,
        busiest=busiest["line"],
        peak=busiest["peak"],
        usable=usable,
        capacity=floor(total / busiest["ratio"]),
    )


def calendar(system, ring):
    """A crew stays with its own girder order. Release new lines after financing.

    Each launcher pair has its own two terminal yards. A road team needs
    one offsite yard. The ordinary road teams finish the original lines
    before taking later work. M16 has a separate crew from its own close.
    """
    share = DELIVERY["road_teams"]
    groups = {"road_day": [0.0] * share, "rail_24h": [0.0] * DELIVERY["pairs"]}
    if ring:
        groups["road_day"].append(0.0)
    orders = system["elevated_orders"]
    records = []
    for stage in (1, 2):
        start = 0 if stage == 1 else 365 * M["interval_quarters"] / 4
        duration = (
            M["build_quarters"] / 4
            if stage == 1 or not ring
            else M["ring_build_quarters"] / 4
        )
        jobs = [r for r in orders if (r["line"] in NETWORK["first"]) == (stage == 1)]
        for job in sorted(jobs, key=lambda x: (-x["calendar_days"], x["section"])):
            mode = job["selected_planning_method"]
            lanes = groups["road_day" if mode.startswith("road_") else mode]
            indices = (
                ([share] if job["line"] == "M16" else range(share))
                if mode.startswith("road_")
                else range(len(lanes))
            )
            slot = min(indices, key=lambda i: lanes[i])
            before = max(start, lanes[slot])
            after = before + job["calendar_days"]
            lanes[slot] = after
            slack = start + 365 * duration - after - 365 * M["trial_months"] / 12
            if slack < 0:
                raise ValueError(("Adjust construction period", job["section"], slack))
            records.append(
                dict(
                    stage=stage,
                    section=job["section"],
                    line=job["line"],
                    method=mode,
                    crew=slot + 1,
                    release_day=start,
                    begin_day=before,
                    finish_day=after,
                    spare_days=slack,
                    budget_girders=job["budget_girders"],
                    straight_bays=job["straight_bays"],
                    special_bays=job["special_bays"],
                    reserved_bays=job["reserved_bays"],
                    held_bays=job["held_bays"],
                    bearings=job["bearings"],
                    supports=job["support_positions"],
                    mould_hours=job["mould_hours"],
                    assembly_extra_hours=job["assembly_extra_hours"],
                    booked_road_shifts=job["road_shift_bookings"],
                    haul_drivers_per_front_per_shift=job["haul_drivers_per_shift"],
                    haul_vehicles_per_front=job["haul_vehicles_per_front"],
                    held_pairs_on_road=job["holds_on_road"],
                    added_road_trips=job["added_road_trips"],
                    feed_requires_review=job["rail_feed_screen"] is not None,
                    delivery_release=job["delivery_release"],
                    inventory=job["bay_schedule_id"],
                )
            )
    if len(records) != len(orders):
        raise ValueError("Unscheduled construction")
    return records


def staffed_yards(programme, workforce, jobs, ring):
    """Use the actual two closes, including the separately purchased M16 yard.

    The general city evaluator prices shared road yards before the M16
    supplement. Keep that purchase count explicit when showing all crews.
    """
    rail = [j for j in jobs if j["method"].startswith("rail_")]
    road = [j for j in jobs if j["method"].startswith("road_")]
    if not road or not rail or len(road) + len(rail) != len(jobs):
        raise ValueError("Check staged yard allocation")
    boundaries = sorted({j[k] for j in jobs for k in ("begin_day", "finish_day")})
    loads = []
    for start, end in zip(boundaries, boundaries[1:]):
        active = [j for j in jobs if j["begin_day"] <= start < j["finish_day"]]
        teams = {(j["method"].startswith("rail_"), j["crew"]) for j in active}
        if len(teams) != len(active):
            raise ValueError("Overlapping assignments to one erection crew")
        shifts = [j for j in active if j["method"] == "road_extended"]
        sites = sum(2 if pair else 1 for pair, _ in teams)
        loads.append(dict(start=start, end=end, yards=sites, afternoon=len(shifts)))
    paid = programme["shared_offsite_yards"]
    offsite = paid + int(ring)
    n = offsite + 2 * programme["active_launcher_pairs"]
    if (
        max(r["yards"] for r in loads) > n
        or max(j["crew"] for j in road) > offsite
        or max(j["crew"] for j in rail) > programme["active_launcher_pairs"]
    ):
        raise ValueError("Stretch beyond purchased yards")
    drivers = max(j["haul_drivers_per_front_per_shift"] for j in jobs)
    rigs = max(j["haul_vehicles_per_front"] for j in jobs)
    afternoon = max(r["afternoon"] for r in loads)
    posts = drivers + sum(
        v for k, v in E["road_crew"].items() if not k.startswith("Haul driver")
    )
    yards = dict(
        active_launcher_pairs=programme["active_launcher_pairs"],
        concurrent_launcher_sets=programme["concurrent_launcher_sets"],
        concurrent_construction_flatbeds=programme["concurrent_construction_flatbeds"],
        active_road_day_teams=offsite,
        shared_yards_in_elevated_civil=paid,
        purchased_yard_sites=offsite + 2 * len(rail),
        separate_road_yards=int(ring),
        shared_offsite_yards=offsite,
        shared_offsite_yard_lease_days=programme["shared_offsite_yard_lease_days"],
        concurrent_yard_sites=n,
        concurrent_yard_area_ha=n * YARD["area_ha"],
        concurrent_moulds=n * YARD["mould_count"],
        concurrent_released_stock_slots=n * YARD["released_storage_slots"],
        shared_yard_joint_casting_release_per_day=offsite
        * YARD["releases_per_yard_day"],
        last_standard_deck_day=max(j["finish_day"] for j in jobs),
        last_deck_fed_package_day=max(j["finish_day"] for j in rail),
        last_road_package_day=max(j["finish_day"] for j in road),
        drivers_day=drivers * n,
        drivers_afternoon=drivers * afternoon,
        haul_vehicles=rigs * n,
        afternoon_road_teams=afternoon,
        intervals=loads,
        opening_date=None,
        basis="Reserved positions on the financed crew calendar before access mobilisation. One yard per road team and two per launcher pair. Day road cover includes fallback at both launch ends. Paid hours reflect actual bookings. M16 buys its road yard separately.",
    )
    peak = dict(
        workforce["peak_covered_posts_envelope"],
        road_and_haul_day=posts * n,
        road_and_haul_afternoon=posts * afternoon,
        casting_day=n * sum(E["yard_crew"].values()),
    )
    return yards, dict(workforce, peak_covered_posts_envelope=peak)


def costs(system, level, ring):
    """Opening terms excluding commercial operations. Include common plant once."""
    q = system["quantities"]
    s = system["service"]
    row = system["cost_cases"][level]
    line_count = len(s["rolling_stock_lines"])
    sites = q["station_sites"]
    staffing, _ = roster(
        dict(
            sites=sites,
            lines=line_count,
            build=M["build_quarters"] // 4,
            bid=dict(workforce=0, opex=row["annual_operations_total_usd_m"]),
        ),
        (0, 0),
        "lean",
    )
    ratio = CONTROL["headway_s"] / s["directional_headway_s"] - 1
    more = (
        O["places"]
        * O["usage"]
        * O["availability"]
        * 3600
        / CONTROL["headway_s"]
        * ratio
    )
    increment = increased_service(row["direct_scope_usd_m"], ratio, CASES.index(level))
    increment += ceil(2 * line_count * more / D["gate_per_hour"]) * D["gate_usd_m"]
    rate = increment * D["installation_factor"]
    components = {item["item"]: item["included"] for item in export_lines(row)}
    package = sum(components.values())
    uplift = package * P["uk_share"] * P["uk_uplift"]
    contract = package + uplift
    i = CASES.index(level)
    # Road package labour and crane bookings are in the civil bill. Add one
    # shared casting yard for the M16 crew, including overhead and risk.
    moulds = (
        E["delivery"]["moulds_per_yard"] * family.TRIALS["bed_and_form_usd"][i] * 2**0.8
    )
    pad = YARD["area_m2"] * E["prices"]["yard_temporary_hardstand_usd_m2"][i]
    yard = (
        upfront(dict(row["direct_scope_usd_m"], extra=(moulds + pad) / 1e6), i)[
            "installed_planning_usd_m"
        ]
        - row["installed_planning_usd_m"]
        if ring
        else 0.0
    )
    build = dict(
        extra_yard=yard,
        **row["direct_scope_usd_m"],
        design=row["design_usd_m"],
        testing=row["testing_usd_m"],
        risk_and_freight=row["allowance_usd_m"],
        additional_service=rate,
        automation=staffing["automation_capex"],
        uk_premium=uplift,
    )
    installed = sum(build.values())
    if not isclose(
        installed,
        row["installed_planning_usd_m"]
        + yard
        + rate
        + staffing["automation_capex"]
        + uplift,
    ):
        raise ValueError("Incomplete stage price")
    upkeep = dict(
        **row["annual_operations_usd_m"],
        automation_staff=staffing["rail_change"],
        additional_service=increment * D["gate_upkeep"],
    )
    # Persist the first renewal age and cost of each series. Programme the
    # replacements of stage two from its own opening, up to the same expiry.
    items = {}
    for entry in row["renewals"]:
        k = entry["scope"]
        age, value = entry["year"], entry["usd_m"]
        if k in items:
            check = items[k]
            if age % check["age"] or not isclose(check["amount"], value):
                raise ValueError("Non-recurring renewal: " + k)
        else:
            items[k] = dict(age=age, amount=value)
    items["automation"] = dict(
        age=P["automation"]["renewal_years"],
        amount=staffing["automation_capex"] * P["automation"]["renewal_share"],
    )
    items["additional service"] = dict(age=15, amount=increment * D["renewal_fraction"])
    return dict(
        installed=installed,
        build=build,
        contract=contract,
        components=components,
        opex=sum(upkeep.values()),
        upkeep=upkeep,
        renewals=items,
    )


def priced(case, reach, interval):
    demand = peak_plan(case, reach, interval)
    x = price(
        case["net"],
        case["profile"],
        case["scale"],
        name="Baghdad",
        headway_s=interval,
        bands=demand["bands"],
    )
    q, s, p, f, h = (
        x[k] for k in ("quantities", "service", "power", "factory", "programme")
    )
    if (
        x["candidate_id"] != reach["candidate"]
        or q["tunnel_km"]
        or not isclose(q["service_route_km"], reach["km"])
        or q["station_sites"] != reach["sites"]
        or f["cars"] != s["cars"]
        or not all(y["reduced_power_clear"] for y in p["lines"].values())
    ):
        raise ValueError("Unmatched order")
    ring = "M16" in case["net"]["lines"]
    jobs = calendar(x, ring)
    if f["shift_days_with_tail"] > f["available_shift_days"]:
        raise ValueError("Review the first opening date")
    # Retain the priced breakdown for the investor's two physical orders.
    # Keep the opening and cumulative works separate until an explicit diff.
    from .factory import BASIS

    detail = {}
    if interval == NETWORK["interval_s"] and set(case["net"]["lines"]) in (
        set(NETWORK["first"]),
        set(NETWORK["first"] + NETWORK["next"]),
        *(set(lines) for lines in smaller_scopes().values()),
    ):
        cost = x["cost_cases"][BASIS]
        yards, workforce = staffed_yards(h, x["workforce"], jobs, ring)
        detail = dict(
            assembly=x["assembly_id"],
            candidate=x["candidate_id"],
            evaluation=x["evaluation_id"],
            vehicle=f,
            stations=x["station_templates"],
            foundation=x["foundation_schedule"],
            quantities=dict(q),
            station_usd=cost["station_items_usd"],
            energy_usd_m=cost["plant_usd_m"],
            supply=p,
            duties=cost["included_logistics_tax_usd_m"],
            workforce=workforce,
            train_km_year=s["running_train_km_year"],
            sections=x["elevated_orders"],
            yard_plan=yards,
            support_and_track=x["workforce"][
                "additional_standard_support_and_track_planning_hours"
            ][BASIS],
            stationary_mwh=p["stationary_mwh"],
            grid_gwh=p["annual_grid_gwh"],
            stock={
                k: sorted(line["station_ids"])
                for k, line in case["net"]["lines"].items()
            },
            feed=[
                r["rail_feed_screen"]
                for r in x["elevated_orders"]
                if r["rail_feed_screen"]
            ],
        )
    return dict(
        **(dict(delivery=detail) if detail else {}),
        candidate=x["candidate_id"],
        assembly=x["assembly_id"],
        evaluation=x["evaluation_id"],
        interval=interval,
        km=q["service_route_km"],
        ground=q["ground_m"] / 1000,
        elevated=q["elevated_m"] / 1000,
        ramps=q["ramp_m"] / 1000,
        places=reach["places"],
        sites=q["station_sites"],
        transfers=reach["transfers"],
        near=reach["near"],
        reached=reach["reached"],
        fleet=s["fleet_trainsets"],
        cars=s["cars"],
        depots=f["depots"],
        bays=f["assembly_bays"],
        ring=ring,
        programme=jobs,
        deck_day=max(r["finish_day"] for r in jobs),
        codes=reach["codes"],
        airport="Airport-00" in case["net"]["stations"],
        programme_id=identity([x["evaluation_id"], jobs]),
        # Terminal forms and slabs are purchased for both ends of every
        # rail-fed section, even when a launcher pair is reused later.
        yards=(
            paid_yards := h["shared_offsite_yards"]
            + int(ring)
            + 2 * sum(r["method"].startswith("rail_") for r in jobs)
        ),
        yard_ha=paid_yards * YARD["area_ha"],
        road_teams=h["active_road_day_teams"] + int(ring),
        pairs=h["active_launcher_pairs"],
        solar_mwp=p["pv_mwp"],
        solar_gwh=p["solar_used_gwh"],
        load_gwh=p["annual_load_gwh"],
        battery_years=p["traction_years"],
        boarding=demand,
        rates={k: costs(x, k, ring) for k in CASES},
    )


@lru_cache(maxsize=2)
def smaller_order(comparison):
    """Keep the smaller opening's physical order separate from the investment pair."""
    from .stage_access import layout, smaller_reviews

    reach = smaller_reviews()[comparison]
    return priced(layout(reach["codes"]), reach, NETWORK["interval_s"])


@lru_cache(maxsize=1)
def orders():
    samples = load()

    def evaluate(sec):
        complete = sec == NETWORK["interval_s"]
        return [
            priced(c, s, sec)
            for c, s in zip(
                stages(complete), samples if complete else samples[:2], strict=True
            )
        ]

    return {sec: evaluate(sec) for sec in NETWORK["comparison_s"]}


def difference(larger, smaller):
    if set(larger) != set(smaller):
        raise ValueError("Mixed scope in stages")
    return {k: v - smaller[k] for k, v in larger.items()}


def works(level="optimised", interval=NETWORK["interval_s"], option=1, *, series=None):
    """Difference two complete orders, keeping the same unit prices and duty."""
    series = orders()[interval] if series is None else series
    one, both = series[0], series[option]
    a, b = one["rates"][level], both["rates"][level]
    additions = {k: b[k] - a[k] for k in ("installed", "contract", "opex")}
    for scope in ("build", "upkeep", "components"):
        additions[scope] = difference(b[scope], a[scope])
    if any(
        v < -1e-7
        for k in ("build", "upkeep", "components")
        for v in additions[k].values()
    ):
        raise ValueError("Credit for removing stage one work")
    if not isclose(sum(additions["build"].values()), additions["installed"]):
        raise ValueError("Second order does not reconcile")
    old = {}
    extra = {}
    for k, v in b["renewals"].items():
        prev = a["renewals"].get(k, dict(age=v["age"], amount=0))
        age = min(v["age"], prev["age"])
        if v["amount"] + 1e-7 < prev["amount"]:
            raise ValueError("Re-evaluate earlier renewals")
        old[k] = dict(age=age, amount=prev["amount"])
        extra[k] = dict(age=age, amount=v["amount"] - prev["amount"])
    if not set(a["renewals"]) <= set(old):
        raise ValueError("Missing earlier obligation")
    return [dict(a, renewals=old), dict(additions, renewals=extra)]
