"""Desktop diversions around mapped sensitive land. Never a clearance decision."""

from collections import defaultdict
from copy import deepcopy
from heapq import heappush, heappop
from itertools import pairwise
import numpy as np
import shapely as sh
from shapely.ops import substring, nearest_points

from .survey import PARAM
from .corridors import pack, validate, holistic_network, S


def protected(g):
    if hasattr(g, "avoid"):
        return g.avoid
    land = []
    air = []
    for h, (tag, ref, kind) in zip(g.index.geometries, g.features, strict=True):
        if tag != "B" or kind + "_m" not in PARAM["avoidance"]:
            continue
        pad = PARAM["avoidance"][kind + "_m"]
        (air if kind in ("runway", "taxiway", "apron") else land).append(
            h.buffer(pad, quad_segs=6)
        )
    # Close small gaps and islands inside airfields. Retain a landside road
    # corridor between separate runways where the buffered map permits one.
    airfield = sh.union_all(air).buffer(40).buffer(-40)
    areas = land + [
        sh.Polygon(a.exterior)
        for a in sh.get_parts(airfield)
        if a.geom_type == "Polygon"
    ]
    g.avoid = sh.STRtree(list(sh.get_parts(sh.union_all(areas))))
    return g.avoid


def clear(index, shape, pad=0.0):
    return not len(index.query(shape, predicate="dwithin", distance=pad))


def detour(index, x, y, *, orbital):
    """Find a short visibility path with progressively smaller margins at pinch points."""
    chord = sh.LineString([x, y])
    if clear(index, chord):
        return [x, y]
    nearby = list(index.query(chord, predicate="dwithin", distance=3000))
    # Keep an orbital and a crossing trunk on distinct alignments.
    for pad in ((230, 110, 45, 12) if orbital else (175, 78, 26, 5)):
        coords = [x, y]
        for j in sorted(nearby):
            geom = index.geometries[j].buffer(pad, quad_segs=4).simplify(pad * 0.20)
            for poly in sh.get_parts(geom):
                if poly.geom_type == "Polygon":
                    coords.extend(poly.exterior.coords[:-1])
        nodes = np.asarray(coords)
        cost = {0: 0.0}
        prev = {}
        queue = [(0.0, 0)]
        visited = set()
        while queue:
            _, i = heappop(queue)
            if i in visited:
                continue
            visited.add(i)
            if i == 1:
                route = [1]
                while route[-1]:
                    route.append(prev[route[-1]])
                return nodes[route[::-1]].tolist()
            length = np.linalg.norm(nodes - nodes[i], axis=1)
            order = np.argsort(length + np.linalg.norm(nodes - y, axis=1))
            for j in order:
                if j in visited or length[j] < 0.1:
                    continue
                d = cost[i] + length[j] + 20
                if d >= cost.get(j, np.inf):
                    continue
                if clear(index, sh.LineString([nodes[i], nodes[j]])):
                    prev[j] = i
                    cost[j] = d
                    heappush(queue, (d + np.linalg.norm(nodes[j] - y), int(j)))
    raise ValueError("No diversion in the mapped corridor")


def relax(index, vertices):
    xy = np.array(vertices)
    for _ in range(3):
        new = [xy[0]]
        for a, b, c in zip(xy, xy[1:], xy[2:]):
            step = min(0.28, 240 / max(np.linalg.norm(a - b), np.linalg.norm(c - b)))
            p = b + (a - b) * step
            q = b + (c - b) * step
            if clear(index, sh.LineString([p, q])):
                new.extend([p, q])
            else:
                new.append(b)
        new.append(xy[-1])
        xy = np.array(new)
    return xy


def around(g, lines, *, refine_lines=True):
    """Preserve exact transfers. Search moves only where the mapped trace conflicts."""
    from .curves import refine, gauge
    from .survey import REGION

    index = protected(g)
    realign = PARAM["realign"].get(g.name, {})
    positions = {}
    moves = {}
    for s in pack(lines)["stations"].values():
        p = g.xy(s["coordinates"])
        positions[s["id"]] = p
    for key, p in positions.items():
        if key in realign and np.linalg.norm(g.xy(realign[key]) - p) > 0.01:
            q = g.xy(realign[key])
            if not (
                g.dry(q)
                and clear(index, sh.Point(q), 20)
                and g.streets.query(q)[0] <= PARAM["access"]["street_join_m"]
            ):
                raise ValueError("Recheck alternate entrance " + key)
            moves[key] = dict(
                metres=round(float(np.linalg.norm(q - p))),
                before=g.ll(p),
                after=realign[key],
            )
            positions[key] = q
            continue
        if (
            clear(index, sh.Point(p), 20)
            and g.dry(p)
            and g.streets.query(p)[0] <= PARAM["access"]["street_join_m"]
        ):
            continue
        choices = []
        for width in (260, 750, 1600, 3400):
            ids = g.streets.query_ball_point(p, width)
            ids.sort(key=lambda i: np.linalg.norm(g.streets.data[i] - p))
            for i in ids:
                xy = g.streets.data[i]
                if (
                    clear(index, sh.Point(xy), 80)
                    and g.dry(xy)
                    and min(
                        (
                            np.linalg.norm(q - xy)
                            for k, q in positions.items()
                            if k != key
                        ),
                        default=1000,
                    )
                    >= S["minimum_interval_m"]
                ):
                    choices.append(xy)
                    break
            if choices:
                break
        if not choices:
            raise ValueError("Survey another route to " + key)
        new = choices[0]
        moves[key] = dict(
            metres=round(float(np.linalg.norm(new - p))),
            before=g.ll(p),
            after=g.ll(new),
        )
        positions[key] = new
    changed = []
    audit = []
    for item in lines:
        l = deepcopy(item)
        code = l["code"]
        points = g.xy(l["geometry"])
        path = sh.LineString(points)
        crossings = len(index.query(path, predicate="intersects"))
        calls = l["stops"] + ([l["stops"][0]] if l["loop"] else [])
        if not crossings and not any(x["id"] in moves for x in calls):
            changed.append(l)
            continue
        run = []
        indices = []
        routed = 0
        chain = l["km"] + ([l["one_way_km"]] if l["loop"] else [])
        for j, (s, t) in enumerate(pairwise(calls)):
            p = positions[s["id"]]
            q = positions[t["id"]]
            old = np.array(substring(path, chain[j] * 1000, chain[j + 1] * 1000).coords)
            # A floating point cut at an exact vertex can yield two copies.
            old = old[np.r_[True, np.linalg.norm(np.diff(old, axis=0), axis=1) > 0.001]]
            old[0] = p
            old[-1] = q
            if (
                s["id"] in moves
                or t["id"] in moves
                or not clear(index, sh.LineString(old))
            ):
                old = relax(index, detour(index, p, q, orbital=l["loop"]))
                routed += 1
            indices.append(len(run))
            run.extend(old[:-1])
        indices.append(len(run))
        run.append(positions[calls[-1]["id"]])
        coords = g.ll(run)
        for s, i in zip(calls, indices, strict=True):
            if s["id"] in moves:
                s["coordinates"] = moves[s["id"]]["after"]
            coords[i] = s["coordinates"]
        if g.name == "Baghdad":
            track = holistic_network.Track(coords)
            chain = track.chainage / 1000
        else:
            chain = (
                np.r_[
                    0, np.cumsum(np.linalg.norm(np.diff(g.xy(coords), axis=0), axis=1))
                ]
                / 1000
            )
        l.update(
            geometry=coords,
            km=chain[indices[: len(l["stops"])]].tolist(),
            one_way_km=float(chain[-1]),
        )
        if not sh.LineString(g.xy(coords)).is_simple:
            # Retry the orbital without an intermediate infill station if a
            # displaced call would force it to double back. Transfers stay.
            shared = pack(lines)["stations"]
            for j, s in enumerate(item["stops"]):
                key = s["id"]
                if not (
                    l["loop"]
                    and j > 0
                    and key in moves
                    and len(shared[key]["lines"]) == 1
                    and not s["source"]
                ):
                    continue
                shortlist = deepcopy(lines)
                retry = next(x for x in shortlist if x["code"] == code)
                del retry["km"][j], retry["stops"][j]
                try:
                    result, details = around(g, shortlist, refine_lines=refine_lines)
                    details.setdefault("omitted_infill", []).append(key)
                    return result, details
                except ValueError:
                    continue
            raise ValueError(("Folded trace", code, list(moves)))
        if not clear(index, sh.LineString(g.xy(coords))):
            raise ValueError("Unresolved land " + code)
        audit.append(
            dict(
                line=code,
                protected_areas=crossings,
                remapped_legs=routed,
                old_km=path.length / 1000,
                new_km=l["one_way_km"],
            )
        )
        changed.append(l)
    refinements = []
    if g.name != REGION:
        changed_codes = {r["line"] for r in audit}
        for j, item in enumerate(changed):
            radius, turn = gauge(g.xy(item["geometry"]), item["loop"])
            if item["code"] in changed_codes or (
                refine_lines
                and (turn > 10 or radius < PARAM["alignment"]["target_radius_m"])
            ):
                changed[j], record = refine(g, index, item)
                refinements.append(record)
    validate(pack(changed), g.factor)
    return changed, dict(changed=audit, station_moves=moves, refinements=refinements)


def conflicts(g, net):
    avoid = protected(g)
    return [
        k
        for k, l in net["lines"].items()
        if not clear(avoid, sh.LineString(g.xy(l["geometry"])))
    ]
