"""Shortlist opening sections. Keep field decisions separate from GIS measures."""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import json
import sys
import tomllib
import numpy as np
import shapely as sh
from scipy.sparse.csgraph import dijkstra
from shapely.ops import substring

from engineering.performance import run_reserved_command
from engineering.station_rail.common import identity, digest
from .geography import Area
from .survey import A, DEST, HERE, NAMES, REGION, ROOT, WORK, verify_layers
from .evaluation import source, verified
from .screening import save, read
from .corridors import pack, validate
from .profile import layout

SPEC = HERE / "opening.toml"
OPEN = tomllib.loads(SPEC.read_text())
S = OPEN["selection"]
PILOT = HERE / "First-lines"
FILE = PILOT / "survey.json.gz"
CITIES = NAMES[:-1]


def dependencies():
    return {
        str(p.relative_to(ROOT)): digest(p)
        for p in [Path(__file__), SPEC, *(source(c) for c in CITIES)]
    }


def reach(g, net):
    """One sparse walk search per platform. Store cell and POI ids in memory."""
    count = len(g.pop)
    end = count + len(g.poi)
    marks = {}
    for k, s in net["stations"].items():
        z, j = g.streets.query(g.xy(s["coordinates"]))
        if z > A["street_join_m"]:
            raise ValueError("Missing platform entrance " + k)
        dist = dijkstra(g.matrix, indices=j, limit=A["walk_m"] - z)[g.near[:end]]
        walks = dist + z + g.join[:end]
        good = (walks <= A["walk_m"]) & (g.join[:end] <= A["street_join_m"])
        marks[k] = (
            set(np.flatnonzero(good & (walks <= S["short_walk_m"]))),
            set(np.flatnonzero(good)),
        )
    kinds = {
        key: {i + count for i, v in enumerate(g.poi) if v["kind"] == key}
        for key in DEST
    }

    def count_walks(ids):
        row = {}
        for j, suffix in enumerate(("short", "long")):
            cells = set.union(*(marks[s][j] for s in ids))
            use = {k: len(cells & v) for k, v in kinds.items()}
            row.update(
                {
                    suffix
                    + "_walk": round(
                        float(g.pop[sorted(i for i in cells if i < count)].sum()), 1
                    ),
                    suffix + "_destinations": sum(use.values()),
                }
            )
        return dict(row, **use)

    return count_walks


def windows(name, net):
    for code, line in net["lines"].items():
        base = line["station_ids"]
        ids = base * 2 if line["loop"] else base
        for i in range(len(base)):
            for calls in range(
                S["minimum_calls"], min(len(ids) - i, len(base), S["maximum_calls"]) + 1
            ):
                keys = ids[i : i + calls]
                x, y = (line["station_chainage_km"][s] for s in [keys[0], keys[-1]])
                km = y - x + (line["one_way_km"] if y < x else 0)
                if not S["minimum_km"] <= km <= S["maximum_km"]:
                    continue
                yield dict(
                    city=name,
                    line=code,
                    sequence=i + 1,
                    calls=calls,
                    route_km=round(km, 6),
                    first=keys[0],
                    last=keys[-1],
                    stops=keys,
                )


def fresh(g, net, row):
    """Cut a new bid at station chainages, retaining every intermediate call."""
    code = row["line"]
    line = net["lines"][code]
    ids = row["stops"]
    start = line["station_chainage_km"][ids[0]]
    seq = [line["station_chainage_km"][s] for s in ids]
    km = [x - start + (line["one_way_km"] if x < start else 0) for x in seq]
    raw = line["geometry"]
    path = sh.LineString(g.xy(raw + (raw[1:] if line["loop"] else [])))
    geom = substring(path, start * 1000, (start + km[-1]) * 1000)
    points = np.asarray(geom.coords)
    points = points[
        np.r_[True, np.linalg.norm(np.diff(points, axis=0), axis=1) > 0.001]
    ]
    coords = g.ll(points)
    stops = [{k: v for k, v in net["stations"][s].items() if k != "lines"} for s in ids]
    coords[0], coords[-1] = [stops[i]["coordinates"] for i in (0, -1)]
    return dict(
        code=code,
        role="opening",
        loop=False,
        one_way_km=km[-1],
        km=km,
        geometry=coords,
        stops=stops,
    )


def label(g, s):
    """Neighbourhood points give context. Keep original script and label offset."""
    p = g.xy(s["coordinates"])
    places = sorted(
        (float(np.linalg.norm(p - t["xy"])), t["id"], t["label"])
        for t in g.towns
        if t["label"]
    )
    m, key, local = places[0]
    arabic = next(
        ((d, z) for d, _, z in places if any("\u0600" <= x <= "\u06ff" for x in z)),
        None,
    )
    return dict(
        near=local,
        offset_m=round(m),
        near_osm=key,
        nearby_arabic=arabic[1] if arabic and arabic[0] <= A["walk_m"] else "",
        coordinates=s["coordinates"],
    )


def anchor(g, site):
    """Local survey prompts. Counts near individual stops can overlap."""
    row = label(g, site)
    pos = g.xy(site["coordinates"])
    off, j = g.streets.query(pos)
    first = len(g.pop)
    last = first + len(g.poi)
    joins = g.join[first:last]
    dist = (
        dijkstra(g.matrix, indices=j, limit=A["walk_m"] - off)[g.near[first:last]]
        + off
        + joins
    )
    mask = (dist <= A["walk_m"]) & (joins <= A["street_join_m"])
    for k in DEST:
        entries = sorted(
            (float(dist[i]), g.poi[i]["id"], g.poi[i]["label"])
            for i in np.flatnonzero(mask)
            if g.poi[i]["kind"] == k
        )
        row[k] = len(entries)
        row[k + "_example"] = entries[0][2] if entries else ""
        row[k + "_example_m"] = round(entries[0][0]) if entries else ""
        row[k + "_osm"] = entries[0][1] if entries else ""
    return row


def ranked(rows):
    viable = [r for r in rows if sum(r[k] > 0 for k in DEST) >= S["minimum_categories"]]
    if not viable:
        return None
    return max(
        viable, key=lambda r: (r["short_walk"], r["short_destinations"], -r["route_km"])
    )


def survey_city(name, folder):
    data = verified(source(name))
    g = Area(name, folder)
    active = data["geography"]["cases"]["extended"]
    net = active["net"]
    count = reach(g, net)
    options = [dict(r, **count(r["stops"])) for r in windows(name, net)]
    lead = ranked(options)
    if lead is None:
        raise ValueError("Review access screen " + name)

    def package(rows):
        selected = pack([fresh(g, net, r) for r in rows])
        validate(selected, g.factor)
        check = g.screen(
            g.xy([s["coordinates"] for s in selected["stations"].values()])
        )
        coverage = count(list(selected["stations"]))
        if (
            check["people"] != coverage["long_walk"]
            or check["people_800m"] != coverage["short_walk"]
            or check["near"] != coverage["long_destinations"]
        ):
            raise ValueError("Entrance search drift")
        if name == "Baghdad":
            orbit = "M16"
        elif name == "Hillah":
            orbit = "HO"
        else:
            orbit = "O"
        if orbit not in net["lines"]:
            raise ValueError("Reopen site boundary")
        boundary = sh.Polygon(g.xy(net["lines"][orbit]["geometry"]))
        p = layout(g, selected, boundary)
        return dict(
            city=name,
            parent=data["study_id"],
            scale=g.factor.tolist(),
            net=selected,
            profile=p,
            access=coverage,
            locations={s: anchor(g, site) for s, site in selected["stations"].items()},
        )

    cases = {}
    if name == "Baghdad":
        pairs = []
        for r in options:
            if r["line"] == lead["line"]:
                continue
            common = set(r["stops"]) & set(lead["stops"])
            if len(common) != 1 or not common.issubset(
                set(r["stops"][1:-1]) & set(lead["stops"][1:-1])
            ):
                continue
            if not ranked([r]):
                continue
            both = count(lead["stops"] + r["stops"])
            r["combined_short"] = both["short_walk"]
            pairs.append(r)
        second = max(
            pairs,
            key=lambda r: (
                r["combined_short"],
                r["short_destinations"],
                -r["route_km"],
            ),
        )
        cases["First"] = package([lead])
        cases["Crossing"] = package([second])
        cases["Together"] = package([lead, second])
        for k in ("T01", "T02"):
            best = ranked([r for r in options if r["line"] == k])
            if best:
                cases[k] = package([best])
    elif name in {"Hillah", "Basra"}:
        cases[name] = package([lead])
    print(name, len(options), lead["line"], lead["short_walk"], list(cases), flush=True)
    return dict(city=name, windows=options, lead=lead, cases=cases)


def load_survey(path=FILE):
    package = read(path)
    token = package.pop("survey_id")
    if (
        identity(package) != token
        or package["source_sha256"] != dependencies()
        or package["approval"]
    ):
        raise ValueError("Rebuild the first-line survey")
    package["survey_id"] = token
    return package


def calculate(folder):
    verify_layers(folder)
    sources = dependencies()
    initial = survey_city(CITIES[0], folder)
    with ProcessPoolExecutor(max_workers=3) as workers:
        rows = [
            initial,
            *workers.map(survey_city, CITIES[1:], [folder] * (len(CITIES) - 1)),
        ]
    short = [r["lead"] for r in rows]
    if ranked(short) != initial["lead"] or any(r["city"] == REGION for r in short):
        raise ValueError("Review the opening city and the pair search")
    return dict(
        sources=OPEN,
        approval=False,
        source_sha256=sources,
        shortlist=short,
        windows=[w for r in rows for w in r["windows"]],
        cases={k: v for r in rows for k, v in r["cases"].items()},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=WORK / "data")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.worker:
        return run_reserved_command(
            ROOT,
            ROOT,
            "iraq-first-routes",
            260 << 20,
            [
                sys.executable,
                "-m",
                "cities.Iraq.first_routes",
                "--worker",
                *sys.argv[1:],
            ],
            minimum_free_gib=20,
        )[1]
    result = calculate(args.data)
    result["survey_id"] = identity(result)
    if args.check:
        if load_survey() != result:
            raise ValueError("Opening comparison changed")
    else:
        save(WORK / "first.gz", result)
        FILE.parent.mkdir(parents=True, exist_ok=True)
        load_survey(WORK / "first.gz")
        (WORK / "first.gz").replace(FILE)
    print(len(result["windows"]), "windows", result["survey_id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
