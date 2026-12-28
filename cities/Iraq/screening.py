"""Survey-driven planning inputs for the Iraq concession. Rebuild Baghdad first."""

from itertools import combinations
import gzip, json, csv
from pathlib import Path
import shapely as sh
import numpy as np
from scipy.spatial import cKDTree
from engineering.station_rail.common import identity
from cities.Baghdad import holistic_network, third_ring_study

from .survey import NAMES, HERE, ROOT, IQ, PARAM, WORK, CITIES, REGION, A
from .geography import Area
from .corridors import pack, points, validate, baghdad_core, extend_baghdad, route_graph
from .urban import SPEC, study, integrate
from .avoidance import around, conflicts
from .profile import layout


def old(g):
    if g.name == "Baghdad":
        a, d = baghdad_core()
        return dict(
            source=d["publication_id"],
            route_km=sum(x["one_way_km"] for x in a),
            sites=len(d["network"]["stations"]),
            reach=g.screen(points(g, pack(a))),
        )
    if g.name == REGION:
        return None
    p = IQ / g.name / "engineering/outline"
    h = json.loads((p / "summary.json").read_bytes())
    sites = []
    with (p / "stations.csv").open() as f:
        for x in csv.DictReader(f):
            if x["atlas_packet_id"] != h["source_ids"]["atlas_packet_id"]:
                raise ValueError("Archived entrances changed")
            sites.append([float(x["longitude"]), float(x["latitude"])])
    return dict(
        source=h["source_ids"]["atlas_packet_id"],
        route_km=sum(row["route_km"] for row in h["lines"]),
        platforms=len(sites),
        reach=g.screen(g.xy(sites)),
    )


def baghdad(g):
    base, d = baghdad_core()
    core, adjust = around(g, base)
    current, audit, metrics = extend_baghdad(g, core)
    extended, tail = around(g, current, refine_lines=False)
    net = pack(extended)
    net["topology"] = holistic_network.validate(net)
    third_ring_study.validate_layout(net)
    if third_ring_study._suburban_metrics(net) != metrics:
        raise ValueError("Suburban pairing changed")
    if not all(
        set(line["station_ids"]) <= set(net["lines"][k]["station_ids"])
        for k, line in d["network"]["lines"].items()
    ):
        raise ValueError("Core station dropped")
    if set(x["code"] for x in extended if x["loop"]) != set(third_ring_study.RINGS):
        raise ValueError("Orbitals")
    # From empty, screen subsets of the route library for a through service
    # without forcing a ring or any retired service into the comparison.
    subsets = []
    for n in range(1, len(core) + 1):
        for group in combinations(core, n):
            candidate = pack(group)
            try:
                route_graph(candidate)
            except ValueError:
                continue
            subsets.append(
                dict(
                    services=[x["code"] for x in group],
                    sites=len(candidate["stations"]),
                    km=sum(x["one_way_km"] for x in group),
                )
            )
    cross = [x for x in core if x["role"] == "through"]

    def assemble(nrings):
        permitted = set(third_ring_study.RINGS[-nrings:])
        return cross + [x for x in core if x["code"] in permitted]

    cases = {
        "one-ring": assemble(1),
        "two-rings": assemble(2),
        "orbital": [x for x in core if x["role"] != "urban-gap"],
        "core": core,
        "extended": extended,
    }
    boundary = sh.Polygon(g.xy(net["lines"]["M16"]["geometry"]))
    for row in audit:
        k = row["line"]
        l = net["lines"][k]
        ch = l["station_chainage_km"][row["old_terminal"]]
        row["km"] = ch if row["end"] == "start" else l["one_way_km"] - ch
    return (
        cases,
        boundary,
        dict(
            core_pattern="three rings plus gap service",
            extends=audit,
            retained_publication=d["publication_id"],
            original_holds=d["access_holds"],
            core_diversions=adjust,
            tail_diversions=tail,
            contour=metrics,
            connected_subsets=subsets,
        ),
    )


def movement(g, net):
    links = route_graph(net)
    # One street metric both sides of each trip. Count people once, even
    # where catchments of different lines or city jurisdictions overlap.
    lines = net["lines"]
    walk = {
        k: g.walk(g.xy([net["stations"][s]["coordinates"] for s in l["station_ids"]]))
        for k, l in lines.items()
    }
    n = len(g.pop)
    p = len(g.poi)
    winner = np.argmin(np.stack([x[n : n + p] for x in walk.values()]), axis=0)
    hits = {
        k: int(sum(np.isfinite(d[n : n + p]) & (winner == i)))
        for i, (k, d) in enumerate(walk.items())
    }
    via = {}
    # Average over the mapped opportunities rather than counting transfers
    # as tickets. These are access opportunities, not an OD forecast.
    for k in lines:
        via[k] = []
        for changes in range(3):
            reachable = links([k], changes)
            mask = np.logical_or.reduce([np.isfinite(walk[j][:n]) for j in reachable])
            via[k].append(round(float(g.pop[mask].sum())))
    hubs = []
    if g.name == REGION:
        hubs = ["K", "H", "N", "Najaf Airport", "Karbala Airport"]
    elif g.name == "Baghdad":
        hubs = ["Airport-00"]
    elif g.name in CITIES:
        hubs = [SPEC[g.name]["prefix"]]
    else:
        hubs = ["Hub"]
    settlement = []
    for j, t in enumerate(g.towns):
        distances = {
            k: round(float(d[n + p + j]), 1)
            for k, d in walk.items()
            if np.isfinite(d[n + p + j])
        }
        if not distances:
            continue
        direct = list(distances)
        reach = [links(direct, c) for c in (0, 1, 2)]
        destinations = {
            h: next(
                (
                    i
                    for i, r in enumerate(reach)
                    if r.intersection(net["stations"][h]["lines"])
                ),
                None,
            )
            for h in hubs
        }
        settlement.append(
            dict(
                osm=t["id"],
                name=t["label"],
                local=t["local"],
                kind=t["kind"],
                coordinates=g.ll(t["xy"]),
                walk_m=min(distances.values()),
                direct=direct,
                changes=destinations,
            )
        )
    return dict(line_destinations=hits, people_by_changes=via, settlements=settlement)


def context(g):
    """Cartographic subset for the entire study extent including the rural gaps."""
    features = []
    for obj, (tag, ref, kind) in zip(g.index.geometries, g.features, strict=True):
        if tag == "arterial":
            layer = "major_road" if kind not in ("motorway", "trunk") else "highway"
        elif tag == "W" and kind not in ("ditch", "drain"):
            layer = "water"
        elif tag == "L":
            layer = kind
        elif tag == "B" and kind == "runway":
            layer = "runway"
        elif tag == "T":
            layer = "rail"
        else:
            continue
        for part in sh.get_parts(obj.simplify(19)):
            if part.geom_type == "Polygon" and part.area >= 14000:
                xy = part.exterior.coords
                fill = True
            elif part.geom_type == "LineString" and part.length >= 75:
                xy = part.coords
                fill = False
            else:
                continue
            features.append([layer, fill, np.round(g.ll(np.asarray(xy)), 6).tolist()])
    return features


def compact(g, name, net, area):
    v = validate(net, g.factor)
    if name == "extended" and conflicts(g, net):
        raise ValueError("Unresolved airfield or land conflicts")
    access = g.screen(points(g, net))
    if name == "extended":
        data = movement(g, net)
        if sum(data["line_destinations"].values()) != access["near"]:
            raise ValueError("Counted destinations twice")
        access.update(data)
    profile = layout(g, net, area)
    joins = g.streets.query(points(g, net))[0]
    v.update(
        unlinked_stations=[
            s for s, z in zip(net["stations"], joins) if z > A["street_join_m"]
        ],
        sensitive_area_conflicts=conflicts(g, net),
    )
    return dict(net=net, profile=profile, access=access, checks=v)


def build(g):
    name = g.name
    reference = old(g)
    if name == "Baghdad":
        options, boundary, detail = baghdad(g)
    elif name == REGION:
        parents = {c: read(WORK / "gis" / (c + ".gz")) for c in CITIES}
        options, boundary, detail = integrate(
            g, {c: v["lines"] for c, v in parents.items()}
        )
        detail["urban_evidence"] = {c: identity(v) for c, v in parents.items()}
        if SPEC["fare_zones"] != 1:
            raise ValueError("One regional ticket")
    else:
        options, boundary, detail = study(g)
    cases = {}
    omitted = {}
    reused = {}
    for key, lines in options.items():
        if name != "Baghdad":
            try:
                lines, changes = around(g, lines)
            except ValueError as e:
                if key in ("extended", "core"):
                    raise
                omitted[key] = str(e)
                continue
            if key == "extended":
                detail["diversions"] = changes
                if name == REGION and (changes["changed"] or changes["station_moves"]):
                    raise ValueError("Reopen urban/airport interface")
        net = pack(lines)
        token = net["candidate_id"]
        if token in reused:
            cases[key] = cases[reused[token]]
        else:
            cases[key] = compact(g, key, net, boundary)
            reused[token] = key
        if key == "extended":
            selected = lines
            if "line_destinations" not in cases[key]["access"]:
                cases[key]["access"].update(movement(g, net))
    if name != REGION:
        current = cases["extended"]
        if not set(cases["core"]["net"]["stations"]) <= set(current["net"]["stations"]):
            raise ValueError("Core stations differ")
        for row in detail["extends"]:
            if row.get("hold"):
                continue
            l = current["net"]["lines"][row["line"]]
            ch = l["station_chainage_km"][row["old_terminal"]]
            row["km"] = abs(l["station_chainage_km"][row["targets"][-1]] - ch)
    requested = PARAM["places"].get(name, [])
    if name in PARAM["continuations"]:
        requested = requested + [
            k
            for r in detail["extends"]
            if not r.get("hold")
            for k in r["targets"]
            if k not in requested
        ]
    if name == "Baghdad":
        requested = [
            i for r in detail["extends"] for i in r["targets"] if "hold" not in r
        ]
    if name == REGION:
        requested = [
            k for s in SPEC["through"].values() for k in s if k.startswith("n")
        ] + [k for c in CITIES for k in PARAM["places"][c]]
    active = cases["extended"]
    if conflicts(g, active["net"]):
        raise ValueError("Conflict on active alignment " + name)
    if active["checks"]["lines_outside_two_changes"]:
        raise ValueError("Disconnected service pattern " + name)
    if reference:
        old_walk = reference["reach"]["settlement_walk_m"]
        new_walk = active["access"]["settlement_walk_m"]
        for kind, which in (
            ("added", new_walk.keys() - old_walk.keys()),
            ("lost", old_walk.keys() - new_walk.keys()),
        ):
            detail[kind + "_walks"] = {
                t["id"]: t["label"] for t in g.towns if t["id"] in which
            }
    targets = {t["id"]: t["label"] for t in g.towns if t["id"] in requested}
    if targets.keys() != set(requested):
        raise ValueError("Destination key mismatch")
    return dict(
        name=name,
        scale=g.factor.tolist(),
        box=g.box,
        targets=targets,
        source=reference,
        lines=selected,
        cases=cases,
        dropped=omitted,
        detail=detail,
        context=context(g),
        boundary=sh.to_geojson(boundary),
    )


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def save(path, data):
    # Deterministic stream including list order. Sort before hashing a record.
    raw = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".partial")
    tmp.write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))
    tmp.replace(path)


def screen_one(name, folder):
    from .evaluation import dependencies

    stamp = dependencies(name)
    g = Area(name, folder)
    d = build(g)
    d["source_sha256"] = stamp
    p = WORK / "gis" / (name + ".gz")
    save(p, d)
    chosen = d["cases"]["extended"]
    print(
        name,
        len(chosen["net"]["lines"]),
        len(chosen["net"]["stations"]),
        chosen["access"]["people"],
        "unlinked",
        len(chosen["checks"]["unlinked_stations"]),
        len(d["context"]),
        "map features",
        flush=True,
    )
    return name
