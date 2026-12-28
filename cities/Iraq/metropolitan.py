"""Refresh the Iraqi planning records or verify their published content.

Run survey first for fresh external data. Standard verification uses only the
committed planning records. A numerical replay needs the engineering dependencies.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
import sys

from engineering.performance import run_reserved_command
from .survey import NAMES, CITIES, REGION, ROOT, WORK, verify_layers
from .screening import screen_one
from .evaluation import source, verified, worker, assess


def inspect(name):
    study = verified(source(name))
    if study["name"] != name:
        raise ValueError("Misfiled network")
    return study


def replay(name):
    study = inspect(name)
    repeat = assess(study["geography"])
    if repeat != study:
        raise ValueError("Numerical replay drift " + name)
    print("Replayed", name, study["study_id"][:16], flush=True)


def calculate(name, folder):
    screen_one(name, folder)
    worker(name)


def run(task, jobs):
    # The reference must work before using the same evaluator in the other
    # cities. The three city layouts in turn precede the integrated region.
    task("Baghdad")
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(task, [n for n in NAMES if n not in ("Baghdad", REGION)]))
    task(REGION)


def validate_region(load):
    local = {c: load(c)["geography"]["cases"]["extended"]["net"] for c in CITIES}
    g = load(REGION)["geography"]
    net = g["cases"]["extended"]["net"]
    joins = g["detail"]["joins"]
    from engineering.station_rail.common import identity

    if g["detail"]["urban_evidence"] != {
        n: identity(load(n)["geography"]) for n in CITIES
    }:
        raise ValueError("Regional parent evidence changed")
    if g["detail"]["urban_candidates"] != {
        c: v["candidate_id"] for c, v in local.items()
    }:
        raise ValueError("Different urban layout")
    # Retain the full geometry, every call and both outer ends. A direct
    # service consists of two city lines with intermediate village stops.
    from .urban import SPEC
    from .corridors import validate, route_graph

    if set(joins) != set(SPEC["through"]) or SPEC["fare_zones"] != 1:
        raise ValueError("Missing regional connection or duplicate fare")
    original = {k: v for city in local.values() for k, v in city["lines"].items()}
    for key, definition in SPEC["through"].items():
        first, *required, last = definition
        join = joins[key]
        calls = join["town_platforms"]
        if (
            join["urban_lines"] != [first, last]
            or [k for k in calls if k in required] != required
        ):
            raise ValueError("Missing intermediate destinations " + key)
        row = net["lines"][key]
        if (
            row["loop"]
            or row["station_ids"]
            != original[first]["station_ids"] + calls + original[last]["station_ids"]
        ):
            raise ValueError("Broken through service " + key)
    used = set()
    for city in local.values():
        for key, station in city["stations"].items():
            if station["coordinates"] != net["stations"][key]["coordinates"]:
                raise ValueError("Moved platform " + key)
        for key, line in city["lines"].items():
            parent = next((j for j, r in joins.items() if key in r["urban_lines"]), key)
            through = net["lines"][parent]
            for field in ("station_ids", "geometry"):
                base = line[field]
                whole = through[field]
                if parent == key:
                    actual = whole
                elif joins[parent]["urban_lines"][0] == key:
                    actual = whole[: len(base)]
                else:
                    actual = whole[-len(base) :]
                if actual != base:
                    raise ValueError("Regional omission " + key)
            used.add(parent)
    if used != net["lines"].keys():
        raise ValueError("Isolated regional leg")
    validate(net, g["scale"])
    via = route_graph(net)
    if any(len(via([key], 2)) != len(used) for key in used):
        raise ValueError("Third transfer required in regional service")
    return net


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=("all", "screen", "cost", "calculate", "publish", "check", "replay"),
        default="check",
        nargs="?",
    )
    parser.add_argument("--data", type=Path, default=WORK / "data")
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.worker:
        return run_reserved_command(
            ROOT,
            ROOT,
            "iraq-metropolitan",
            600 << 20,
            [
                sys.executable,
                "-m",
                "cities.Iraq.metropolitan",
                "--worker",
                *sys.argv[1:],
            ],
            minimum_free_gib=20,
        )[1]
    action = args.action
    if action in ("all", "calculate", "screen"):
        verify_layers(args.data)
        run(
            partial(screen_one if action == "screen" else calculate, folder=args.data),
            args.jobs,
        )
    if action == "cost":
        run(worker, args.jobs)
    if action in ("publish", "check", "all", "replay", "calculate", "cost"):
        fresh = action not in ("check", "replay")
        load = (
            (lambda name: verified(WORK / "priced" / (name + ".gz")))
            if fresh
            else inspect
        )
        validate_region(load)
        if action == "replay":
            run(replay, args.jobs)
        if action in ("all", "publish", "check", "replay"):
            from .atlas import publish

            publish(load, check=not fresh)
        print("Reconciled", len(NAMES), "metropolitan studies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
