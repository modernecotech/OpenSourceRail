"""Contractor challenge for parallel Baghdad delivery, in months from close.

Keep the measured bays, closure, restrictions and cost of the unsplit deck.
Release extra work fronts only with a separate yard and mobilisation order.
A contractor still has to prove independent access, occupations and supplies.
"""

from collections import Counter
from copy import deepcopy
from bisect import bisect_left, bisect_right
from functools import lru_cache
from itertools import pairwise
from math import ceil, floor, fsum, hypot, isclose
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


def sequence(prior, comparison=None):
    if comparison:
        lines = stage_access.smaller_scopes()[comparison]
        seq = [k for k in T["smaller"]["sequence"] if k in lines]
        if prior or sorted(seq) != sorted(lines):
            raise ValueError("Compare complete, independent first investments")
        return seq
    selected = stage_access.NETWORK["next" if prior else "first"]
    if len(ROUTES) != len(set(ROUTES)) or set(ROUTES) != set(stage_access.ORDER):
        raise ValueError("Review the delivery priorities for all Baghdad lines")
    return [k for k in ROUTES if k in selected]


def work(packages, comparison=None):
    detail = packages["delivery"]
    prior = int(set(packages["codes"]) == set(stage_access.ORDER))
    start = prior * TERMS["interval_quarters"] * 3
    seq = sequence(prior, comparison)
    jobs = []
    for job in detail["sections"]:
        if job["line"] not in seq:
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
    if set(x["line"] for x in jobs) != set(seq):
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


def road_access(lead):
    """Budget a separate road link from each plot to the mapped road edge."""
    spec = T["depot_access"]
    lot = spec["road_lot_m"]
    if (
        lead["road_gap_m"] <= 0
        or spec["road_factor"] < 1
        or min(lot, spec["road_width_m"]) <= 0
    ):
        raise ValueError("Review road length, width and alignment allowance")
    length = lot * ceil(lead["road_gap_m"] * spec["road_factor"] / lot)
    # Earthwork and apron surface at the train works allowance. Protect
    # drainage and traffic management separately for this extra distance.
    rate = factory.CAP["depot_earthworks_iqd_per_m2"][0] / factory.FX
    usd_m = (
        spec["road_width_m"] * rate
        + lc.ROUTE["evacuation_drainage_m"]
        + lc.ROUTE["access_management_m"]
    )
    return dict(
        road_m=length,
        road_m2=length * spec["road_width_m"],
        road_usd_m=usd_m,
        road_cost_m=length * usd_m / M,
    )


def building(order, previous, prior, plans, comparison=None):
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
    teams = (
        T["smaller"][comparison]["station_teams"]
        if comparison
        else T["station_teams"][prior]
    )
    if batches["teams"] != teams:
        raise ValueError("Revise planned station teams")
    yards = sum(z["sites"] for z in plans)
    shared = order["yards"] - (previous["yards"] if prior else 0)
    add = yards - shared
    fronts = sum(z["sites"] == 1 for z in plans)
    road = fronts - order["road_teams"] + (previous["road_teams"] if prior else 0)
    if add != road:
        raise ValueError("Distinguish terminal yards and road crews")
    # All lines release at once. Do not rely on early handback of another crew.
    n = len(sequence(prior, comparison))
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
            T["individual_test_teams"][prior]
            - (T["individual_test_teams"][0] if prior else 0),
            T["trial_team_usd"],
            "team",
        ),
    ]
    for lead in access_spec(comparison)["leads"]:
        if lead["stage"] == prior + 1:
            approach = road_access(lead)
            items.append(
                allowance(
                    "Depot access road " + lead["id"],
                    approach["road_m"],
                    approach["road_usd_m"],
                    "m",
                )
            )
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


def acceptance(times, sites, earliest, duration, prior=0):
    """Book each complete formation, exclusive track slot and handover."""
    day = 12 / LAND["workdays"]
    teams = [earliest] * T["individual_test_teams"][prior]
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


def check_depot_survey(case, spec):
    """Check route chainages, setbacks and levels before any land enquiry."""
    from .corridors import route_id

    net, profiles = case["net"], case["profile"]
    lines = net["lines"]
    sx, sy = case["scale"]
    if route_id(lines) != spec["candidate"] or min(sx, sy) <= 0:
        raise ValueError("Recheck the map and distance units")
    chains = {}
    for code, line in lines.items():
        points = line["geometry"]
        chain = [0.0]
        vertices = {tuple(points[0]): 0.0}
        for (a, b), (x, y) in pairwise(points):
            chain.append(chain[-1] + hypot((x - a) * sx, (y - b) * sy))
            vertices.setdefault((x, y), chain[-1])
        for station in line["station_ids"]:
            vertex = tuple(net["stations"][station]["coordinates"])
            if vertex not in vertices or not isclose(
                vertices[vertex],
                1000 * line["station_chainage_km"][station],
                abs_tol=0.001,
            ):
                raise ValueError("Check the mapped interchange or stop " + station)
        if not isclose(chain[-1], line["one_way_km"] * 1000, abs_tol=0.001):
            raise ValueError("Remeasure the corridor")
        chains[code] = chain

    def point(m):
        if not 0 <= m < metres[-1]:
            raise ValueError("Depot turnout outside the alignment")
        i = bisect_right(metres, m) - 1
        f = (m - metres[i]) / (metres[i + 1] - metres[i])
        return [a + (b - a) * f for a, b in zip(track[i], track[i + 1], strict=True)]

    plots = {}
    survey = T["depot_survey"]
    half = survey["tangent_half_m"]
    seen = {}
    for lead in spec["leads"]:
        trunk = lead["trunk"]
        lateral = lead["offset_m"]
        metres, track = chains[trunk], lines[trunk]["geometry"]
        toe = lead["turnout_km"] * 1000
        if lead["direction"] not in (-1, 1):
            raise ValueError("Check direction from depot turnout")
        setback = lead.get("along_m", survey["along_m"])
        if (
            setback <= 0
            or hypot(setback, lateral) > factory.LOCAL["yard"]["approach_m"]
        ):
            raise ValueError(
                "The lead cannot reach the site within its budgeted length"
            )
        along = lead["direction"] * (setback + lead["length_m"] / 2)
        if not isclose(toe + along, lead["centre_km"] * 1000, abs_tol=0.001):
            raise ValueError("Check the yard approach and footprint")
        left, right = point(toe - half), point(toe + half)
        dx, dy = (right[0] - left[0]) * sx, (right[1] - left[1]) * sy
        length = hypot(dx, dy)
        if length <= 0 or not 0 < lead["width_m"] < 2 * abs(lateral):
            raise ValueError("Check yard width and offset")
        lon, lat = point(toe)
        lon += (along * dx - lateral * dy) / length / sx
        lat += (along * dy + lateral * dx) / length / sy
        if (round(lat, 6), round(lon, 6)) != (lead["latitude"], lead["longitude"]):
            raise ValueError("Recheck the survey plot against the route")

        # Retain the same projected rectangle for the land and utilities plan.
        def offset(distance, side):
            return [
                lon + (distance * dx - side * dy) / length / sx,
                lat + (distance * dy + side * dx) / length / sy,
            ]

        width, long = lead["width_m"] / 2, lead["length_m"] / 2
        plots[lead["id"]] = dict(
            line=trunk,
            turnout=point(toe),
            portal=offset(-lead["direction"] * long, 0),
            polygon=[
                offset(x, y)
                for x, y in (
                    (-long, -width),
                    (-long, width),
                    (long, width),
                    (long, -width),
                )
            ],
        )
        end = toe + lead["direction"] * (setback + lead["length_m"])
        toe, end = sorted((toe, end))
        if any(
            toe <= 1000 * v <= end for v in lines[trunk]["station_chainage_km"].values()
        ):
            raise ValueError("Station inside the depot approach")
        if not any(
            run["kind"] == "ground" and run["start_m"] < toe < end < run["end_m"]
            for run in profiles[trunk]["runs"]
        ):
            raise ValueError("Depot enquiry must meet ground track")
        if any(x < end and y > toe for x, y in seen.get(trunk, [])):
            raise ValueError("Overlapping depot enquiries")
        seen.setdefault(trunk, []).append((toe, end))
    return plots


def access_spec(comparison=None):
    """Bind the smaller alternatives to real sites on T03, with no T01 tracks."""
    source = T["depot_access"]
    if not comparison:
        return source
    basis = T["smaller"]
    lines = stage_access.smaller_scopes()[comparison]
    leads = [dict(s, stage=1) for s in source["leads"] if s["id"] in basis["yards"]]
    if {s["trunk"] for s in leads} != {"T03"} or len(leads) != len(basis["yards"]):
        raise ValueError("Both depots must adjoin T03")
    curves = []
    for k in lines:
        if k == "T03":
            continue
        connections = [s for s in source["curves"] if s["line"] == k]
        (link,) = [s for s in connections if s["depot"] in basis["yards"]]
        curves.append(
            dict(
                link,
                depot=basis["ring_yard"],
                working=sum(s["working"] for s in connections),
            )
        )
    return dict(
        source, candidate=basis[comparison]["candidate"], leads=leads, curves=curves
    )


def service_geometry(prior, comparison):
    if not comparison:
        return list(stage_access.stages())[prior]
    if prior:
        raise ValueError("No extension included in a standalone railway")
    return stage_access.layout(stage_access.smaller_scopes()[comparison])


@lru_cache(maxsize=4)
def access_geometry(prior=0, comparison=None):
    """Price separate tracks at the designated elevated passenger contacts."""
    spec = access_spec(comparison)
    case = service_geometry(prior, comparison)
    net = case["net"]
    lines = net["lines"]
    key = spec["full_candidate" if prior else "candidate"]
    leads = {s["id"]: s for s in spec["leads"] if s["stage"] <= prior + 1}
    if (
        net["candidate_id"] != key
        or len(set(s["id"] for s in spec["leads"])) != len(spec["leads"])
        or spec["round_trips_daily"] <= 0
    ):
        raise ValueError("Remeasure depot access for this opening")
    check_depot_survey(case, dict(candidate=key, leads=list(leads.values())))
    contacts = {}
    for path in spec["curves"]:
        k = path["line"]
        if k not in lines:
            continue
        depot = leads[path["depot"]]
        trunk = depot["trunk"]
        ref = path["station"]
        if ref in contacts or k == trunk or lines[trunk]["loop"]:
            raise ValueError("Check track connections")
        for code in (trunk, k):
            if ref not in lines[code]["station_ids"]:
                raise ValueError("Missing interchange " + ref)
            km = lines[code]["station_chainage_km"][ref]
            if not any(
                run["kind"] == "elevated" and run["start_m"] < km * 1000 < run["end_m"]
                for run in case["profile"][code]["runs"]
            ):
                raise ValueError("Review the connection level")
        contacts[ref] = dict(
            **path,
            trunk=trunk,
            trunk_km=lines[trunk]["station_chainage_km"][ref],
            branch_km=lines[k]["station_chainage_km"][ref],
        )
    if {s["trunk"] for s in leads.values()} | {
        v["line"] for v in contacts.values()
    } != set(lines):
        raise ValueError("All services need a route to a depot")
    return contacts


def mainline_connections(depots, curves):
    """Allow access to both tracks at each junction with a running line.

    Protect the crossover within the railway corridor. Price the switches
    at the installed rate and their signalling at one interface per pair.
    Depot throat points and the approach signals are counted separately.
    """
    yard = factory.LOCAL["yard"]
    junctions = depots + 2 * curves
    points = junctions * 3
    return dict(
        junctions=junctions,
        crossovers=junctions,
        connection_points=points,
        junction_usd=points * yard["turnout"] + junctions * yard["connection_signals"],
    )


def workshop_allocation(counts, total, carried):
    """Distribute the fleet's whole maintenance bays without closing earlier ones."""
    if not counts or not carried.keys() <= counts.keys() or min(counts.values()) <= 0:
        raise ValueError("Keep each operating yard")
    bays = {k: carried[k]["bays"] if k in carried else 1 for k in counts}
    if sum(bays.values()) > total:
        raise ValueError("Insufficient bays to retain the funded depots")
    fleet = sum(counts.values())
    # Give each remaining bay to the yard furthest below its share of the
    # fleet. Avoid rounding away an earlier bay on a later expansion.
    for _ in range(total - sum(bays.values())):
        key = max(sorted(counts), key=lambda k: counts[k] * total - bays[k] * fleet)
        bays[key] += 1
    return bays


def dispatch_loads(sites, contacts, movements, lengths):
    """Busiest trunk section leaving each yard group, one departure per working train.

    Split direct trains between terminals as in the distance allowance. Branch
    trains share a trunk as far as the curve, even on a two-direction ring.
    Count only these common approaches. The return wave, passenger services,
    conflicting crossover moves and depot throat still need a timetable.
    """
    yards = {s["id"]: s for s in sites}
    legs = {}
    for move in movements:
        site = yards[move["depot"]]
        trunk, origin = site["trunk"], site["turnout_km"]
        km = lengths[trunk]
        n = move["working"]
        if move["station"]:
            link = contacts[move["station"]]
            if (link["trunk"], link["depot"], link["line"], link["working"]) != (
                trunk,
                site["id"],
                move["line"],
                n,
            ):
                raise ValueError("Invalid dispatch connection")
            runs = [(link["trunk_km"], n)]
        else:
            # One extra train runs to the more distant terminal on odd duties.
            lower = n // 2 + (n % 2 if origin > km / 2 else 0)
            runs = [(0.0, lower), (km, n - lower)]
        for end, count in runs:
            if not 0 < origin < km or not 0 <= end <= km:
                raise ValueError("Dispatch outside the route")
            if origin != end and count:
                legs.setdefault(trunk, []).append((origin, end, count))

    busiest = {}
    for trunk, paths in sorted(legs.items()):
        limits = sorted({v for a, b, _ in paths for v in (a, b)})
        for left, right in pairwise(limits):
            for start, end in ((right, left), (left, right)):
                total = sum(
                    n
                    for a, b, n in paths
                    if (a <= start < end <= b) or (a >= start > end >= b)
                )
                if total > busiest.get(trunk, {}).get("trains", 0):
                    busiest[trunk] = dict(from_km=start, to_km=end, trains=total)
    return busiest


def opening_access(order, routes, previous=None, comparison=None):
    """Allocate every purchased set, including spares, to a costed outer yard.

    The two orders use the same three initial yards. Keep the first allocation
    when extending. A turnout or a curve is an enquiry, never proof of a path.
    Charge the full service cost per train-km plus grid imports for empty moves.
    """
    spec = access_spec(comparison)
    prior = int(previous is not None)
    if order["candidate"] != spec["full_candidate" if prior else "candidate"]:
        raise ValueError("Wrong passenger network for depot plan")
    contacts = access_geometry(prior, comparison)
    detail = order["delivery"]
    fleet = detail["vehicle"]
    power = detail["supply"]
    leads = {s["id"]: s for s in spec["leads"] if s["stage"] <= prior + 1}
    yard = factory.LOCAL["yard"]
    links = len(leads) + len(contacts)
    connections = mainline_connections(len(leads), len(contacts))
    if fleet["depots"] != len(leads) or links < fleet["approaches"]:
        raise ValueError("Reprice the physical access package")
    link_m = yard["approach_m"]
    each = (link_m * yard["approach_usd_metre"] + yard["connection_signals"]) / M
    extra = (links - fleet["approaches"]) * each + connections["junction_usd"] / M
    old = previous["programme_bid"]["depot_access"] if prior else {}
    movements = list(old.get("movements", []))
    moves = 2 * spec["round_trips_daily"]
    net = service_geometry(prior, comparison)["net"]
    for route in routes:
        k = route["line"]
        count = route["working"]
        paths = [x for x in contacts.values() if x["line"] == k]
        if not paths:
            # Each trunk has one home depot. An additional lead on the
            # same track can be reserved for trains serving other lines.
            (site,) = [s for s in leads.values() if s["trunk"] == k and s["home"]]
            paths = [dict(depot=site["id"], working=count, station=None)]
        placed = active = 0
        for path in paths:
            depot = leads[path["depot"]]
            duty = path["working"]
            active += duty
            required = round(route["new_sets"] * active / count)
            assigned = required - placed
            placed = required
            if assigned < duty or duty <= 0:
                raise ValueError("Insufficient active trains at the depot")
            junction = path["station"]
            distance = link_m / 1000
            if junction:
                distance += abs(depot["turnout_km"] - path["trunk_km"]) + link_m / 1000
            one_way = distance * duty
            if not net["lines"][k]["loop"]:
                # Split between termini. An odd train takes the longer leg.
                pos = path["branch_km"] if junction else depot["turnout_km"]
                one_way += (duty // 2) * route["km"] + (duty % 2) * max(
                    pos, route["km"] - pos
                )
            # Alternate directions on the ring. Crossovers at the main
            # line interfaces require a conflict-free working timetable.
            if net["lines"][k]["loop"] and duty % 2:
                raise ValueError("Confirm a balanced ring dispatch")
            movements.append(
                dict(
                    line=k,
                    outbound=duty // 2,
                    inbound=duty - duty // 2,
                    depot=path["depot"],
                    station=junction,
                    working=duty,
                    assigned=assigned,
                    empty_km_day=moves * one_way,
                )
            )
        if active != count or placed != route["new_sets"]:
            raise ValueError("Check service and reserve allocations for " + k)
    if (
        sum(p["working"] for p in movements) != power["active_fleet"]
        or sum(p["assigned"] for p in movements) != fleet["fleet"]
    ):
        raise ValueError("Assign every working and reserve train")
    sites = []
    carried = {s["id"]: s for s in old.get("sites", ())}
    groups = {key: [m for m in movements if m["depot"] == key] for key in leads}
    counts = {key: sum(m["assigned"] for m in group) for key, group in groups.items()}
    bays = workshop_allocation(counts, fleet["maintenance_bays"], carried)
    for key, s in leads.items():
        allocation = groups[key]
        n = counts[key]
        stalls = bays[key]
        if key in carried and (
            stalls < carried[key]["bays"] or n < carried[key]["assigned"]
        ):
            raise ValueError("Retain the opening maintenance bays and stabling")
        c = factory.CAP
        area = (
            n * c["depot_storage_length_per_train_m"] * c["depot_storage_track_pitch_m"]
            + stalls * c["depot_bay_length_m"] * c["depot_bay_width_m"]
        ) * (1 + c["depot_circulation_fraction"])
        # Check whole parallel roads fit even before allowing for the ladder
        # tracks. This necessary bound cannot demonstrate a working throat.
        capacity = s["length_m"] // c["depot_storage_length_per_train_m"]
        width = ceil(n / max(1, capacity)) * c["depot_storage_track_pitch_m"]
        if capacity < 1 or width > s["width_m"]:
            raise ValueError("Insufficient parallel stabling roads")
        if (
            not 0 < n <= factory.POLICY["nominal_sets_per_depot"]
            or stalls <= 0
            or area > s["length_m"] * s["width_m"]
            or s["length_m"] < c["depot_bay_length_m"]
        ):
            raise ValueError(("Check the stabling and maintenance site", key, n, area))
        sites.append(
            dict(
                s,
                **road_access(s),
                assigned=n,
                working=sum(m["working"] for m in allocation),
                bays=stalls,
                required_m2=area,
            )
        )
    if not isclose(
        fsum(s["required_m2"] for s in sites), fleet["depot_m2"], abs_tol=1.0
    ):
        raise ValueError("Yard areas differ from the vehicle order")
    km = {
        k: fsum(m["empty_km_day"] for m in movements if m["line"] == k)
        for k in power["lines"]
    }
    if set(km) != set(net["lines"]) or min(km.values()) <= 0:
        raise ValueError("Missing empty train allowance")
    annual = fsum(km.values()) * 365
    rate = (
        order["rates"][BASIS]["upkeep"]["vehicles_and_operations"]
        / detail["train_km_year"]
    )
    tariff = lc.TARIFF[factory.SHARED_RATE]["delivered_usd_per_kwh"]
    additional = annual - old.get("empty_km_year", 0)
    grid = old.get("grid_gwh", 0) + additional * power["traction_kwh_per_train_km"] / M
    roads = fsum(s["road_cost_m"] for s in sites)
    lengths = {
        r["line"]: r["km"]
        for r in (previous["programme_bid"]["routes"] if prior else []) + routes
    }
    footprint = sum(s["length_m"] * s["width_m"] + s["road_m2"] for s in sites)
    return dict(
        road_cost_m=roads,
        enquiry_m2=footprint + links * link_m * yard["approach_width_m"],
        contacts=contacts,
        sites=sites,
        movements=movements,
        dispatch_loads=dispatch_loads(sites, contacts, movements, lengths),
        links=links,
        approach_m=links * link_m,
        land_m2=fleet["depot_m2"] + links * link_m * yard["approach_width_m"],
        new_land_m2=(links - fleet["approaches"]) * link_m * yard["approach_width_m"],
        **connections,
        direct_m=links * each + connections["junction_usd"] / M,
        extra_m=extra,
        installed_addition_m=installation.project(extra)["installed_m"],
        empty_km_day=km,
        empty_km_year=annual,
        grid_gwh=grid,
        vehicle_m=old.get("vehicle_m", 0) + additional * rate,
        grid_m=grid * tariff,
        maintenance_m=(extra + roads) * lc.O["fixed_upkeep"],
        land_secured=False,
        train_path_proved=False,
        physical_acceptance=False,
    )


def rotation(routes, power, completion, first_order, empty):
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
        # A frequency dispatch is one trip in each direction on these lines.
        km = (
            2
            * row["km"]
            * fsum(h * f for h, f in zip(hours, power["frequencies"][k], strict=True))
        )
        extra = empty.get(k, 0.0)
        daily *= 1 + extra / km
        cycles = daily * 365 * (replacement - start) / 12 / energy.PACK
        duty = row["working"]
        paid = row["new_sets"]
        limit = energy.BAT["cycles"]
        needed = max(duty, ceil(cycles / limit))
        yield dict(
            line=k,
            first_month=start,
            first_renewal_month=replacement,
            empty_km_day=extra,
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


def calendar(order, previous, prior, duration=1.0, comparison=None):
    """Finite workshop time, route-specific release, independent commissioning."""
    plans = work(order, comparison)
    site = building(order, previous, prior, plans, comparison)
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
    seq = sequence(prior, comparison)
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
        delivered, building_site, begin, duration, prior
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
    # A line sharing a yard needs both its own track and every connecting
    # trunk before commissioning. Do not assume passenger interchanges carry trains.
    contacts = access_geometry(prior, comparison)
    linked = {k: {v["trunk"] for v in contacts.values() if v["line"] == k} for k in seq}
    rail_dates = (
        {x["line"]: x["rail"] for x in previous["programme_bid"]["routes"]}
        if prior
        else {}
    )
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
    yard = opening_access(order, routes, previous, comparison)
    rail_dates.update({r["line"]: r["rail"] for r in routes})
    services = {r["line"]: r["earn_month"] for r in routes}
    if prior:
        services.update(
            {r["line"]: r["earn_month"] for r in previous["programme_bid"]["routes"]}
        )
    for route, phase in zip(routes, phases, strict=True):
        used = linked[route["line"]]
        if not used:
            continue
        ready = max(access, *(rail_dates[t] for t in used))
        route["depot"] = ready
        release = max(
            route["earn_month"],
            ceil((ready + allowance) / 3) * 3,
            *(services[t] for t in used),
        )
        if release > route["earn_month"]:
            route.update(
                earn_month=release,
                integrated_start=release - TERMS["trial_months"],
                first_fare_quarter=release // 3 + 1,
                wait_for_last=max(release, route["wait_for_last"]),
                controls="depot via " + " / ".join(sorted(used)),
            )
            phase["begin"] = release // 3
    # The commercial request is for a connected railway. Keep the date of
    # isolated technical readiness so the cost of a solo start can be tested.
    for row in routes:
        row["ready_month"] = row["earn_month"]
    if not prior:
        gate = (
            stage_access.smaller_scopes()["TwoLines"]
            if comparison
            else T["first_interchange"]
        )
        from .corridors import route_graph

        route_graph(stage_access.layout(gate)["net"])
        if len(gate) < 2 or not set(gate) <= set(seq):
            raise ValueError("First fares need a connected group of Phase 1 lines")
        first_link = max(r["earn_month"] for r in routes if r["line"] in gate)
        for row, phase in zip(routes, phases, strict=True):
            if row["earn_month"] < first_link:
                row.update(
                    earn_month=first_link,
                    integrated_start=first_link - TERMS["trial_months"],
                    first_fare_quarter=first_link // 3 + 1,
                    wait_for_last=max(first_link, row["wait_for_last"]),
                    controls="first interchange",
                )
                phase["begin"] = first_link // 3
    earliest = min(x["earn_month"] for x in routes)
    ready = max(x["earn_month"] for x in routes)
    # Financing supplies whole construction years. Keep the target visible
    # even when handover slips. Do not wear packs in a service we cannot run.
    completion = max(target, start + 12 * ceil((ready - start) / 12))
    window_clear = trial["passes_queue"] and ready <= target
    # The later close includes its own testing window. A concession,
    # completion test and lender consent are prerequisites to interim sales.
    return dict(
        site,
        fronts_detail=plans,
        routes=routes,
        lots=lots,
        deliveries=delivered,
        passes=accepted,
        individual_teams=T["individual_test_teams"][prior],
        strip_bookings=checks_stock,
        depot_access=yard,
        battery_rotation=list(
            rotation(
                routes,
                supply,
                completion,
                not prior and window_clear,
                yard["empty_km_day"],
            )
        ),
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
        target_month=target,
        completion=completion,
        first_service_month=earliest if not prior and window_clear else completion,
        holds_clear=site["held"] == 0,
        window_clear=window_clear,
        operating_permission=False,
    )


def access_id(base, access):
    """Keep a change in duty, road prices or power tariffs out of the layout ID."""
    physical = [
        {
            key: site[key]
            for key in (
                "id",
                "trunk",
                "turnout_km",
                "direction",
                "offset_m",
                "centre_km",
                "latitude",
                "longitude",
                "length_m",
                "width_m",
                "road_way",
                "road_m",
                "road_m2",
                "bays",
                "assigned",
            )
        }
        for site in access["sites"]
    ]
    links = {
        ref: [path["depot"], path["line"], path["trunk"]]
        for ref, path in access["contacts"].items()
    }
    return identity(
        [
            base,
            physical,
            links,
            access["approach_m"],
            access["land_m2"],
            access["connection_points"],
        ]
    )


def install(pair, *, duration=1.0, comparison=None):
    """Carry local delivery premiums forward through both cumulative orders."""
    total = 0
    for i, order in enumerate(pair):
        if "programme_bid" in order or i > 1:
            raise ValueError("Duplicate site allowance")
        record = calendar(order, pair[0] if i else None, i, duration, comparison)
        total += record["extra_m"]
        rates = order["rates"][BASIS]
        access = record["depot_access"]
        annual = fsum(access[k] for k in ("grid_m", "vehicle_m", "maintenance_m"))
        rates["upkeep"]["depot_movements"] = annual
        rates["opex"] += annual
        if not isclose(rates["opex"], fsum(rates["upkeep"].values())):
            raise ValueError("Unreconciled depot operation")
        direct = total + access["extra_m"]
        uplift = installation.project(direct)
        m = rates["build"]
        m[INCREMENT] = total
        m["depot_links"] = access["extra_m"]
        design = direct * lc.K["design"]
        tests = direct * lc.K["test"]
        m["design"] += design
        m["testing"] += tests
        m["risk_and_freight"] += (direct + design + tests) * lc.K["contingency"]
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
        order["reserve_id"] = access_id(order["reserve_id"], access)
        order["delivery"] = dict(order["delivery"], reserve_id=order["reserve_id"])
        order["reserve_evaluation"] = identity(
            [order["reserve_evaluation"], T["revision"], record, rates]
        )
    return pair


def site_review(order):
    """Test the proposed T02 land approach against the mapped utilities.

    Points in the returned register are WGS84. The numerical tests below
    use the concession's planar metre scale and an indicative spur centre.
    """
    from shapely import LineString, Point, Polygon
    from shapely.ops import substring
    from .survey import PARAM

    spec = T["site_b"]
    setup = T["depot_access"]
    case = service_geometry(0, None)
    leads = [v for v in setup["leads"] if v["stage"] == 1]
    sites = order["programme_bid"]["depot_access"]["sites"]
    if not (
        spec["source_sha256"] == PARAM["inputs"]["osm_sha256"]
        and order["candidate"] == case["net"]["candidate_id"] == setup["candidate"]
        and {s["id"] for s in leads} == {s["id"] for s in sites}
        and all(v["voltage_v"] == 400000 for v in (spec["edge"], spec["span"]))
    ):
        raise ValueError("Refresh the site plan for these rail and OSM inputs")
    plots = check_depot_survey(case, dict(candidate=order["candidate"], leads=leads))
    (lead,) = [v for v in leads if v["id"] == "B"]
    yard = plots["B"]
    sx, sy = case["scale"]

    def metres(p):
        return (p[0] * sx, p[1] * sy)

    def wgs(p):
        return [round(p[0] / sx, 9), round(p[1] / sy, 9)]

    def way(k):
        return LineString([metres(x[1:]) for x in spec[k]["nodes"]])

    counted, streets = [], {}
    for code, x in case["profile"].items():
        line = LineString(list(map(metres, case["net"]["lines"][code]["geometry"])))
        streets[code] = [
            wgs(line.interpolate(c["at_m"]).coords[0]) for c in x["crossings"]
        ]
        for crossing in x["flyovers"]:
            other = crossing["other"]
            if crossing["charge"] and other in case["net"]["lines"]:
                counted.append(
                    dict(
                        line=code,
                        other=other,
                        at_m=crossing["at_m"],
                        location=wgs(line.interpolate(crossing["at_m"]).coords[0]),
                    )
                )

    rail = LineString(list(map(metres, case["net"]["lines"][yard["line"]]["geometry"])))
    pad = Polygon(list(map(metres, yard["polygon"])))
    # Match the 10 m protected link width in the desktop screen.
    half = setup["road_width_m"] / 2
    spur = LineString([metres(yard["portal"]), metres(yard["turnout"])])
    envelope = pad.union(spur.buffer(half))
    gap = envelope.distance(way("edge"))
    road = way("road")
    tie = Point(metres(spec["tie"]))
    target = spec["target_node"]
    (node,) = [x for x in spec["road"]["nodes"] if x[0] == target]
    (trunk,) = [x for x in spec["highway"]["nodes"] if x[0] == target]
    onward = substring(road, road.project(tie), road.project(Point(metres(node[1:]))))
    start = min(yard["polygon"], key=lambda x: tie.distance(Point(metres(x))))
    link = LineString([metres(start), tie])
    crossing = onward.intersection(rail)
    span = onward.intersection(way("span"))
    tol = spec["waypoint_tolerance_m"]
    if not (
        lead["road_way"] == spec["road"]["way"]
        and node == trunk
        and tie.distance(road) <= tol
        and abs(link.length - lead["road_gap_m"]) <= tol
        and gap > 0
        and onward.disjoint(way("edge"))
        and crossing.geom_type == "Point"
        and span.geom_type == "Point"
        and abs(pad.area - lead["width_m"] * lead["length_m"]) < 0.1
        and any(
            spec["road"]["way"] in c["features"]
            and abs(c["at_m"] - rail.project(crossing)) <= tol
            for c in case["profile"][yard["line"]]["crossings"]
        )
    ):
        raise ValueError("Recheck site B, its utility crossings and the access road")
    return dict(
        physical=order["reserve_id"],
        sites=plots,
        road_groups=streets,
        railway_crossings=counted,
        site_b=dict(
            nearest_utility_m=round(gap, 3),
            supply_way=spec["edge"]["way"],
            other_way=spec["span"]["way"],
            voltage_v=spec["span"]["voltage_v"],
            road_m=round(link.length, 2),
            access=[start, spec["tie"]],
            onward_m=round(onward.length, 2),
            onward=[wgs(x) for x in onward.coords],
            crossing_km=rail.project(crossing) / 1000,
            rail=wgs(crossing.coords[0]),
            utility=wgs(span.coords[0]),
        ),
        approvals=dict(
            corridor="Request right of way and street crossings from the city and road authorities",
            depots="Verify ownership, occupation, access and compensation for A, B and C",
            utilities="Seek utility owner drawings, clearances and a priced diversion agreement",
            factory="Locate assembly works, test track and casting sites before title checks",
            solar="Identify roof rights and any additional land and grid connection",
            airport="Secure forecourt access and an agreed route to the terminal",
        ),
        granted=[],
        boundary_survey=False,
        safety_clearance=False,
    )
