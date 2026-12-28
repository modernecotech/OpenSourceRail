"""Candidate construction for the Iraqi metropolitan comparison.

Station IDs identify exact shared sites. A geometric crossing alone provides no
transfer. Intermediate platforms use measured chainage on the actual trace.
"""

from collections import defaultdict
from copy import deepcopy
from itertools import pairwise, combinations
from math import ceil, cos, sin, radians
import json

import numpy as np
import shapely as sh
from shapely.ops import substring
from scipy.spatial import cKDTree
from cities.Baghdad import third_ring_study, holistic_network
from engineering.station_rail.common import identity
from .survey import A, PARAM, ROOT, IQ

S = PARAM["search"]


def site(g, key, xy, label=None, source=None):
    return dict(id=key, coordinates=g.ll(xy), name=label or key, source=source)


def target(g, row):
    p = g.snap(row["xy"], S["town_join_m"])
    if p is not None:
        return site(g, row["id"], p, row["label"], row["id"])


def intermediate(g, a, b, pitch):
    """Move a trial stop along the straight arm for a short street connection."""
    length = float(np.linalg.norm(b - a))
    count = max(1, round(length / pitch), ceil(length / S["gap_review_m"]))
    step = length / count
    for i in range(1, count):
        band = min(0.45 * (step - S["minimum_interval_m"]), 640)
        trial = np.linspace(i * step - band, i * step + band, 23)
        coords = a + (b - a) * trial[:, None] / length
        join = g.streets.query(coords)[0]
        eligible = [
            j
            for j, d in enumerate(join)
            if d <= A["street_join_m"] and g.dry(coords[j])
        ]
        if not eligible:
            # A lateral move becomes an explicit new station and changes the route.
            p = g.snap(coords[len(coords) // 2], 420)
            if p is not None:
                yield p
            continue
        choice = max(
            eligible,
            key=lambda j: (
                g.heat(coords[j])
                / (1 + join[j] / 500)
                / (1 + abs(trial[j] / step - i)),
                -join[j],
            ),
        )
        yield coords[choice]


def infill(g, code, stops):
    """Test a mid-gap station against the walks from the neighbouring calls."""
    from .survey import REGION, CITIES

    if g.name not in (*CITIES, REGION):
        return stops
    out = []
    for j, (left, right) in enumerate(pairwise(stops)):
        out.append(left)
        a, b = g.xy([left["coordinates"], right["coordinates"]])
        length = float(np.linalg.norm(b - a))
        if length <= S["gap_review_m"]:
            continue
        trim = S["infill_separation_m"] / length
        trial = np.linspace(trim, 1 - trim, 101)
        points = a + trial[:, None] * (b - a)
        joins = g.streets.query(points)[0]
        choices = sorted(
            (
                (-g.heat(p) / (1 + abs(0.5 - t)), i)
                for i, (p, t, z) in enumerate(zip(points, trial, joins, strict=True))
                if z <= A["street_join_m"] and g.dry(p)
            )
        )
        if not choices:
            continue
        current = g.screen([a, b])
        tested = []
        best = None
        for _, i in choices:
            p = points[i]
            if any(np.linalg.norm(p - q) < 350 for q in tested):
                continue
            tested.append(p)
            proposed = g.screen([a, p, b])
            added = proposed["people"] - current["people"]
            places = (
                proposed["settlement_walk_m"].keys()
                - current["settlement_walk_m"].keys()
            )
            if added >= S["infill_walkers"] or (
                places and added >= S["infill_settlement_walkers"]
            ):
                if best is None or best[0] < added:
                    best = (added, site(g, f"{code}-V{j+1:02}", p))
            if len(tested) >= S["infill_locations"]:
                break
        if best:
            out.append(best[1])
    return out + stops[-1:]


def line(g, code, anchors, *, loop=False, role="through", pitch=None):
    """Interpolate between explicit shared stations, with no fictional detour factor."""
    stops = []
    seq = anchors + ([anchors[0]] if loop else [])
    for a, b in pairwise(seq):
        stops.append(a)
        x, y = g.xy([a["coordinates"], b["coordinates"]])
        if np.linalg.norm(y - x) < S["minimum_interval_m"] - 1e-6:
            raise ValueError((code, a["name"], b["name"], "short leg"))
        for p in intermediate(g, x, y, pitch or S["urban_pitch_m"]):
            stops.append(site(g, f"{code}-{len(stops):03d}", p))
    if not loop:
        stops.append(seq[-1])
        stops = infill(g, code, stops)
    pts = [s["coordinates"] for s in stops + ([stops[0]] if loop else [])]
    chain = (
        np.r_[0, np.cumsum(np.linalg.norm(np.diff(g.xy(pts), axis=0), axis=1))] / 1000
    )
    return dict(
        code=code,
        role=role,
        geometry=pts,
        loop=loop,
        one_way_km=float(chain[-1]),
        stops=stops,
        km=chain[: len(stops)].tolist(),
    )


def reverse(l):
    if l["loop"]:
        raise ValueError("Only open lines may be joined")
    return dict(
        l,
        geometry=l["geometry"][::-1],
        stops=l["stops"][::-1],
        km=[l["one_way_km"] - x for x in l["km"][::-1]],
    )


def splice(code, *lines):
    out = deepcopy(lines[0])
    if out["loop"]:
        raise ValueError("Cannot extend a ring")
    for x in lines[1:]:
        if (
            x["loop"]
            or out["stops"][-1] != x["stops"][0]
            or out["geometry"][-1] != x["geometry"][0]
        ):
            raise ValueError(
                "Through working must share one physical platform at the join"
            )
        out["km"].extend(out["one_way_km"] + v for v in x["km"][1:])
        out["stops"].extend(x["stops"][1:])
        out["geometry"].extend(x["geometry"][1:])
        out["one_way_km"] += x["one_way_km"]
    out.update(code=code, role="through")
    return out


def pack(lines):
    """Convert only complete, connected services to the common Baghdad layout."""
    stations, services = {}, {}
    for item in lines:
        code = item["code"]
        ids = []
        if code in services:
            raise ValueError("Repeated line")
        for s in item["stops"]:
            stop = s["id"]
            if stop in ids:
                raise ValueError("Repeated station on line " + code)
            ids.append(stop)
            stations.setdefault(stop, dict(s, lines=[]))
            if stations[stop]["coordinates"] != s["coordinates"]:
                raise ValueError("Interchange disagreement")
            stations[stop]["lines"].append(code)
        services[code] = dict(
            geometry=item["geometry"],
            station_ids=ids,
            station_chainage_km=dict(zip(ids, item["km"], strict=True)),
            loop=item["loop"],
            one_way_km=item["one_way_km"],
            service_role=item["role"],
        )
    net = dict(
        stations=stations,
        lines=services,
        transfers=[
            dict(id=k, station_ids=[k], lines=x["lines"])
            for k, x in stations.items()
            if len(x["lines"]) > 1
        ],
    )
    net["candidate_id"] = route_id(services)
    return net


def route_id(services):
    return (
        "iraq-route-"
        + identity(
            {
                k: {
                    f: v[f]
                    for f in ("geometry", "station_ids", "loop", "station_chainage_km")
                }
                for k, v in services.items()
            }
        )[:18]
    )


def route_graph(net):
    links = {k: {k} for k in net["lines"]}
    for s in net["stations"].values():
        for k in s["lines"]:
            links[k].update(s["lines"])

    def via(source, changes):
        seen = set(source)
        for _ in range(changes):
            seen.update(set().union(*(links[k] for k in seen)))
        return seen

    if len(via([next(iter(links))], len(links))) != len(links):
        raise ValueError("Disconnected lines")
    return via


def validate(net, scale):
    lines = net["lines"]
    if route_id(lines) != net["candidate_id"]:
        raise ValueError("Route identity")
    members = defaultdict(list)
    for k, l in lines.items():
        if (
            len(set(l["station_ids"])) != len(l["station_ids"])
            or set(l["station_ids"]) != l["station_chainage_km"].keys()
        ):
            raise ValueError("Duplicated or missing call")
        for key in l["station_ids"]:
            members[key].append(k)
    if dict(members) != {k: v["lines"] for k, v in net["stations"].items()}:
        raise ValueError("Inconsistent transfer")
    expected = [
        dict(id=k, station_ids=[k], lines=v["lines"])
        for k, v in net["stations"].items()
        if len(v["lines"]) > 1
    ]
    if net["transfers"] != expected:
        raise ValueError("Invalid shared station register")
    points = {k: np.array(x["coordinates"]) * scale for k, x in net["stations"].items()}
    walks = route_graph(net)
    limit = 0
    traces = []
    issues = []
    for code, l in lines.items():
        xy = np.array(l["geometry"]) * scale
        path = sh.LineString(xy)
        if (
            not path.is_simple
            or np.any(np.linalg.norm(np.diff(xy, axis=0), axis=1) < 0.001)
            or abs(path.length - l["one_way_km"] * 1000) > 0.001
        ):
            raise ValueError("Geometry mismatch " + code)
        ids = l["station_ids"]
        km = [l["station_chainage_km"][k] for k in ids]
        if (
            len(ids) < 2
            or abs(km[0]) > 1e-7
            or bool(l["loop"]) != path.is_closed
            or (not l["loop"] and abs(km[-1] - l["one_way_km"]) > 1e-7)
        ):
            raise ValueError("Endpoints " + code)
        legs = np.diff(km + ([l["one_way_km"]] if l["loop"] else [])) * 1000
        if min(legs) <= 0:
            raise ValueError("Unordered stops " + code)
        if min(legs) < S["minimum_interval_m"] - 1e-4:
            issues.append(
                dict(
                    line=code,
                    shortest_gap_m=round(float(min(legs)), 1),
                    gaps_below_screen=int(sum(legs < S["minimum_interval_m"])),
                )
            )
        for key, m in zip(ids, km, strict=True):
            if path.interpolate(m * 1000).distance(sh.Point(points[key])) > 0.25:
                raise ValueError("Off route " + key)
        if max(legs) > S["gap_review_m"]:
            issues.append(
                dict(
                    line=code,
                    longest_gap_m=round(float(max(legs))),
                    gaps_over_screen=int(sum(legs > S["gap_review_m"])),
                )
            )
        if len(walks([code], 2)) < len(lines):
            limit += 1
        for other in traces:
            if path.intersection(other).length > 0.05:
                raise ValueError("Repeated guideway " + code)
        traces.append(path)
    return dict(connected=True, lines_outside_two_changes=limit, stop_gaps=issues)


def points(g, net):
    return g.xy([s["coordinates"] for s in net["stations"].values()])


def baghdad_core():
    d = json.loads((ROOT / "cities/Baghdad/metropolitan-network.json").read_bytes())
    net = d["network"]
    if net.get("station_site_links"):
        raise ValueError("Check walking interchanges")
    result = []
    for k, l in net["lines"].items():
        ids = l["station_ids"]
        stops = [
            dict(
                id=s,
                coordinates=net["stations"][s]["coordinates"],
                name=net["stations"][s]["name"],
                source=net["candidate_id"],
            )
            for s in ids
        ]
        result.append(
            dict(
                code=k,
                geometry=l["geometry"],
                stops=stops,
                km=[l["station_chainage_km"][s] for s in ids],
                one_way_km=l["one_way_km"],
                loop=l["loop"],
                role=(
                    "orbital"
                    if l["loop"]
                    else ("urban-gap" if k == "U01" else "through")
                ),
            )
        )
    if holistic_network.validate(pack(result)) != net["topology"]:
        raise ValueError("Core topology")
    return result, d


def extend_baghdad(g, core):
    towns = {x["id"]: x for x in g.towns}
    baseline = pack(core)
    boundary = third_ring_study._suburban_metrics(baseline)
    current = {l["code"]: l for l in core}
    eligible = g.screen(points(g, baseline))
    audit = []
    for slot, ids in PARAM["baghdad_extensions"].items():
        key, side = slot.split("_")
        start = side == "start"
        parent = current[key]
        origin = parent["stops"][0 if start else -1]
        row = dict(
            line=key,
            end=side,
            old_terminal=origin["id"],
            places=[towns[k]["label"] for k in ids],
            targets=ids,
        )
        audit.append(row)
        destinations = [target(g, towns[k]) for k in ids]
        if not all(destinations):
            row["hold"] = "No mapped terminal entrance"
            continue
        part = line(g, slot, [origin, *destinations], pitch=S["suburban_pitch_m"])
        part = tie(g, parent, part, start)
        # Route only the new arm around sensitive sites. Re-fairing the
        # full line after splicing would also move the common contour.
        from .avoidance import around

        pair = parent["geometry"][:2][::-1] if start else parent["geometry"][-2:]
        part["start_direction"] = np.diff(g.xy(pair), axis=0)[0].tolist()
        (part,), row["diversions"] = around(g, [part], refine_lines=False)
        part.pop("start_direction")
        trial = (
            splice(key, reverse(part), parent) if start else splice(key, parent, part)
        )
        mapped = holistic_network.Track(trial["geometry"]).km
        if abs(mapped - trial["one_way_km"]) > 1e-7:
            raise ValueError("Bad endpoint")
        trial["km"][-1] = trial["one_way_km"] = mapped
        net = pack((current | {key: trial}).values())
        measure = third_ring_study._suburban_metrics(net)
        if measure != boundary:
            row["hold"] = (
                "Moved contour access or introduced prolonged parallel running"
            )
            continue
        validate(net, g.factor)
        holistic_network.validate(net)
        reach = g.screen(points(g, net))
        gain = reach["people"] - eligible["people"]
        row.update(
            km=part["one_way_km"],
            added_people=round(gain),
            walk_m={k: reach["settlement_walk_m"].get(k) for k in ids},
        )
        if (
            gain / part["one_way_km"] < S["minimum_gain_per_km"]
            or None in row["walk_m"].values()
        ):
            row["hold"] = (
                "Insufficient incremental street reach or unconfirmed town walk"
            )
            continue
        current[key] = trial
        eligible = reach
    return list(current.values()), audit, boundary


def smooth(g, l, start=None, end=None):
    """Provide straight platform zones and easing between the initial GIS anchors.

    The cubic is only a plan trace. Record minimum local radius independently.
    Preserve every station, and at a retained connection use the original tangent.
    """
    raw = g.xy([s["coordinates"] for s in l["stops"]])
    is_loop = l["loop"]
    p = np.vstack((raw, raw[0])) if is_loop else raw
    unit = lambda v: v / np.linalg.norm(v)
    u = np.array([unit(v) for v in np.diff(p, axis=0)])
    ends = unit(u[-1] + u[0]) if is_loop else None
    tangents = [ends if is_loop else (u[0] if start is None else unit(start))]
    tangents.extend(unit(a + b) for a, b in pairwise(u))
    tangents.append(ends if is_loop else (u[-1] if end is None else unit(end)))
    path = [p[0]]
    indices = [0]
    for j, (a, b) in enumerate(pairwise(p)):
        f, h = tangents[j : j + 2]
        d = np.linalg.norm(b - a)
        if d < 500 or min(h @ u[j], f @ u[j]) < -0.05:
            raise ValueError((l["code"], "Reversing or short connection", j, d))
        if max(np.linalg.norm(f - u[j]), np.linalg.norm(h - u[j])) > 1e-6:
            x = a + 90 * f
            y = b - 90 * h
            path.append(x)
            c1 = x + f * (d - 180) / 3
            c2 = y - h * (d - 180) / 3
            for t in np.linspace(0, 1, ceil(d / 65) + 1)[1:-1]:
                path.append(
                    (1 - t) ** 3 * x
                    + 3 * t * (1 - t) ** 2 * c1
                    + 3 * t * t * (1 - t) * c2
                    + t**3 * y
                )
            path.append(y)
        path.append(b)
        indices.append(len(path) - 1)
    pts = g.ll(path)
    for j, i in enumerate(indices):
        pts[i] = l["stops"][j % len(raw)]["coordinates"]
    chain = (
        np.r_[0, np.cumsum(np.linalg.norm(np.diff(g.xy(pts), axis=0), axis=1))] / 1000
    )
    return dict(
        l,
        geometry=pts,
        km=chain[indices[: len(raw)]].tolist(),
        one_way_km=float(chain[-1]),
    )


def tie(g, l, tail, at_start=False):
    """Ease out of the previous terminus without changing its existing approach."""
    pair = l["geometry"][:2][::-1] if at_start else l["geometry"][-2:]
    return smooth(g, tail, start=np.diff(g.xy(pair), axis=0)[0])
