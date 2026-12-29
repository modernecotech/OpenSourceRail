"""Contractor challenge for parallel Baghdad delivery, in months from close.

Keep the measured bays, closure, restrictions and cost of the unsplit deck.
Release extra work fronts only with a separate yard and mobilisation order.
A contractor still has to prove independent access, occupations and supplies.
"""

from collections import Counter
from copy import deepcopy
from bisect import bisect_left, bisect_right
from functools import lru_cache
from math import ceil, floor, fsum, isclose
from pathlib import Path
import tomllib

from engineering.station_rail.common import identity
from . import construction as civil, delivery as d, factory, girder_delivery as gd
from . import installation, local_cost as lc, stage_access
from .factory import BASIS, LAND
from .girder_delivery import E, YARD, D
from .raises import M as TERMS

SPEC = Path(__file__).with_name("commercial-delivery.toml")
T = tomllib.loads(SPEC.read_text())
M = 1e6
ROUTES = T["priority"]
INCREMENT = "parallel_delivery"


@lru_cache(maxsize=12)
def stock(line, start=0.0, end=None):
    """Reproduce the exact paid bays between the selected ground limits."""
    case = list(stage_access.stages())[-1]
    net = case["net"]
    data = case["profile"][line]
    route = net["lines"][line]
    scale = case["scale"]
    ref = civil.beams.holistic_network.LOCAL_METRES
    factor = civil.np.array(scale) / ref
    if end is None and (
        not route["loop"] or any(x["kind"] == "ground" for x in data["runs"])
    ):
        raise ValueError("Split must preserve a complete orbital")
    shape = civil.sh.LineString(civil.np.asarray(route["geometry"]) * scale)
    mapped = dict(route, geometry=(civil.np.array(route["geometry"]) * factor).tolist())
    sites = {
        k: dict(coordinates=civil.np.array(net["stations"][k]["coordinates"]) * factor)
        for k in route["station_ids"]
    }
    approach = civil.beams.WATER_APPROACH_M
    reaches = civil.union(
        [
            *data["wet_m"],
            *[
                (a + approach, b - approach) if b - a > 2 * approach else (a, b)
                for a, b in data["bridges_m"]
            ],
        ],
        shape.length,
    )
    water = civil.sh.union_all(
        [
            civil.substring(shape, a, b).buffer(0.02, quad_segs=2, cap_style="flat")
            for a, b in reaches
        ]
    )
    gaps = [
        dict(
            id=f"{line}-over-{i}",
            line_ids=[line, x["other"]],
            coordinates=civil.np.array(shape.interpolate(x["at_m"]).coords[0]) / ref,
        )
        for i, x in enumerate(data["flyovers"])
    ]
    grid = civil.beams._route(line, mapped, sites, water, True, gaps, ())
    return tuple(
        gd.takeoff(
            grid["bays"], start, end if end is not None else route["one_way_km"] * 1000
        )
    )


@lru_cache(maxsize=4)
def divided(line, signature, mode):
    places = stock(line)
    if (
        gd.inventory(places, True)["bay_schedule_id"] != signature
        or mode != "road_extended"
    ):
        raise ValueError("Different deck on " + line)
    # Sweep fronts along the actual stock. Avoid a held bay at the split.
    # Retain both directions and one seam in the parent order.
    count = T["fronts"][line]
    if count != 2:
        raise ValueError("Review the interface count")
    count_half = len(places) // 2
    safe = [
        i for i in range(1, len(places)) if not (places[i - 1].hold or places[i].hold)
    ]
    cut = min(safe, key=lambda i: (abs(i - count_half), i))
    parts = []
    for half in (places[:cut], places[cut:]):
        a, b = half[0].start, half[-1].end
        job = gd.delivery(half, (b - a) / 1000, mode)
        parts.append(dict(job, from_m=a, to_m=b))
    # Independent halves have two common interfaces. No duplication of
    # supports, bearings, closure materials or the original seam in the price.
    if sum(h["support_positions"] for h in parts) - 2 != len(places):
        raise ValueError("Double counted supports")
    return parts


def fronts(job):
    k = job["line"]
    parts = (
        divided(k, job["bay_schedule_id"], job["selected_planning_method"])
        if k in T["fronts"]
        else [job]
    )
    for key in (
        "budget_bays",
        "budget_girders",
        "bearings",
        "held_bays",
        "budget_girder_m",
    ):
        if not isclose(fsum(x[key] for x in parts), job[key]):
            raise ValueError("Mismatched inventory " + key)
    return parts


def workforce(detail):
    """Count every paid split-front shift. Keep existing cash credits separate."""
    payroll = deepcopy(detail["workforce"])
    shifts = payroll["crew_shifts"]
    added = 0
    for job in detail["sections"]:
        if job["line"] not in T["fronts"]:
            continue
        pieces = fronts(job)
        extra = (
            sum(x["paid_total_method_and_casting_hours"] for x in pieces)
            - job["paid_total_method_and_casting_hours"]
        )
        # Same road work and truck trips. The present splits add one more
        # casting day on M16 because partial shifts cannot move between yards.
        parent = gd.delivery(
            stock(job["line"]),
            (job["to_m"] - job["from_m"]) / 1000,
            job["selected_planning_method"],
            closed=True,
        )
        if parent["erection_study_id"] != job["erection_study_id"]:
            raise ValueError("Wrong casting parent")

        def yard(data):
            return Counter(
                {
                    (r["role"], r["shift"]): r["paid_hours"]
                    for r in data["casting_shifts"]
                }
            )

        change = sum((yard(x) for x in pieces), Counter())
        change.subtract(yard(parent))
        if extra != sum(change.values()) or any(v < 0 for v in change.values()):
            raise ValueError("Reconcile altered crane or split yard scope")
        for row in shifts:
            if row["phase"] == "casting yard":
                row["paid_hours"] += change.pop((row["role"], row["shift"]), 0)
        if any(change.values()):
            raise ValueError("Missing casting shift")
        added += extra
    payroll["paid_casting_hours"] += added
    payroll["paid_deck_and_casting_hours"] += added
    payroll["split_casting_hours"] = added
    if sum(r["paid_hours"] for r in shifts) != payroll["paid_deck_and_casting_hours"]:
        raise ValueError("Inconsistent construction pay")
    return payroll


@lru_cache(maxsize=16)
def milestones(line, a, b, method, closed, ordered):
    """Conditional release after complete road groups or the launcher meeting."""
    bays = stock(line, a, b)
    study = gd.delivery(bays, (b - a) / 1000, method, closed=closed)
    if study["erection_study_id"] != ordered:
        raise ValueError("Mismatched front for " + line)
    kind, hours = gd.erection.METHODS[method]
    final = study["calendar_days"]
    if kind == "rail":
        # Do not hand track crews the launcher supply road. Wait for the
        # meeting bay and the removal of the temporary feed on both ends.
        return ((final, b - a, len(bays)),)
    stock_item = gd.handling_stock(len(bays))
    act = gd.erection.compare_method(
        kind,
        hours,
        bays=len(bays),
        residual_m=0,
        stock=stock_item,
        params=E,
        exclusion_pct=D["overhead_exclusion_pct"],
        yard=YARD,
        shared_offsite_yard=True,
    )
    setup = act["setup_and_initial_release_days"]
    pace = stock_item["placements_per_shift"]
    items = []
    step = T["road_handover_bays"]
    # Road delivery has no launcher bypass. Every prefix therefore has
    # exactly the same crew and mould schedule as the whole front.
    for i in range(0, len(bays), step):
        group = bays[i : i + step]
        run = gd.site_run(bays[: i + step], False, hours, pace, setup)
        items.append((run["ready_day"], group[-1].end - group[0].start, len(group)))
    if not isclose(items[-1][0], final) or not isclose(
        fsum(v for _, v, _ in items), b - a
    ):
        raise ValueError("Check road possession totals for " + line)
    return tuple(items)


def work(packages):
    detail = packages["delivery"]
    prior = int("M16" in packages["codes"])
    start = prior * TERMS["interval_quarters"] * 3
    jobs = []
    for job in detail["sections"]:
        if (job["line"] in stage_access.NETWORK["first"]) == bool(prior):
            continue
        for i, p in enumerate(fronts(job)):
            rail = p["selected_planning_method"].startswith("rail")
            fresh = start + d.TIMING["site_months"]
            jobs.append(
                dict(
                    line=job["line"],
                    section=job["section"],
                    front=1 + i,
                    closed=bool(job["closed"] and job["line"] not in T["fronts"]),
                    method=p["selected_planning_method"],
                    from_m=p["from_m"],
                    to_m=p["to_m"],
                    sites=2 if rail else 1,
                    bays=p["budget_bays"],
                    girders=p["budget_girders"],
                    shifts=p["road_shift_bookings"],
                    held=p["held_bays"],
                    mould_hours=p["mould_hours"],
                    method_hours=p["paid_total_method_and_casting_hours"],
                    start=fresh,
                    deck=fresh + p["calendar_days"] / d.MONTH,
                    parent_id=job["erection_study_id"],
                    front_id=p["erection_study_id"],
                )
            )
    if set(x["line"] for x in jobs) != set(ROUTES[prior * 3 : prior * 3 + 3]):
        raise ValueError("Missing channel for site work")
    return jobs


def tracks(line, jobs):
    """Split the same measured ten lots across independently protected fronts."""
    decks = [z for z in jobs if z["line"] == line["line"]]
    start = min(z["start"] for z in decks)
    last = max(z["deck"] for z in decks)
    # Use completion of the actual paid bays. Open one surface front per
    # ground reach. Credit no length until formation, crossings and drainage
    # on the whole reach are handed over. This is a quantity bound. Access
    # along the available lengths still requires a possession plan.
    handovers = []
    edge = 0.0
    for z in sorted(decks, key=lambda x: x["from_m"]):
        a, b = z["from_m"], z["to_m"]
        if a < edge - 0.001:
            raise ValueError("Overlapping fronts")
        if a - edge > 0.001:
            handovers.append(
                (
                    start
                    + T["surface_setup_months"]
                    + ceil((a - edge) / T["surface_metres_day"])
                    * 12
                    / LAND["workdays"],
                    a - edge,
                    False,
                )
            )
        for day, length, count in milestones(
            z["line"], a, b, z["method"], z["closed"], z["front_id"]
        ):
            handovers.append((start + day / d.MONTH, length, count))
        edge = b
    remaining = line["route_km"] * 1000 - edge
    if remaining > 0.001:
        handovers.append(
            (
                start
                + T["surface_setup_months"]
                + ceil(remaining / T["surface_metres_day"]) * 12 / LAND["workdays"],
                remaining,
                False,
            )
        )
    handovers.sort()
    if not isclose(
        fsum(x[1] for x in handovers), line["route_km"] * 1000, abs_tol=0.001
    ):
        raise ValueError("Incomplete measured rail formation")
    # Reuse the paid shift lengths from the earlier control only. Release
    # against the chronological cumulative inventory, never interpolated time.
    result = d.track_plan(line, start, last, start, d.TIMING)
    ready = start
    placed = 0
    i = 0
    available = 0.0
    bays = 0
    for t in result["lots"]:
        placed += t["track_m"]
        while available < placed - 0.002:
            date, metres, elevated = handovers[i]
            i += 1
            bays += elevated
            available += 2 * metres
        t.update(
            release=date,
            paired_bays_released=bays,
            available_track_m=available,
            installed_to_m=placed,
        )
        begin = max(ready, t["release"])
        ready = (
            begin
            + ceil(t["shifts"] / T["track_crews_line"])
            * 12
            / d.TIMING["track_shifts_year"]
        )
        t.update(start=begin, end=ready)
    return result["lots"], last, ready + d.TIMING["tie_in_months"]


def allowance(item, quantity, rate, unit, covered=False):
    if min(quantity, rate) < 0:
        raise ValueError("Negative acceleration scope")
    return dict(
        item=item,
        quantity=quantity,
        usd_each=rate,
        unit=unit,
        inside_existing=covered,
        additional_m=0.0 if covered else rate * quantity / M,
        identified_m=rate * quantity / M,
    )


def building(order, previous, prior, plans):
    from .stage_orders import family

    start = prior * TERMS["interval_quarters"] * 3
    first = previous["delivery"] if prior else {}
    old = first.get("stations", {})
    here = order["delivery"]["stations"]
    stations = {k: v - old.get(k, 0) for k, v in here.items()}
    p = dict(
        stations=stations,
        components_usd=dict(stations_access=order["delivery"]["station_usd"]),
    )
    timing = d.TIMING
    months = (
        T["first_panel_month"]
        + T["station_waves"] * timing["station_months"]
        + TERMS["trial_months"]
    )
    batches = d.station_batches(p, months, timing)
    if batches["teams"] != T["station_teams"][prior]:
        raise ValueError("Revise planned station teams")
    yards = sum(z["sites"] for z in plans)
    shared = order["yards"] - (previous["yards"] if prior else 0)
    add = yards - shared
    fronts = sum(z["sites"] == 1 for z in plans)
    road = fronts - order["road_teams"] + (previous["road_teams"] if prior else 0)
    if add != road:
        raise ValueError("Distinguish terminal yards and road crews")
    # All lines release at once. Do not rely on early handback of another crew.
    n = 3
    y = T["yard"]
    forms = D["moulds_per_yard"] * family.TRIALS["bed_and_form_usd"][0] * 2**0.8
    pad = YARD["area_m2"] * gd.PRICES["yard_temporary_hardstand_usd_m2"][0]
    yard_equipment = (
        d.SOURCES["concrete"]["plant_usd"]
        + y["positions"] * y["cage_usd"]
        + y["stress_usd"]
        + D["stock_slots_per_yard"] * y["restraint_usd"]
    )
    # These are still planning rates, subject to occupied plot and plant quotes.
    pickup = d.SOURCES["pickup_iqd"] / factory.FX
    land = (YARD["area_m2"] + y["extra_slots"] * y["extra_slot_m2"]) * yards
    q = order["delivery"]["quantities"]
    before = first.get("quantities", {})
    items = [
        allowance("Additional yard forms", add, forms, "yard"),
        allowance("Additional yard slab", add, pad, "yard"),
        allowance(
            "Batch plant, cages, stressing and restraints",
            shared,
            yard_equipment,
            "yard",
            True,
        ),
        allowance("Extra casting plant", add, yard_equipment, "yard"),
        allowance(
            "Buffer hardstand and restraint",
            yards * y["extra_slots"],
            y["extra_slot_m2"] * gd.PRICES["yard_temporary_hardstand_usd_m2"][0]
            + y["restraint_usd"],
            "slot",
        ),
        allowance(
            "Independent crane and haul fronts",
            road,
            T["road_mobilisation_usd"],
            "front",
        ),
        allowance(
            "Parallel track equipment",
            n * (T["track_crews_line"] - 1),
            T["track_tools_usd"],
            "team",
        ),
        allowance(
            "Station access and tooling",
            batches["teams"],
            T["station_tools_usd"],
            "team",
        ),
        allowance(
            "Panel tables and hooks",
            1,
            batches["table_and_yard_hook_m"] * M,
            "plant",
            True,
        ),
        allowance(
            "Site vehicles",
            T["field_pickups_per_front"] * (fronts + yards + n) + batches["teams"],
            pickup,
            "pickup",
        ),
        allowance(
            "Early fenced stabling and connections", 1, T["early_depot_usd"], "stage"
        ),
        allowance("Site controls and lab", n, T["site_office_usd"], "route"),
        allowance("Utility connections", n, T["connections_usd"], "route"),
        allowance(
            "Ground plant",
            q["ground_runs"] - before.get("ground_runs", 0),
            T["ground_equipment_usd"],
            "front",
        ),
        allowance("Isolated route interfaces", n, T["switch_over_usd"], "route"),
        allowance(
            "Individual inspections",
            T["individual_test_teams"] * (1 - prior),
            T["trial_team_usd"],
            "team",
        ),
    ]
    changes = 0.0
    for base in order["delivery"]["sections"]:
        if base["line"] in T["fronts"] and base["line"] in {r["line"] for r in plans}:
            sections = divided(
                base["line"], base["bay_schedule_id"], base["selected_planning_method"]
            )
            # Preserve closed-loop scope. Charge added closure shifts at the
            # same rate. No extra support, duplicate seam or saving on haul.
            changes += max(
                0,
                sum(x["road_shift_bookings"] for x in sections)
                - base["road_shift_bookings"],
            )
    items.append(
        allowance(
            "Split closure shifts",
            changes,
            family.TRIALS["closure_usd_shift"][0],
            "shift",
        )
    )
    demand = (
        gd.handling_stock(1)["section"]["area_m2"] * gd.SPAN
        + gd.handling_stock(1)["section"]["local_thickening_m3"]
    )
    peak = demand * D["cast_pieces_per_yard_day"] / gd.SHIFT
    reliable = y["batch_m3_h"] * y["fraction"]
    slots = D["stock_slots_per_yard"] + y["extra_slots"]
    if (
        peak > reliable
        or slots - D["initial_stock_per_yard"]
        < D["cast_pieces_per_yard_day"] * y["standby_days"]
    ):
        raise ValueError("Insufficient concrete and storage")
    return dict(
        stage=prior + 1,
        start=start,
        items=items,
        extra_m=fsum(x["additional_m"] for x in items),
        fronts=fronts,
        yards=yards,
        new_yards=add,
        land_m2=land,
        slots=slots * yards,
        forms=D["moulds_per_yard"] * yards,
        plant_kw=yards * y["utilities_kw"],
        peak_m3_h=peak,
        available_m3_h=reliable,
        rail_pairs=(yards - fronts) // 2,
        station_plan=batches,
        platforms=stations["platforms"],
        track_teams=n * T["track_crews_line"],
        held=sum(x["held"] for x in plans),
    )


def acceptance(times, sites, earliest, duration):
    """Book each complete formation, exclusive track slot and handover."""
    day = 12 / LAND["workdays"]
    teams = [earliest] * T["individual_test_teams"]
    strip = earliest
    lag = T["each_delivery_months"]
    headway = T["strip_hours_per_set"] * day / installation.SHIFT
    events = []
    if not 0 < headway <= T["individual_test_days"] * day:
        raise ValueError("Review strip duty")
    for i, ready in enumerate(times):
        team = teams.index(min(teams))
        arrival = max(ready, teams[team])
        static = T["individual_test_days"] * day * duration - headway
        begin = max(strip, arrival + static)
        strip = begin + headway
        teams[team] = strip
        release = max(strip, ready + lag)
        events.append(
            dict(
                set_number=i + 1,
                factory_exit_month=ready,
                team=team + 1,
                inspection_start=arrival,
                strip_start=begin,
                strip_end=strip,
                individual_test_month=release,
            )
        )
    passes = [x["individual_test_month"] for x in events]
    peak = max(
        (i + 1 - bisect_right(passes, t) for i, t in enumerate(times)), default=0
    )
    if peak > sites["storage_sets"]:
        raise ValueError("Insufficient dispatch sidings")
    return events, passes, peak


def rotation(routes, power, completion, first_order):
    """Full service until first funded renewal, before any productivity credit."""
    from . import energy

    age = power["traction_years"]
    replacement = completion + 12 * age
    for row in routes:
        k = row["line"]
        line = power["lines"][k]
        start = min(row["earn_month"], completion) if first_order else completion
        hours = (4, 8, 6)
        daily = fsum(
            h
            * f
            * (
                line["gross_discharge_kwh_pair"]
                + energy.recovery_s(line["circulation_s"], f)
                * line["circuits"]
                * energy.BAT["auxiliary_kw"]
                / 3600
                / energy.DRIVE["battery_discharge_efficiency"]
            )
            for h, f in zip(hours, power["frequencies"][k], strict=True)
        )
        cycles = daily * 365 * (replacement - start) / 12 / energy.PACK
        duty = row["working"]
        paid = row["new_sets"]
        limit = energy.BAT["cycles"]
        needed = max(duty, ceil(cycles / limit))
        yield dict(
            line=k,
            first_month=start,
            first_renewal_month=replacement,
            annual_discharged_mwh=daily * 365 / 1000,
            working=duty,
            assigned=paid,
            cycle_limit=limit,
            fixed_cycles=cycles / duty,
            rotated_cycles=cycles / paid,
            required_in_rotation=needed,
            rotation_fits=needed <= paid,
            calendar_years=energy.BAT["calendar_years"],
            service_age_clear=replacement - start <= 12 * energy.BAT["calendar_years"],
            physical_approval=False,
        )


def calendar(order, previous, prior, duration=1.0):
    """Finite workshop time, route-specific release, independent commissioning."""
    plans = work(order)
    site = building(order, previous, prior, plans)
    start = site["start"]
    # Stress the retained teams without silently borrowing extra crews.
    # Allow commissioning and integrated testing their full separate periods.
    if duration < 1:
        raise ValueError("Do not credit unproved productivity")

    def stretched(date):
        return start + (date - start) * duration

    site["crew_factor"] = duration
    detail = order["delivery"]
    older = previous["delivery"] if prior else {}
    target = start + T["opening_quarters"][prior] * 3
    controls = start + T["control_month"]
    grid = start + T["supply_month"]
    access = start + d.TIMING["depot_months"]
    releases = site["station_plan"]["waves"]
    panels = [x["finish"] + start for x in releases for _ in range(x["platforms"])]
    demand = {x["line"]: x for x in order["boarding"]["lines"]}
    seq = ROUTES[3 * prior : 3 * prior + 3]
    station = 0
    trial = detail["vehicle"]["works"]["plan"]
    quantity = order["fleet"] - (previous["fleet"] if prior else 0)
    first = T["first_proven_month"]
    begin = max(
        first + start, previous["programme_bid"]["series_finish"] if prior else 0.0
    )
    delivered = [
        begin + x * 12 / LAND["workdays"] for x in trial["set_days"][:quantity]
    ]
    building_site = detail["vehicle"]["works"]["site"]
    # Longer installation takes the same crews more time before handover.
    # Keep the machine interval fixed. Do not claim extra shop throughput.
    if duration > 1:
        shift = max(0.0, stretched(first + start) - begin)
        delivered = [x + shift for x in delivered]
        begin += shift
    checks_stock, accepted, waiting = acceptance(
        delivered, building_site, begin, duration
    )
    early_access = stretched(start + T["depot_storage_month"])
    if accepted[0] < early_access:
        # Stock stays in the dispatch sidings until a protected route opens.
        accepted = [max(v, early_access) for v in accepted]
        for row, v in zip(checks_stock, accepted, strict=True):
            row["individual_test_month"] = v
        waiting = max(
            i + 1 - bisect_right(accepted, t) for i, t in enumerate(delivered)
        )
        if waiting > building_site["storage_sets"]:
            raise ValueError("Depot access too late for stock storage")
    access = stretched(access)
    early_sets = bisect_left(accepted, access)
    if early_sets > quantity:
        raise ValueError("Missing stabling")
    if len(delivered) != quantity:
        raise ValueError("Unpriced train release")
    # Reserve is pooled over the ordered fleet. Apply integer rounding to
    # cumulative line releases, never duplicate shared spare trains.
    working = detail["supply"]["active_fleet"]
    old_active = older.get("supply", {}).get("active_fleet", 0)
    extra_active = working - old_active
    active = 0
    routes = []
    lots = []
    phases = []
    pt = first * duration + d.TIMING["vehicle_proof_months"]
    allowance = TERMS["trial_months"] + T["access_margin_months"]
    supply = detail["supply"]
    reg = detail["quantities"]["route_register"]
    last = 0
    for k in seq:
        duty = supply["lines"][k]
        count = duty["circuits"] * ceil(duty["circulation_s"] / order["interval"])
        active += count
        required = ceil(active * quantity / extra_active - 1e-10)
        station += demand[k]["calls"]
        (line,) = [v for v in reg if v["line"] == k]
        take, deck, track = tracks(line, plans)
        if duration > 1:
            deck = stretched(deck)
            track = stretched(track)
            for row in take:
                for k2 in ("release", "start", "end"):
                    row[k2] = stretched(row[k2])
        lots.extend(dict(line=k, lot=i + 1, **x) for i, x in enumerate(take))
        checks = dict(
            rail=track,
            platforms=stretched(panels[station - 1]),
            depot=access,
            power=stretched(grid),
            signalling=stretched(controls),
            type_proof=pt,
            stock=accepted[required - 1],
        )
        eligible = max(checks.values()) + allowance
        release = ceil(eligible / 3) * 3
        after = (
            ceil(
                (
                    max(
                        delivered[required - 1] + d.TIMING["vehicle_proof_months"],
                        max(checks.values()),
                    )
                    + allowance
                )
                / 3
            )
            * 3
        )
        routes.append(
            dict(
                line=k,
                km=line["route_km"],
                calls=demand[k]["calls"],
                working=count,
                other_spare=required - active,
                new_sets=required - last,
                sets_required=required,
                held_bays=sum(z["held"] for z in plans if z["line"] == k),
                site=start + d.TIMING["site_months"],
                deck=deck,
                **checks,
                controls=max(checks, key=checks.get),
                earn_month=release,
                integrated_start=release - TERMS["trial_months"],
                wait_for_last=after,
                first_fare_quarter=release // 3 + 1,
                authorisation=False,
            )
        )
        phases.append(dict(line=k, active=count, begin=release // 3))
        last = required
    if active != extra_active or station != len(panels) or required != quantity:
        raise ValueError("Lost vehicles or station line platforms")
    earliest = min(x["earn_month"] for x in routes)
    ready = max(x["earn_month"] for x in routes)
    # The later close includes its own testing window. A concession,
    # completion test and lender consent are prerequisites to interim sales.
    return dict(
        site,
        fronts_detail=plans,
        routes=routes,
        lots=lots,
        deliveries=delivered,
        passes=accepted,
        individual_teams=T["individual_test_teams"],
        strip_bookings=checks_stock,
        battery_rotation=list(rotation(routes, supply, max(target, ready), not prior)),
        max_dispatch=waiting,
        stabling_ready=early_access,
        stabled_before_workshop=early_sets,
        order_sets=quantity,
        phase=phases,
        type_proving=pt,
        series_start=begin,
        series_finish=delivered[-1],
        fare_month=earliest,
        latest_month=ready,
        completion=target,
        holds_clear=site["held"] == 0,
        window_clear=trial["passes_queue"] and ready <= target,
        operating_permission=False,
    )


def install(pair, *, duration=1.0):
    """Carry local delivery premiums forward through both cumulative orders."""
    total = 0
    for i, order in enumerate(pair):
        if "programme_bid" in order or i > 1:
            raise ValueError("Duplicate site allowance")
        record = calendar(order, pair[0] if i else None, i, duration)
        total += record["extra_m"]
        rates = order["rates"][BASIS]
        uplift = installation.project(total)
        m = rates["build"]
        m[INCREMENT] = total
        design = total * lc.K["design"]
        tests = total * lc.K["test"]
        m["design"] += design
        m["testing"] += tests
        m["risk_and_freight"] += (total + design + tests) * lc.K["contingency"]
        m["uk_premium"] += uplift["premium_m"]
        rates["installed"] += uplift["installed_m"]
        rates["components"]["design"] += uplift["contract_m"] - uplift["premium_m"]
        rates["contract"] += uplift["contract_m"]
        if not isclose(rates["installed"], fsum(m.values())):
            raise ValueError("Check supplementary bill")
        record["installed_addition_m"] = installation.project(record["extra_m"])[
            "installed_m"
        ]
        order["programme_bid"] = record
        order["reserve_evaluation"] = identity(
            [order["reserve_evaluation"], T["revision"], record, rates]
        )
    return pair
