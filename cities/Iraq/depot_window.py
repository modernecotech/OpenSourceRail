"""Baghdad depot access. Necessary time and path bounds for the priced duties.

Every working set makes one outward move and one return per day. Count
each direction on its own rail. Even the fastest possible empty train
must cover its lead, main line and any transfer curve. A positive margin
cannot establish a timetable, movement authority or an engineering limit.
"""

from math import ceil, floor, fsum, isclose
from itertools import combinations, pairwise

from . import energy, parallel, stage_access

NIGHT = parallel.T["overnight"]


def _clock(service, line, supply, code, assigned):
    row = supply["lines"][code]
    bands = supply["frequencies"][code]
    day = energy.DAY
    sun = energy.SUN
    trips = []
    for hour in day:
        band = (
            0
            if hour in sun["peak_hours"]
            else 1 if hour in sun["shoulder_hours"] else 2
        )
        tph = bands[band]
        if not 0 < tph <= bands[0] or 3600 % tph:
            raise ValueError("Use whole seconds and the billed departure bands")
        trips.extend(hour * 3600 + i * (3600 // tph) for i in range(tph))
    if service["operating_hours_day"] != len(day) or len(trips) < 2:
        raise ValueError("Wrong service day")
    ids = line["station_ids"]
    marks = [line["station_chainage_km"][x] for x in ids]
    ring = line["loop"]
    if ring:
        marks.append(line["one_way_km"])
    legs = service["rolling_stock_lines"][code]["speed_screen"]["leg_seconds"]
    cap = service["speed_cap_kmh"]
    dwell = row["dwell_s"]
    trip = fsum(legs) + (len(ids) - (0 if ring else 2)) * dwell
    cycle = trip if ring else 2 * (trip + service["terminal_turnback_s"])
    if not (
        marks[0] == 0
        and isclose(marks[-1], line["one_way_km"])
        and cap > 0
        and len(legs) == len(marks) - 1
        and dwell > 0
        and all(
            a < b and run + 1e-5 >= 3600 * (b - a) / cap
            for (a, b), run in zip(pairwise(marks), legs, strict=True)
        )
        and isclose(cycle, row["circulation_s"], abs_tol=1e-5)
        and row["circuits"] == (2 if ring else 1)
        and ceil(cycle * bands[0] / 3600) * row["circuits"] == assigned
    ):
        raise ValueError("Unmatched daily duty on " + code)
    gap = 86400 + trips[0] - trips[-1]
    return (
        dict(
            departures_each=len(trips),
            first_s=trips[0],
            last_s=trips[-1],
            gap_s=gap,
            running_s=trip,
            clear_s=gap - trip,
            dwell_s=dwell,
            last_arrival_s=trips[-1] + trip,
            working=assigned,
        ),
        marks,
        legs,
    )


def _paths(access, lines):
    """Yield yard, trunk, start, exit, number, remaining km, duty line."""
    sites = {x["id"]: x for x in access["sites"]}
    link = access["approach_m"] / (1000 * access["links"])
    if access["links"] != len(sites) + len(access["contacts"]):
        raise ValueError("Reconcile the total length of leads and curves")
    if link <= 0 or len(sites) != len(access["sites"]):
        raise ValueError("Confirm unique depots and lead length")
    for row in access["movements"]:
        s = sites[row["depot"]]
        km = s["turnout_km"]
        code = row["line"]
        line = lines[code]
        ref = row["station"]
        n = row["working"]
        if type(n) is not int or n <= 0:
            raise ValueError("Missing working trains")
        if ref:
            contact = access["contacts"][ref]
            end, toe = contact["trunk_km"], contact["branch_km"]
            if not (
                contact["station"] == ref
                and contact["line"] == code
                and contact["working"] == n
                and contact["depot"] == s["id"]
                and code != s["trunk"] == contact["trunk"]
                and lines[s["trunk"]]["station_chainage_km"][ref] == end != km
                and line["station_chainage_km"][ref] == toe
            ):
                raise ValueError("Wrong transfer path")
            if line["loop"]:
                if n % 2:
                    raise ValueError("Split ring launches equally")
                yield s["id"], s["trunk"], km, end, n, link, code
                continue
        else:
            if not (s["home"] and s["trunk"] == code and not line["loop"]):
                raise ValueError("Wrong depot line")
            toe = km
        length = line["one_way_km"]
        low = n // 2 + int(n % 2 and toe > length / 2)
        for number, dest in ((low, 0), (n - low, length)):
            if number:
                yield s["id"], s["trunk"], km, end if ref else dest, number, (
                    link + abs(toe - dest) if ref else 0
                ), code


def _wave(groups, separation_s, window_s):
    """At one interface in either wave, even disregarding other trains.

    For any subset, the first nose needs at least the fastest approach.
    The last nose still has at least the shortest remaining trip. The
    gaps between them cannot be shorter than the trial separation.
    """
    if (
        not groups
        or len(groups) > 12
        or not all(type(n) is int and n > 0 and a >= 0 and b >= 0 for n, a, b in groups)
    ):
        raise ValueError("Expected a small number of verified paths")
    need = shift = 0
    for size in range(1, len(groups) + 1):
        for sub in combinations(groups, size):
            count = sum(n for n, _, _ in sub)
            margins = min(a for _, a, _ in sub) + min(b for _, _, b in sub)
            need = max(need, margins + (count - 1) * separation_s)
            fit = max(0, 1 + floor((window_s - margins + 1e-8) / separation_s))
            shift = max(shift, count - fit)
    return dict(
        moves=sum(n for n, _, _ in groups), minimum_s=need, outside_at_least=shift
    )


def _site(site, paths, link, clock, marks, legs, cap):
    speed_s = 3600 / cap
    x = site["turnout_km"]
    if not 0 < x < marks[-1] or x in marks:
        raise ValueError("Locate the depot turnout between stops")
    h = NIGHT["empty_separation_s"]
    hold = NIGHT["protected_min"] * 60
    if not 0 < h <= 3600 or not 0 <= hold < 86400:
        raise ValueError("Review separation or occupation")
    window_s = (clock["clear_s"] - hold) / 2
    own, down, up = [], [], []
    for yard, k, p, q, count, tail, _ in paths:
        if k == site["trunk"] and min(p, q) <= x <= max(p, q):
            lot = count, (link + abs(p - x)) * speed_s, (tail + abs(q - x)) * speed_s
            (down if q < p else up).append(lot)
            if site["id"] == yard:
                own.append(lot)
    groups = {
        k: _wave(rows, h, window_s)
        for k, rows in (("lead", own), ("decreasing", down), ("increasing", up))
        if rows
    }
    if groups["lead"]["moves"] != site["working"]:
        raise ValueError("Check yard allocations")
    # For trains heading toward lower km, returns pass in the other
    # direction after the final departure from the low terminus. Use the
    # neighbouring station to bound both passage times at maximum speed.
    i = max(j for j, m in enumerate(marks) if m < x)
    edge = (x - marks[i]) * speed_s
    early = fsum(legs[:i]) + i * clock["dwell_s"] + edge
    late = fsum(legs[i:]) + (len(legs) - 1 - i) * clock["dwell_s"] - edge
    gap = clock["gap_s"] + late - early
    # One separation from each passenger stream plus n-1 between
    # consecutive moves in each wave, then the lead to and from stabling.
    n = groups["decreasing"]["moves"]
    slots = max(0, floor((gap - hold - 2 * link * speed_s + 1e-8) / (2 * h)))
    return dict(
        line=site["trunk"],
        turnout_km=x,
        groups=groups,
        trunk_clear_min=clock["clear_s"] / 60,
        spare_before_protection_min=(
            clock["clear_s"] - 2 * max(g["minimum_s"] for g in groups.values())
        )
        / 60,
        outside_each_equal_wave_at_least=max(
            g["outside_at_least"] for g in groups.values()
        ),
        at_turnout=dict(
            last_to_first_upper_min=gap / 60,
            decreasing_limit=slots,
            outside_each_equal_wave_at_least=max(0, n - slots),
        ),
    )


def check(order):
    """Check complete orders only. Never shorten the passenger day to make room."""
    study = stage_access.study("Baghdad")
    lines = study["geography"]["cases"]["extended"]["net"]["lines"]
    service = study["systems"]["service"]
    access = order["programme_bid"]["depot_access"]
    supply = order["delivery"]["supply"]
    if not (
        parallel.T["depot_access"]["round_trips_daily"] == 1
        and set(order["codes"])
        == set(supply["lines"])
        == {x["line"] for x in access["movements"]}
    ):
        raise ValueError("Revisit the outbound and return duty")
    link = access["approach_m"] / (1000 * access["links"])
    paths = list(_paths(access, lines))
    km = {
        k: 2
        * fsum(
            n * (link + abs(q - p) + tail)
            for _, _, p, q, n, tail, code in paths
            if code == k
        )
        for k in order["codes"]
    }
    if set(km) != set(access["empty_km_day"]) or any(
        not isclose(v, access["empty_km_day"][k], abs_tol=1e-6) for k, v in km.items()
    ):
        raise ValueError("Reprice empty mileage for this duty")
    service_day = {
        k: _clock(
            service,
            lines[k],
            supply,
            k,
            sum(x["working"] for x in access["movements"] if x["line"] == k),
        )
        for k in order["codes"]
    }
    sites = {
        s["id"]: _site(
            s, paths, link, *service_day[s["trunk"]], service["speed_cap_kmh"]
        )
        for s in access["sites"]
    }
    return dict(
        physical=order["reserve_id"],
        candidate=order["candidate"],
        empty_km_day=km,
        passenger={k: v[0] for k, v in service_day.items()},
        sites=sites,
        train_path_proved=False,
        additional_stabling_priced=False,
    )
