"""Rebuild the sponsor's union of walking and feeder catchments using pinned GIS.

Adapted from the 29 December screen.py. Use a road graph only for the minibus.
Walk the last 350 m over the full pedestrian graph. Each layout is independent.
A drawn return on the same streets is a hypothesis subject to the flags below.
"""

import gc
import gzip
import heapq
import json
import os
import sys
import tempfile
from collections import defaultdict
from itertools import pairwise
from types import SimpleNamespace

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.sparse import csr_matrix
from engineering.performance import run_reserved_command
from engineering.station_rail.common import identity
from . import geography as geo, survey, inputs
from .feeder_inputs import (
    STREET,
    SNAPSHOT,
    LICENCE,
    stamp,
    layouts,
    smaller_layouts,
    CYCLE,
    DUTY,
)

POP = survey.ROOT / "build/irc/investor"
LIMIT = STREET["max_one_way_m"]
WALK = STREET["walk_pickup_m"]


def restrictions():
    """Screen for map warnings. Absence of a tag never proves road access."""
    import osmium

    src = survey.paths(POP)[0]
    if survey.checksum(src) != survey.PARAM["inputs"]["osm_sha256"]:
        raise ValueError("Street source changed")
    ways = defaultdict(set)
    barriers = set()
    directions = {}

    class Handler(osmium.SimpleHandler):
        def node(self, n):
            if n.tags.get("barrier") not in (None, "no", "entrance"):
                barriers.add(n.id)

        def way(self, w):
            tags = w.tags
            if not tags.get("highway"):
                return
            if (
                tags.get("oneway") not in (None, "no", "false", "0")
                or tags.get("junction") in ("roundabout", "circular")
                or any(
                    k in tags
                    for k in ("oneway:bus", "oneway:conditional", "oneway:psv")
                )
            ):
                ways[w.id].add("direction")
                direction = tags.get(
                    "oneway", "yes" if tags.get("junction") == "roundabout" else ""
                )
                if any(
                    k in tags
                    for k in ("oneway:bus", "oneway:conditional", "oneway:psv")
                ):
                    direction = "unknown"
                directions[w.id] = {"yes": 1, "true": 1, "1": 1, "-1": -1}.get(
                    direction, 0
                )
            if any(
                tags.get(k) not in (None, "yes", "designated", "permissive", "public")
                for k in (
                    "motor_vehicle",
                    "motorcar",
                    "vehicle",
                    "access",
                    "bus",
                    "psv",
                    "motor_vehicle:conditional",
                    "access:conditional",
                )
            ):
                ways[w.id].add("access")

        def relation(self, rel):
            if rel.tags.get("type") == "restriction":
                for member in rel.members:
                    if member.type == "w":
                        ways[member.ref].add("turn review")

    Handler().apply_file(str(src))
    return ways, barriers, directions


def road_checks(nodes, motor, flags, step, directions, road):
    """Match the sorted links and subdivision convention of geography.graph."""
    xy = np.asarray(nodes)
    edges = np.array(sorted(motor), dtype=int)
    a, b = edges.T
    splits = np.maximum(
        1, np.ceil(np.linalg.norm(xy[a] - xy[b], axis=1) / step).astype(int)
    )
    ends = np.cumsum(splits - 1)

    def issues(path):
        found = set()
        for x, y in pairwise(path):
            mid = max(x, y) - len(xy)
            if mid >= 0:
                key = tuple(edges[np.searchsorted(ends, mid, side="right")])
            else:
                key = min(x, y), max(x, y)
            found.update(flags.get(key, ()))
        return sorted(found)

    src, dst = [], []
    for i, (x, y) in enumerate(edges):
        pair = x, y
        issue = flags.get(pair)
        if issue and issue != {"direction"}:
            continue
        sign = directions.get(pair, 0) if issue else None
        if sign == 0:
            continue
        start = len(xy) + (ends[i - 1] if i else 0)
        end = len(xy) + ends[i]
        for a, b in pairwise([x, *range(start, end), y]):
            if sign != -1:
                src.append(a)
                dst.append(b)
            if sign != 1:
                src.append(b)
                dst.append(a)
    directed = csr_matrix(
        (np.asarray(road[src, dst]).ravel(), (src, dst)), shape=road.shape
    )
    return issues, directed


def make_graph(name, ways, barriers, permissions):
    """Reproduce the access screen and retain a separate two-direction test."""
    flags = defaultdict(set)
    directions = {}
    centre = np.array(survey.centre(name))
    scale = np.array(survey.scale(name))
    ll = lambda x: np.asarray(x) / scale + centre
    xy = lambda x: (np.asarray(x) - centre) * scale
    ids, nodes, foot, motor = {}, [], set(), set()
    for row in survey.layers(name):
        if row[0] != "R" or not row[4]:
            continue
        way = []
        for node, p in zip(row[4], xy(row[3]), strict=True):
            if node not in ids:
                ids[node] = len(nodes)
                nodes.append(p)
            way.append(ids[node])
        edges = [(min(a, b), max(a, b)) for a, b in pairwise(way) if a != b]
        foot.update(edges)
        if row[2] in STREET["roads"]:
            motor.update(edges)
            if warnings := ways.get(row[1]):
                for edge in edges:
                    flags[edge].update(warnings)
                if row[1] in permissions:
                    for a, b in pairwise(way):
                        edge = min(a, b), max(a, b)
                        sign = permissions[row[1]] * (1 if a < b else -1)
                        directions[edge] = (
                            sign if directions.get(edge, sign) == sign else 0
                        )
            for pos, (one, two) in enumerate(pairwise(row[4])):
                if one in barriers or two in barriers:
                    a, b = way[pos : pos + 2]
                    flags[min(a, b), max(a, b)].add("barrier")
    del ids
    matrix, tree = geo.graph(nodes, foot, survey.A["street_sample_m"])
    del foot
    road, rt = geo.graph(nodes, motor, survey.A["street_sample_m"])
    actual = len(nodes)
    issues, directed = road_checks(
        nodes, motor, flags, survey.A["street_sample_m"], directions, road
    )
    del nodes, motor
    # Road subdivision points are also walk vertices. Exclude isolated road nodes.
    good = np.flatnonzero(np.diff(road.indptr) > 0)
    road = road[good, :][:, good].tocsr()
    directed = directed[good, :][:, good].tocsr()
    # A closed duty requires a way out and a way back in the same component.
    _, component = connected_components(directed, directed=True, connection="strong")
    valid = np.bincount(component)[component] > 1
    roadxy = rt.data[good]
    roadtree = cKDTree(roadxy)
    delta, footnode = tree.query(roadxy)
    if delta.max() >= 1e-4:
        raise ValueError("Road vertex missing from pedestrian network")
    coords, pop = geo.population(survey.bounds(name), survey.paths(POP)[1])
    pixels = xy(coords)
    join, near = tree.query(pixels)
    homes = cKDTree(pixels)
    # Reuse the exact walk-union implementation and station connector rules.
    g = SimpleNamespace()
    g.matrix, g.streets, g.near, g.join, g.points = matrix, tree, near, join, pixels

    def walking(points):
        return geo.Area.walk(g, xy(points))

    def station_entry(point):
        join_limit = survey.A["street_join_m"]
        gap, entrance = tree.query(point)
        if gap > join_limit:
            return None
        local = np.sort(tree.query_ball_point(point, join_limit + 1))
        nearby = np.asarray(roadtree.query_ball_point(point, join_limit), dtype=int)
        nearby = nearby[valid[nearby]]
        if not len(nearby):
            return None
        walks = dijkstra(
            matrix[local, :][:, local],
            indices=int(np.searchsorted(local, entrance)),
            limit=join_limit,
        )
        access = gap + walks[np.searchsorted(local, footnode[nearby])]
        pick = np.argmin(access)
        if access[pick] > join_limit:
            return None
        return access[pick], nearby[pick]

    def candidates(site, check):
        point = xy(site)
        if check:
            match = station_entry(point)
            if match is None:
                return [], "no return road within station walk"
            off, start = match
        else:
            off, start = roadtree.query(point)
            if off > survey.A["street_join_m"]:
                return [], "road beyond station join"
        source = roadxy[start]
        sub = np.array(roadtree.query_ball_point(source, LIMIT + 1))
        x = int(np.flatnonzero(sub == start)[0])
        roads = (directed if check else road)[sub, :][:, sub].tocsr()

        def paths(graph):
            return dijkstra(graph, indices=x, return_predecessors=True, limit=LIMIT)

        dist, prev = paths(roads)
        eligible = (dist >= STREET["min_one_way_m"]) & (dist <= LIMIT)
        if check:
            back, rev = paths(roads.T.tocsr())
            eligible &= (back <= LIMIT) & (good[sub] < actual)
            eligible &= (
                np.linalg.norm(roadxy[sub] - source, axis=1)
                >= STREET["terminal_radius_m"]
            )
        ends = np.flatnonzero(eligible)
        if not len(ends):
            return [], "no road pair in range" if check else "road too short"
        offsets = roadxy[sub[ends]] - source
        sectors = (
            np.floor(
                (np.arctan2(offsets[:, 1], offsets[:, 0]) + np.pi)
                * STREET["sectors"]
                / (2 * np.pi)
            ).astype(int)
            % STREET["sectors"]
        )
        reach = LIMIT + WALK + 1
        h = np.array(homes.query_ball_point(source, reach), int)
        h = h[join[h] <= survey.A["street_join_m"]]
        if not len(h):
            return [], "no reachable homes"
        local = np.sort(tree.query_ball_point(source, reach))
        region = matrix[local, :][:, local].tocsr()
        index = np.searchsorted(local, near[h])
        inside = local[np.minimum(index, len(local) - 1)] == near[h]
        h, index = h[inside], index[inside]

        def leg(v, dist, prev):
            length = dist[v]
            seq = []
            while v >= 0:
                seq.append(v)
                v = prev[v]
            seq.reverse()
            verts = sub[seq]
            pickup = [
                verts[np.argmin(abs(dist[seq] - d))]
                for d in np.arange(
                    STREET["pickup_step_m"], length, STREET["pickup_step_m"]
                )
            ]
            if (
                not pickup
                or np.linalg.norm(roadxy[pickup[-1]] - roadxy[verts[-1]])
                > STREET["end_walk_m"]
            ):
                pickup.append(verts[-1])
            return verts, pickup

        def served(pickup):
            origins = np.searchsorted(local, footnode[pickup])
            walking = dijkstra(region, indices=origins, min_only=True, limit=WALK)
            return walking[index] + join[h] <= WALK

        result = []
        for sector in sorted(set(sectors)):
            e = ends[sectors == sector]
            default = int(e[np.argmax(dist[e])])
            choices = [default]
            if check:
                choices = []
                # Prefer distant endpoints with short return trips. Also try
                # nearer ones by sector to avoid missing short viable duties.
                radial = np.linalg.norm(roadxy[sub[e]] - source, axis=1)
                for km in STREET["search_km"]:
                    ok = np.flatnonzero(np.maximum(dist[e], back[e]) <= km * 1000)
                    if len(ok):
                        j = ok[np.argmax(radial[ok])]
                        choices.append(int(e[j]))
            for v in dict.fromkeys(choices):
                verts, pickup = leg(v, dist, prev)
                extra = {}
                if check:
                    returning, drop = leg(v, back, rev)
                    secs = (
                        3.6 * (dist[v] + back[v]) / CYCLE["km_h"]
                        + (len(pickup) + len(drop)) * CYCLE["dwell_s"]
                        + CYCLE["turn_total_s"]
                    )
                    if secs > DUTY["cycle_min"] * 60:
                        continue
                    available = served(pickup) & served(drop)
                    extra = dict(
                        return_m=round(float(back[v])),
                        return_path=ll(roadxy[returning[::-1]]).round(6).tolist(),
                        return_pickups=ll(roadxy[drop[::-1]]).round(6).tolist(),
                        scheduled_s=round(float(secs), 3),
                    )
                else:
                    available = served(pickup)
                covered = h[available]
                if not len(covered):
                    continue
                result.append(
                    (
                        covered,
                        dict(
                            flags=issues(good[verts]) if not check else [],
                            end_distance_m=round(
                                float(np.linalg.norm(roadxy[verts[-1]] - source))
                            ),
                            road_m=round(float(dist[v])),
                            station_join_m=round(float(off)),
                            pickups=ll(roadxy[pickup]).round(6).tolist(),
                            path=ll(roadxy[verts]).round(6).tolist(),
                            **extra,
                        ),
                    )
                )
        return result, "already served" if result else "no pickup catchment"

    return pop, walking, candidates


def solve(name, warnings):
    print("Reading", name, flush=True)
    pop, walking, candidates = make_graph(name, *warnings)
    cache = {}

    def screen(walk, sites, key, far, check):
        claimed = np.isfinite(walk)
        routes = {}
        result = {}
        for k, v in sites.items():
            point = tuple(v["coordinates"]), check
            if point not in cache:
                cache[point] = candidates(*point)
            routes[k], reason = cache[point]
            result[k] = dict(runs=[], reason=reason)
        for step in range(1, STREET["max_routes"] + 1):
            # Greedy largest previously unserved population. A second or third
            # spoke can only claim cells remaining after the prior round.
            pool = [
                (-pop[h[~claimed[h]]].sum(), k, j)
                for k, r in routes.items()
                for j, (h, x) in enumerate(r)
            ]
            heapq.heapify(pool)
            chosen = set()
            while pool:
                neg, k, j = heapq.heappop(pool)
                if k in chosen or -neg <= 0:
                    continue
                ix, path = routes[k][j]
                left = ix[~claimed[ix]]
                score = pop[left].sum()
                if not score:
                    continue
                if score < -neg - 1e-6:
                    heapq.heappush(pool, (-score, k, j))
                    continue
                result[k]["runs"].append(
                    dict(path, round=step, people=round(float(score), 2))
                )
                result[k]["reason"] = ""
                claimed[ix] = True
                chosen.add(k)
            total = sum(r["people"] for s in result.values() for r in s["runs"])
            if (
                abs(total + far - pop[claimed].sum())
                >= len(sites) * step * 0.005 + 0.55
            ):
                raise ValueError("Population assigned twice in " + key)
            print(key, len(sites), step, len(chosen), round(total), flush=True)
        return result

    cases = list(layouts(name, survey.HERE))
    if name == "Baghdad":
        cases.extend(smaller_layouts())
    for layout in cases:
        key, sites, near, far = (layout[k] for k in ("name", "sites", "near", "far"))
        walk = walking([s["coordinates"] for s in sites.values()])
        if (
            abs(near - pop[walk <= 800].sum()) >= 0.5
            or abs(far - pop[walk <= survey.A["walk_m"]].sum()) >= 0.5
        ):
            raise ValueError("Walk catchment changed for " + key)
        result = screen(walk, sites, key, far, False)
        paired = screen(walk, sites, key + " returns", far, True)
        for k, site in result.items():
            site["paired"] = paired[k]["runs"]
            site["paired_reason"] = paired[k]["reason"]
        yield key, dict(sites=result, layout=identity(layout))
    inputs.study.cache_clear()


def main():
    if "--worker" not in sys.argv:
        return run_reserved_command(
            survey.ROOT,
            survey.HERE,
            "iraq-feeder-streets",
            256 * 1024**2,
            [
                sys.executable,
                "-m",
                "cities.Iraq.feeder_geography",
                "--worker",
                *sys.argv[1:],
            ],
            minimum_free_gib=20,
        )[1]
    survey.verify_layers(POP)
    warnings = restrictions()
    data = dict(basis=stamp(), attribution=LICENCE, networks={})
    for city in survey.NAMES:
        data["networks"].update(solve(city, warnings))
        gc.collect()

    from .stage_access import smaller_scopes

    data["comparisons"] = {k: data["networks"].pop(k) for k in smaller_scopes()}

    def encoded(x):
        return json.dumps(
            x,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode()

    raw = encoded(data)
    if "--check" in sys.argv:
        if gzip.decompress(SNAPSHOT.read_bytes()) != raw:
            raise ValueError("Stale street screen")
    else:
        SNAPSHOT.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=survey.ROOT / "build") as temp:
            path = os.path.join(temp, SNAPSHOT.name)
            with open(path, "wb") as fh:
                fh.write(gzip.compress(raw, compresslevel=9, mtime=0))
            os.replace(path, SNAPSHOT)
    print("Verified" if "--check" in sys.argv else "Wrote", SNAPSHOT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
