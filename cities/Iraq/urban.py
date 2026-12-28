"""Build and compare connected Iraqi urban and village services from an empty set."""

from collections import Counter
from itertools import pairwise, combinations
from math import atan2, cos, sin, pi, ceil, radians
import json, tomllib
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

from .survey import CITIES, REGION, HERE, IQ, PARAM, A
from .corridors import (
    S,
    pack,
    line,
    site,
    smooth,
    target,
    reverse,
    splice,
    points,
    validate,
    tie,
)

SPEC = tomllib.loads((HERE / "Mid-Euphrates/design.toml").read_text())


def norm(p):
    return float(np.linalg.norm(p))


def unit(p):
    return p / norm(p)


def direction(angle):
    return np.array([cos(angle), sin(angle)])


def hub(g, prefix, x):
    p = g.snap(x, 500)
    if p is None:
        raise ValueError("No central street " + g.name)
    return site(g, prefix, p, g.name + " centre")


def local_site(g, key):
    if key in SPEC["local"]:
        p = g.snap(g.xy(SPEC["local"][key]), 800)
        if p is None:
            raise ValueError("Landside approach missing " + key)
        return site(g, key, p, key)
    t = next(t for t in g.towns if t["id"] == key)
    p = g.snap(t["xy"], 1150)
    if p is None:
        raise ValueError("Unmapped access " + key)
    return site(
        g,
        key,
        p,
        {"n2488022349": "Al Hindiyah", "n348089814": "Kufa"}.get(key, t["label"]),
        key,
    )


def portal(g, centre, edge, distance, key):
    """One exact common platform for the through line and the orbital."""
    p, q = g.xy([x["coordinates"] for x in [centre, edge]])
    if norm(q - p) < distance + 1100:
        return edge
    course = unit(q - p)
    rows = []
    for d in np.linspace(0.78, 1.14, 13) * distance:
        if norm(q - p) - d < 980:
            continue
        trial = p + d * course
        delta, idx = g.streets.query(trial)
        if delta <= A["street_join_m"] and g.dry(trial):
            rows.append(
                (
                    (g.heat(trial) + 1200)
                    / (1 + abs(d / distance - 1) * 3 + delta / 350),
                    trial,
                )
            )
    if not rows:
        trial = g.snap(p + distance * course, 450)
        if trial is None or norm(q - trial) < 850:
            return edge
    else:
        trial = max(rows, key=lambda x: x[0])[1]
    return site(g, key, trial)


def anchors(g, centre, rows, radius):
    """Add common sites and reserve a distinct catchment on each side."""
    loop_points = []
    trunks = []
    for code, parts in rows:
        j = parts.index(centre)
        a = portal(g, centre, parts[j - 1], radius, code + "-A")
        b = portal(g, centre, parts[j + 1], radius, code + "-B")
        loop_points.extend((a, b))
        anchors = (
            parts[:j]
            + ([a] if a != parts[j - 1] else [])
            + [centre]
            + ([b] if b != parts[j + 1] else [])
            + parts[j + 1 :]
        )
        lengths = [
            norm(g.xy(x["coordinates"]) - g.xy(centre["coordinates"])) for x in anchors
        ]
        # Town legs use a wider stop pitch than the urban distributor.
        arr = []
        for index, (x, y) in enumerate(pairwise(anchors)):
            pitch = (
                S["suburban_pitch_m"]
                if min(lengths[index : index + 2]) > radius * 0.70
                else S["urban_pitch_m"]
            )
            seg = line(g, code + "." + str(index + 1), [x, y], pitch=pitch)
            arr.append(seg)
        trunks.append(smooth(g, splice(code, *arr)))
    return trunks, loop_points


def orbital(g, centre, nodes, code):
    """Fit a ring to distinct districts between the shared trunk stations."""
    x = g.xy(centre["coordinates"])

    def angle(s):
        u = g.xy(s["coordinates"]) - x
        return atan2(u[1], u[0])

    around = sorted(nodes, key=angle)
    records = []
    for a, b in pairwise(around + [around[0]]):
        p, q = g.xy([t["coordinates"] for t in (a, b)])
        delta = (angle(b) - angle(a)) % (2 * pi)
        if norm(q - p) < S["minimum_interval_m"]:
            return None
        records.append(a)
        n = ceil(delta / radians(40))
        for j in range(1, n):
            r = norm(p - x) * (1 - j / n) + norm(q - x) * j / n
            u = direction(angle(a) + delta * j / n)
            options = []
            for t in np.linspace(0.84, 1.14, 7):
                pt = x + u * r * t
                if g.dry(pt) and g.streets.query(pt)[0] < A["street_join_m"]:
                    options.append(((g.heat(pt) + 900) / (1 + 2 * abs(1 - t)), pt))
            if options:
                best = max(options, key=lambda t: t[0])[1]
                if (
                    min(
                        norm(best - v) for v in (p, q, g.xy(records[-1]["coordinates"]))
                    )
                    > S["minimum_interval_m"]
                ):
                    records.append(site(g, code + "-P" + str(len(records)), best))
    return smooth(g, line(g, code, records, loop=True, role="orbital"))


def test_gap(g, trunks, ring, centre, key):
    """Test an urban chord via a populated cell missing from the station walks."""
    if not ring:
        return None
    sites = points(g, pack([*trunks, ring]))
    p = g.xy(centre["coordinates"])
    cells = np.unique(np.round((g.pixels - p) / 850), axis=0) * 850 + p
    near = cKDTree(sites).query(cells)[0]
    cells = cells[(near > 1150) & (np.linalg.norm(cells - p, axis=1) < 8500)]
    controls = [s for s in ring["stops"]]
    pairs = list(combinations(controls, 2))
    if g.name in CITIES:
        # Both sides of an infill service must meet the through lines so
        # distant neighbourhoods remain reachable with at most two changes.
        linked = [set(s["id"] for s in l["stops"]) for l in trunks[:2]]
        pairs = [
            pair
            for pair in pairs
            if all(ids.intersection(z["id"] for z in pair) for ids in linked)
        ]
    rows = []
    for x in sorted(cells, key=g.heat, reverse=True)[:25]:
        trial = g.snap(x, 240)
        if trial is None or g.heat(trial) < 5000:
            continue
        for a, b in pairs:
            y, z = g.xy([a["coordinates"], b["coordinates"]])
            legs = norm(y - trial) + norm(z - trial)
            if (
                legs < 3000
                or legs > 12000
                or legs > 1.16 * norm(y - z)
                or min(norm(y - trial), norm(z - trial)) < 1000
            ):
                continue
            rows.append((g.heat(trial) / legs, a, b, trial))
    if not rows:
        return None
    score, a, b, trial = max(rows, key=lambda x: x[0])
    return smooth(g, line(g, key, [a, site(g, key + "-G", trial), b], role="urban-gap"))


def fixed(g):
    """Revisable common centres and approaches so individual and through bids reconcile."""
    p = SPEC[g.name]
    prefix = p["prefix"]
    centre = hub(g, prefix, g.xy(p["hub"]))
    rows = [
        (prefix + str(j), [centre if k == prefix else local_site(g, k) for k in seq])
        for j, seq in enumerate(p["routes"], 1)
    ]
    return centre, rows, p["boundary_m"]


def potential(g, centre, radius, n):
    """Compare bearings on the same grid, including each proposed outer destination."""
    x = g.xy(centre["coordinates"])
    candidates = []
    requested = {t["id"]: t for t in g.towns if t["id"] in PARAM["places"][g.name]}
    if len(requested) != len(PARAM["places"][g.name]):
        raise ValueError("Lost a named settlement " + g.name)
    for row in requested.values():
        stop = target(g, row)
        if stop is None:
            continue
        y = g.xy(stop["coordinates"]) - x
        if norm(y) < radius + 700:
            continue
        candidates.append((stop, y, unit(y)))
    # Evaluate through services from empty at successive bearings. The provisional
    # core terminus can move along its bearing to serve a residential neighbourhood.
    bearings = set(j * pi / 24 for j in range(24))
    bearings.update(atan2(u[1], u[0]) % pi for s, y, u in candidates)
    rows = []
    for angle in sorted(bearings):
        ends = []
        score = 0
        for sign in (-1, 1):
            course = direction(angle) * sign
            options = []
            for r in np.arange(radius + 1350, 2 * radius + 3500, 450):
                point = x + course * r
                xy = g.snap(point, 350)
                if xy is not None and norm(xy - x) > radius + 1000:
                    gain = sum(
                        g.heat(v) for v in np.linspace(x, xy, ceil(r / 1500) + 1)[1:]
                    )
                    options.append((gain / (r / 5000) ** 0.67, xy))
            if not options:
                break
            reward, xy = max(options, key=lambda row: row[0])
            score += reward
            ends.append(xy)
            # A prospect only, not an assigned catchment or operating approval.
            score += max(
                [0]
                + [
                    (15000 + g.heat(x + y)) * (u @ course) ** 6
                    for stop, y, u in candidates
                    if u @ course > 0.86
                ]
            )
        if len(ends) == 2:
            rows.append((score, angle, ends))
    chosen = []
    for score, angle, ends in sorted(rows, reverse=True):
        if all(
            abs(cos(angle - other)) < cos(radians(min(45, 146 / n)))
            for other, _ in chosen
        ):
            chosen.append((angle, ends))
            if len(chosen) == n:
                break
    if len(chosen) < 2:
        raise ValueError("Not enough connected trunks " + g.name)
    trunks = []
    for j, (angle, ends) in enumerate(chosen, 1):
        code = f"T{j}"
        terminals = [
            site(g, code + "-" + tag, xy) for tag, xy in zip(("West", "East"), ends)
        ]
        trunks.append((code, [terminals[0], centre, terminals[1]]))
    return trunks, candidates, len(rows)


def reach(g, trunks, candidates, radius, centre):
    """Test each compatible extension and keep positive incremental street reach."""
    from cities.Baghdad.coverage_trunks import MAX_TURN_DEG

    current = {l["code"]: l for l in trunks}
    previous = points(g, pack(trunks))
    covered = g.screen(previous)
    audit = []
    options = []
    origin = g.xy(centre["coordinates"])
    for stop, y, u in candidates:
        k = stop["id"]
        for code, l in current.items():
            if l["loop"] or l["role"] != "through":
                continue
            for start in (False, True):
                terminal = l["stops"][0 if start else -1]
                v = g.xy(terminal["coordinates"]) - origin
                leg = y - v
                if (
                    norm(leg) < 1250
                    or norm(leg) > S["max_outer_radius_m"]
                    or (unit(v) @ unit(leg)) < cos(radians(MAX_TURN_DEG + 15))
                ):
                    continue
                estimate = g.heat(origin + y) / (norm(leg) / 1000) ** 0.5
                options.append((-estimate, code, start, k, terminal, stop))
    used = set()
    targets = set()
    for _, code, start, k, terminal, stop in sorted(options):
        if k in targets or (code, start) in used:
            continue
        old = current[code]
        extra = tie(
            g,
            old,
            line(
                g,
                code + ("A" if start else "B"),
                [terminal, stop],
                pitch=S["suburban_pitch_m"],
            ),
            start,
        )
        extended = (
            splice(code, reverse(extra), old) if start else splice(code, old, extra)
        )
        next_lines = current | {code: extended}
        net = pack(next_lines.values())
        validate(net, g.factor)
        data = g.screen(points(g, net))
        gain = data["people"] - covered["people"]
        row = dict(
            line=code,
            end="start" if start else "end",
            old_terminal=terminal["id"],
            places=[stop["name"]],
            targets=[k],
            km=extra["one_way_km"],
            added_people=round(gain),
            walk_m={k: data["settlement_walk_m"].get(k)},
        )
        audit.append(row)
        if (
            gain / row["km"] < S["minimum_gain_per_km"]
            or k not in data["settlement_walk_m"]
        ):
            row["hold"] = "Low incremental reach or no street walk"
            continue
        current = next_lines
        covered = data
        targets.add(k)
        used.add((code, start))
        if len(used) >= S["maximum_growth_legs"]:
            break
    for tag, keys in PARAM["continuations"].get(g.name, {}).items():
        code, side = tag.split("_")
        start = side == "start"
        parent = current[code]
        terminal = parent["stops"][0 if start else -1]
        places = [next(t for t in g.places if t["id"] == k) for k in keys]
        stops = [target(g, t) for t in places]
        if not all(stops):
            raise ValueError("Review outer access " + tag)
        for t, stop in zip(places, stops, strict=True):
            if t["detail"] == "terminal":
                stop["name"] = g.name + " Airport"
        row = dict(
            line=code,
            end=side,
            old_terminal=terminal["id"],
            places=[s["name"] for s in stops],
            targets=keys,
        )
        audit.append(row)
        extra = tie(
            g,
            parent,
            line(g, tag, [terminal, *stops], pitch=S["suburban_pitch_m"]),
            start,
        )
        joined = (
            splice(code, reverse(extra), parent)
            if start
            else splice(code, parent, extra)
        )
        candidate = current | {code: joined}
        net = pack(candidate.values())
        validate(net, g.factor)
        data = g.screen(points(g, net))
        d = g.walk(points(g, net))
        look = {
            t["id"]: round(float(m), 2)
            for t, m in zip(g.places, d[len(g.pop) :], strict=True)
            if np.isfinite(m)
        }
        gain = data["people"] - covered["people"]
        row.update(
            km=extra["one_way_km"],
            added_people=round(gain),
            walk_m={k: look.get(k) for k in keys},
        )
        if gain / row["km"] < S["minimum_gain_per_km"] or not set(keys) <= look.keys():
            row["hold"] = "Low incremental reach or no street walk"
            continue
        current = candidate
        covered = data
    return list(current.values()), audit


def automatic(g):
    c = json.loads((IQ / g.name / "city.json").read_bytes())["city"]
    n = (
        4
        if c["population"] > 3000000
        else 3 if c["population"] >= S["large_city_population"] else 2
    )
    radius = min(6600, max(2800, 3450 * (c["population"] / 7e5) ** 0.36))
    # Find a walkable hub near residents and activity. Its coordinates need survey.
    cells = np.array(
        [
            (a, b)
            for a in range(-3000, 3001, 500)
            for b in range(-3000, 3001, 500)
            if np.hypot(a, b) <= S["hub_search_m"]
        ]
    )
    origin = max(
        (x for x in cells if g.dry(x) and g.streets.query(x)[0] <= 150),
        key=lambda x: g.heat(x) / (1 + norm(x) / 11000),
    )
    centre = hub(g, "Hub", origin)
    rows, candidates, tried = potential(g, centre, radius, n)
    return centre, rows, radius, candidates, tried


def study(g):
    specific = g.name in CITIES
    if specific:
        centre, rows, radius = fixed(g)
        tried = 0
    else:
        centre, rows, radius, candidates, tried = automatic(g)
    prefix = SPEC[g.name]["prefix"] if specific else ""
    trunks, arms = anchors(g, centre, rows, radius)
    ring = orbital(g, centre, arms, prefix + "O")
    gap = test_gap(g, trunks, ring, centre, prefix + "G")
    options = {"trunks": trunks}
    if ring:
        options["orbital"] = trunks + [ring]
    if gap:
        options["gap"] = trunks + [ring, gap]
    coverage = {k: g.screen(points(g, pack(rows))) for k, rows in options.items()}
    # Keep a simple radial pattern where the ring would add little access. An
    # inherited ring is never compulsory. Engineering eligibility stays separate.
    choice = "trunks"
    if (
        ring
        and (coverage["orbital"]["people"] - coverage["trunks"]["people"])
        / ring["one_way_km"]
        >= S["ring_gain_per_km"]
    ):
        choice = "orbital"
    if (
        gap
        and choice == "orbital"
        and (coverage["gap"]["people"] - coverage["orbital"]["people"])
        / gap["one_way_km"]
        >= S["gap_gain_per_km"]
    ):
        choice = "gap"
    chosen = options[choice]
    if specific:
        # Compare the village continuations to the very same urban station paths.
        central = []
        edge = {x["id"] for x in arms}
        for l in trunks:
            idx = [j for j, x in enumerate(l["stops"]) if x["id"] in edge]
            first, last = idx[0], idx[-1]
            xy = g.xy(l["geometry"])
            a, b = [l["km"][j] for j in (first, last)]
            from shapely.ops import substring

            part = substring(sh.LineString(xy), 1000 * a, 1000 * b)
            central.append(
                dict(
                    l,
                    geometry=g.ll(np.asarray(part.coords)),
                    stops=l["stops"][first : last + 1],
                    km=[v - a for v in l["km"][first : last + 1]],
                    one_way_km=b - a,
                )
            )
        options["core"] = central + chosen[len(trunks) :]
        audit = []
    else:
        options["core"] = chosen
        chosen, audit = reach(g, chosen, candidates, radius, centre)
    boundary = (
        sh.Polygon(g.xy(ring["geometry"]))
        if ring
        else sh.Point(g.xy(centre["coordinates"])).buffer(radius)
    )
    if not boundary.is_valid:
        raise ValueError("Ring geometry " + g.name)
    if not specific and not any("hold" not in z for z in audit):
        raise ValueError("No usable suburban arm " + g.name)
    options["extended"] = chosen
    return (
        options,
        boundary,
        dict(
            core_pattern=choice,
            bearings=tried,
            extends=audit,
            hub=centre,
            radius_m=radius,
        ),
    )


def regrid(g, l):
    """Re-measure every station and the retained path on the same regional grid."""
    from copy import deepcopy

    result = deepcopy(l)
    path = sh.LineString(g.xy(l["geometry"]))
    result["km"] = [
        path.project(sh.Point(g.xy(s["coordinates"]))) / 1000 for s in l["stops"]
    ]
    result["one_way_km"] = path.length / 1000
    return result


def integrate(g, layouts):
    """Join the city services before sizing a single timetable, fleet and depot plan."""
    if g.name != REGION or set(layouts) != set(CITIES):
        raise ValueError("Missing urban network")
    original = {l["code"]: regrid(g, l) for n in CITIES for l in layouts[n]}
    if len(original) != sum(len(v) for v in layouts.values()):
        raise ValueError("Non-unique city code")
    hubs = {SPEC[n]["prefix"]: n for n in CITIES}
    alternatives = {}
    links = {}
    for variant in ("through", "extended"):
        remain = dict(original)
        through = []
        for code, sequence in SPEC["through"].items():
            first, *stops, last = sequence
            a = remain.pop(first)
            b = remain.pop(last)
            middle = [
                local_site(g, key)
                for key in stops
                if variant == "extended" or "Airport" in key
            ]
            trace = line(
                g,
                code,
                [a["stops"][-1], *middle, b["stops"][0]],
                pitch=S["suburban_pitch_m"],
            )
            begin = np.diff(g.xy(a["geometry"][-2:]), axis=0)[0]
            end = np.diff(g.xy(b["geometry"][:2]), axis=0)[0]
            trace = smooth(g, trace, begin, end)
            service = splice(code, a, trace, b)
            if variant == "extended":
                links[code] = dict(
                    urban_lines=[first, last],
                    town_platforms=[s["id"] for s in trace["stops"][1:-1]],
                    from_m=a["one_way_km"] * 1000,
                    to_m=(a["one_way_km"] + trace["one_way_km"]) * 1000,
                )
            through.append(service)
        combined = through + list(remain.values())
        net = pack(combined)
        validate(net, g.factor)
        if set(pack(original.values())["stations"]) - set(net["stations"]):
            raise ValueError("Dropped urban station")
        if {
            tuple(sorted(hubs[i] for i in net["lines"][k]["station_ids"] if i in hubs))
            for k in links
        } != {
            tuple(sorted(z)) for z in combinations(CITIES, 2)
        } and variant == "extended":
            raise ValueError("A pair of centres lacks a through service")
        alternatives[variant] = combined
    from .regional_access import variants

    alternatives["villages"] = alternatives.pop("extended")
    revised, links, moves = variants(
        g, alternatives["villages"], original, links, SPEC["intermediate"]
    )
    alternatives.update(revised)
    rings = [
        (
            sh.Polygon(g.xy(original[SPEC[n]["prefix"] + "O"]["geometry"]))
            if SPEC[n]["prefix"] + "O" in original
            else sh.Point(g.xy(SPEC[n]["hub"])).buffer(SPEC[n]["boundary_m"])
        )
        for n in CITIES
    ]
    return (
        alternatives,
        sh.union_all(rings),
        dict(
            joins=links,
            station_trials=moves,
            urban_candidates={n: pack(layouts[n])["candidate_id"] for n in CITIES},
            through_pairs=3,
        ),
    )
