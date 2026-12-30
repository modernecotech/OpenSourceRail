"""Price complete lines in two waves. Record access on the retained streets."""

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys
import tomllib

import numpy as np

from engineering.performance import run_reserved_command
from engineering.station_rail.common import digest, identity
from .corridors import pack, route_graph, validate
from .geography import Area
from .survey import HERE, ROOT, A, WORK, verify_layers
from .first_routes import OPEN
from .inputs import study

SPEC = HERE / "raises.toml"
RULES = tomllib.loads(SPEC.read_text())
NETWORK = RULES["network"]
VISION = RULES["vision"]
ORDER = NETWORK["first"] + NETWORK["next"]
OUT = HERE / "Baghdad-stages"
WALKS = OUT / "walks.json"


def choices():
    """All complete extensions near the requested scale plus a compact fallback."""
    lines = study("Baghdad")["geography"]["cases"]["extended"]["net"]["lines"]
    pool = sorted(set(lines) - set(NETWORK["first"]))
    low, high = NETWORK["comparison_km"]
    alternatives = []
    for size in range(1, len(pool) + 1):
        for group in combinations(pool, size):
            km = sum(lines[k]["one_way_km"] for k in group)
            if low <= km <= high:
                alternatives.append(list(group))
    selected = NETWORK["next"]
    if sorted(selected) != pool or not set(NETWORK["reserve"]) < set(pool):
        raise ValueError("Keep the complete Baghdad concession in the vision")
    return (
        [selected]
        + [x for x in alternatives if x not in (selected, NETWORK["reserve"])]
        + [NETWORK["reserve"]]
    )


def layout(codes):
    """Use the parent's exact line geometry, stops and future crossing allowances."""
    parent = study("Baghdad")
    g = parent["geography"]
    active = g["cases"]["extended"]
    n = active["net"]
    if len(set(codes)) != len(codes) or not set(codes) <= set(n["lines"]):
        raise ValueError("Count a complete service once")
    items = []
    for k in codes:
        line = n["lines"][k]
        ids = line["station_ids"]
        items.append(
            dict(
                code=k,
                geometry=line["geometry"],
                stops=[
                    {key: v for key, v in n["stations"][s].items() if key != "lines"}
                    for s in ids
                ],
                km=[line["station_chainage_km"][s] for s in ids],
                role=line["service_role"],
                loop=line["loop"],
                one_way_km=line["one_way_km"],
            )
        )
    net = pack(items)
    checks = validate(net, g["scale"])
    if net["lines"] != {k: n["lines"][k] for k in codes}:
        raise ValueError("Repriced routes drifted from the parent")
    profile = {
        k: dict(active["profile"][k], candidate=net["candidate_id"]) for k in codes
    }
    return dict(
        city="Baghdad",
        parent=parent["study_id"],
        scale=g["scale"],
        checks=checks,
        net=net,
        profile=profile,
    )


def stages(all_options=False):
    selected = choices()
    for extra in [[], *(selected if all_options else selected[:1])]:
        yield layout(NETWORK["first"] + extra)


def destinations():
    """Use observed street paths to retained stations, never a city radius."""
    active = study("Baghdad")["geography"]["cases"]["extended"]
    net = active["net"]
    airport = net["stations"][VISION["airport"]]
    places = {p["osm"]: p for p in active["access"]["settlements"]}
    result = {
        "Airport": dict(
            id=airport["id"],
            coordinates=airport["coordinates"],
            walk_m=0.0,
            lines=airport["lines"],
        )
    }
    for name, key in VISION["towns"].items():
        p = places[key]
        if p["walk_m"] > A["walk_m"] or len(p["direct"]) != 1:
            raise ValueError("Review street access to " + name)
        result[name] = dict(
            id=key, coordinates=p["coordinates"], walk_m=p["walk_m"], lines=p["direct"]
        )
    return result


def opening_options():
    """Require the four requested destinations on existing complete services.

    Enumerate every connected single addition to those routes. Also price
    the previous opening with and without all the required through routes.
    """
    net = study("Baghdad")["geography"]["cases"]["extended"]["net"]
    required = set()
    for d in destinations().values():
        (line,) = d["lines"]
        required.add(line)
    if any(
        set(net["lines"][k]["station_ids"]) & set(net["lines"][j]["station_ids"])
        for k, j in combinations(required, 2)
    ):
        raise ValueError("Revisit the minimum connected opening")
    choices = [VISION["previous"]]
    for code in sorted(set(net["lines"]) - required):
        stops = set(net["lines"][code]["station_ids"])
        if all(stops.intersection(net["lines"][k]["station_ids"]) for k in required):
            choices.append(sorted(required | {code}))
    choices.append(sorted(required | set(VISION["previous"])))
    if NETWORK["first"] not in choices[1:-1]:
        raise ValueError("Phase 1 needs a complete connection to each required line")
    return choices


def smaller_scopes():
    """FAY comparison. Postpone only the central ring in the 29 December plan."""
    old, later = VISION["previous"], VISION["defer"]
    pair = [k for k in old if k != later]
    if len(old) != 3 or len(set(pair)) != 2 or later not in NETWORK["next"]:
        raise ValueError("Compare the connected pair with the previous three lines")
    return {"TwoLines": pair, "ThreeLines": old}


def surveys():
    yield from stages(True)
    yield layout(smaller_scopes()["TwoLines"])
    for codes in opening_options():
        if codes != NETWORK["first"]:
            yield layout(codes)


def stamp():
    return dict(
        parent=study("Baghdad")["study_id"],
        builder=digest(Path(__file__)),
        routes=[s["net"]["candidate_id"] for s in surveys()],
        destinations=destinations(),
        walking_m=[OPEN["selection"]["short_walk_m"], A["walk_m"]],
    )


def survey(folder):
    verify_layers(folder)
    g = Area("Baghdad", folder)
    population = len(g.pop)
    cases = list(surveys())
    net = study("Baghdad")["geography"]["cases"]["extended"]["net"]
    walk = {
        k: g.walk(
            g.xy([net["stations"][s]["coordinates"] for s in line["station_ids"]])
        )
        for k, line in net["lines"].items()
    }
    records = []
    for case in cases:
        n = case["net"]
        best = np.minimum.reduce([walk[k] for k in n["lines"]])
        ties = np.sum([walk[k] == best for k in n["lines"]], axis=0)
        near = best[:population] <= OPEN["selection"]["short_walk_m"]
        reached = np.isfinite(best[:population])
        lines = {}
        for k in n["lines"]:
            share = (walk[k][:population] == best[:population]) / ties[:population]
            weighted = g.pop * share
            lines[k] = dict(
                near=float(weighted[near].sum()), reached=float(weighted[reached].sum())
            )
        # Independent all-site check, with the same access rules and walk lengths.
        access = g.screen(g.xy([s["coordinates"] for s in n["stations"].values()]))
        for label, key in [("near", "people_800m"), ("reached", "people")]:
            if abs(sum(x[label] for x in lines.values()) - access[key]) > 0.051:
                raise ValueError("Street union mismatch")
        access_by_place = {}
        via = route_graph(n)
        for label, d in destinations().items():
            lines_here = sorted(set(d["lines"]) & set(n["lines"]))
            if not lines_here:
                continue
            distance = 0 if label == "Airport" else access["settlement_walk_m"][d["id"]]
            if not np.isclose(distance, d["walk_m"], atol=0.051):
                raise ValueError("Changed access to " + label)
            changes = next(
                (
                    j
                    for j in range(len(n["lines"]))
                    if set(destinations()["Airport"]["lines"]) & via(lines_here, j)
                ),
                None,
            )
            access_by_place[label] = dict(
                line=lines_here[0], walk_m=d["walk_m"], changes_to_airport=changes
            )
        records.append(
            dict(
                candidate=n["candidate_id"],
                codes=list(n["lines"]),
                km=sum(l["one_way_km"] for l in n["lines"].values()),
                sites=len(n["stations"]),
                transfers=len(n["transfers"]),
                near=access["people_800m"],
                reached=access["people"],
                places=access["near"],
                destinations=access_by_place,
                by_use=access["by_use"],
                lines=lines,
            )
        )
    data = dict(inputs=stamp(), stages=records)
    return dict(data, survey_id=identity(data))


def load():
    packet = json.loads(WALKS.read_bytes())
    mark = packet.pop("survey_id")
    if packet["inputs"] != stamp() or mark != identity(packet):
        raise ValueError("Recalculate stage access")
    if [r["candidate"] for r in packet["stages"]] != packet["inputs"]["routes"]:
        raise ValueError("Mismatched stage walks")
    return packet["stages"][: 1 + len(choices())]


def smaller_reviews():
    load()
    by_route = {tuple(r["codes"]): r for r in json.loads(WALKS.read_bytes())["stages"]}
    return {key: by_route[tuple(codes)] for key, codes in smaller_scopes().items()}


def opening_review():
    """Comparison of route footprints before detailed engineering and financing."""
    load()
    by_route = {tuple(r["codes"]): r for r in json.loads(WALKS.read_bytes())["stages"]}
    return [by_route[tuple(codes)] for codes in opening_options()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=WORK / "data")
    p.add_argument("--check", action="store_true")
    p.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args()
    if not args.worker:
        return run_reserved_command(
            ROOT,
            HERE,
            "baghdad-stage-access",
            32 << 20,
            [
                sys.executable,
                "-m",
                "cities.Iraq.stage_access",
                "--worker",
                *sys.argv[1:],
            ],
            minimum_free_gib=20,
        )[1]
    data = survey(args.data)
    body = json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.check:
        if WALKS.read_text() != body:
            raise ValueError("Stale staged walks")
    else:
        OUT.mkdir(exist_ok=True)
        WALKS.write_text(body)
    for item in load():
        print(
            item["candidate"], item["km"], item["sites"], item["near"], item["reached"]
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
