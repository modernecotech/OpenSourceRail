"""Derive bounded Iraqi planning layers from pinned open data, offline.

Uses OSM node identities for street junctions. A mapped way crossing another way
without a shared node does not create a walk connection. Missing crossings, rights
of access, building footprints and usable platform entrances need survey.
"""

import argparse
import gzip
import hashlib
import itertools
import json
import math
import sys
import tomllib
from collections import defaultdict
from pathlib import Path

from engineering.performance import run_reserved_command

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IQ = ROOT / "cities/catalogue/west-asia/Iraq"
WORK = ROOT / "build/iraq-metro"
SPEC = HERE / "metro.toml"
PARAM = tomllib.loads(SPEC.read_text())
A = PARAM["access"]
REGION = "Mid-Euphrates"
CITIES = ("Karbala", "Hillah", "Najaf")
NAMES = (
    ["Baghdad"]
    + sorted(
        p.parent.name for p in IQ.glob("*/city.json") if p.parent.name != "Baghdad"
    )
    + [REGION]
)
PLACES = {
    "town",
    "city",
    "village",
    "suburb",
    "hamlet",
    "quarter",
    "neighbourhood",
    "district",
}
ROADS = {"motorway", "trunk", "primary", "secondary", "tertiary"}
WALK = {
    "primary",
    "secondary",
    "tertiary",
    "service",
    "unclassified",
    "residential",
    "road",
    "living_street",
    "footway",
    "pedestrian",
    "path",
    "track",
    "cycleway",
    "steps",
}
DEST = ("education", "health", "work", "trade", "transport", "civic")


def checksum(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def centre(name):
    if name == REGION:
        return [44.27, 32.31]
    c = json.loads((IQ / name / "city.json").read_bytes())["city"]
    return [c["centroid_lon"], c["centroid_lat"]]


def scale(name):
    return (
        111320 * math.cos(math.radians(33.3 if name == "Baghdad" else centre(name)[1])),
        111320.0,
    )


def bounds(name):
    x, y = centre(name)
    sx, sy = scale(name)
    radius = (
        1000
        * A[
            (
                "baghdad"
                if name == "Baghdad"
                else "regional" if name == REGION else "city"
            )
            + "_radius_km"
        ]
    )
    return [x - radius / sx, y - radius / sy, x + radius / sx, y + radius / sy]


def role(t):
    a = t.get("amenity")
    if t.get("place") in PLACES:
        return t["place"]
    if a in ("school", "college", "university"):
        return "education"
    if a in (
        "clinic",
        "hospital",
        "doctors",
        "health_centre",
        "health_center",
    ) or t.get("healthcare") in ("hospital", "clinic"):
        return "health"
    if (
        a in ("townhall", "courthouse", "public_building")
        or t.get("office") == "government"
        or t.get("government")
    ):
        return "civic"
    if (
        a == "marketplace"
        or t.get("shop")
        in ("mall", "supermarket", "department_store", "shopping_centre")
        or t.get("landuse") in ("commercial", "retail")
    ):
        return "trade"
    if t.get("landuse") == "industrial":
        return "work"
    if (
        t.get("aeroway") in ("aerodrome", "terminal")
        or t.get("railway") == "station"
        or a in ("bus_station", "ferry_terminal", "taxi")
        or t.get("highway") == "bus_stop"
        or t.get("public_transport") in ("stop_position", "platform", "station")
    ):
        return "transport"


def extract(src):
    import osmium
    from contextlib import ExitStack

    box = {n: bounds(n) for n in NAMES}
    cells = defaultdict(list)
    for n, (a, b, d, e) in box.items():
        for i, j in itertools.product(
            range(int(10 * a), int(10 * d) + 1), range(int(10 * b), int(10 * e) + 1)
        ):
            cells[i, j].append(n)

    def sources(w, s):
        return sorted(
            {
                n
                for x, y in w
                for n in cells.get((int(10 * x), int(10 * y)), ())
                if s(n, x, y)
            }
        )

    def in_box(n, x, y):
        a, b, d, e = box[n]
        return a <= x <= d and b <= y <= e

    def emit(to, *data):
        if to:
            item = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
            for n in to:
                sinks[n].write(item)

    def place(to, identifier, cat, t, x, y):
        emit(
            to,
            "P",
            identifier,
            cat,
            x,
            y,
            t.get("name:en") or "",
            t.get("name") or "",
            t.get("aeroway")
            or t.get("amenity")
            or t.get("shop")
            or t.get("place")
            or t.get("highway")
            or "",
        )

    class Handler(osmium.SimpleHandler):
        def node(self, node):
            if not node.tags or not (cat := role(node.tags)):
                return
            x, y = node.location.lon, node.location.lat
            place(sources([(x, y)], in_box), "n" + str(node.id), cat, node.tags, x, y)

        def way(self, w):
            t = w.tags
            road = t.get("highway")
            water = t.get("waterway")
            land = t.get("landuse")
            air = t.get("aeroway")
            rail = t.get("railway")
            cat = role(t)
            wet = (
                water in ("river", "canal", "stream", "drain", "ditch", "riverbank")
                or t.get("natural") == "water"
                or t.get("water")
            )
            built = t.get("building") not in (None, "no")
            if not (
                road
                or cat
                or wet
                or built
                or rail
                or air
                or land
                in (
                    "residential",
                    "military",
                    "cemetery",
                    "industrial",
                    "commercial",
                    "retail",
                )
            ):
                return
            if len(w.nodes) < 2 or any(not p.location.valid() for p in w.nodes):
                return
            xy = [(p.location.lon, p.location.lat) for p in w.nodes]
            to = sources(xy, in_box)
            if not to:
                return
            if cat:
                xs, ys = zip(*xy)
                place(
                    to,
                    "w" + str(w.id),
                    cat,
                    t,
                    (min(xs) + max(xs)) / 2,
                    (min(ys) + max(ys)) / 2,
                )
            if road and road not in (
                "proposed",
                "construction",
                "platform",
                "bus_stop",
            ):
                kind = road.removesuffix("_link")
                walk = (
                    kind in WALK
                    and t.get("area") != "yes"
                    and t.get("foot") not in ("private", "no", "use_sidepath")
                    and (
                        t.get("access")
                        not in ("private", "military", "no", "customers")
                        or t.get("foot") in ("yes", "designated", "permissive")
                    )
                    and (
                        kind != "cycleway"
                        or t.get("foot") in ("yes", "designated", "permissive")
                    )
                )
                emit(to, "R", w.id, kind, xy, [p.ref for p in w.nodes] if walk else [])
            if wet:
                emit(to, "W", w.id, water or t.get("water") or "body", xy)
            if rail in ("rail", "light_rail", "narrow_gauge", "tram", "construction"):
                emit(to, "T", w.id, rail, xy)
            if (
                built
                or air in ("runway", "taxiway", "apron")
                or land in ("military", "cemetery")
            ):
                emit(to, "B", w.id, "building" if built else air or land, xy)
            elif land in ("residential", "industrial", "commercial", "retail"):
                emit(to, "L", w.id, land, xy)

    with ExitStack() as files:
        sinks = {
            n: files.enter_context(
                gzip.open(WORK / "data" / (n + ".jsonl.gz"), "wt", compresslevel=2)
            )
            for n in NAMES
        }
        Handler().apply_file(str(src), locations=True, idx="flex_mem")


def evidence():
    return {
        "extractor": checksum(Path(__file__)),
        "settings": PARAM["access"],
        "sources": PARAM["inputs"],
        "centres": {n: centre(n) for n in NAMES},
        "files": {n: checksum(WORK / "data" / (n + ".jsonl.gz")) for n in NAMES},
    }


def verify_layers(folder):
    if checksum(paths(folder)[1]) != PARAM["inputs"]["population_sha256"]:
        raise ValueError("Population source changed")
    if json.loads((WORK / "data" / "verified.json").read_text()) != evidence():
        raise ValueError("Rebuild the street extracts")


def layers(name):
    with gzip.open(WORK / "data" / (name + ".jsonl.gz")) as f:
        for line in f:
            yield json.loads(line)


def paths(folder):
    return [
        folder / PARAM["inputs"][key].split("/")[-1] for key in ("osm", "population")
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=WORK / "data")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        return run_reserved_command(
            ROOT,
            ROOT,
            "iraq-street-evidence",
            1200 << 20,
            [sys.executable, "-m", "cities.Iraq.survey", "--worker", *sys.argv[1:]],
            minimum_free_gib=20,
        )[1]
    (WORK / "data").mkdir(exist_ok=True, parents=True)
    osm, pop = paths(args.data)
    for key, p in zip(("osm", "population"), (osm, pop)):
        if checksum(p) != PARAM["inputs"][key + "_sha256"]:
            raise ValueError("Source changed: " + str(p))
    extract(osm)
    (WORK / "data" / "verified.json").write_text(
        json.dumps(evidence(), indent=2) + "\n"
    )
    print("Street files ready for", len(NAMES), "studies")


if __name__ == "__main__":
    sys.exit(main())
