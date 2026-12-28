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
from .corridors import pack, validate
from .geography import Area
from .survey import HERE, ROOT, A, WORK, verify_layers
from .first_routes import OPEN
from .inputs import study

SPEC = HERE / "raises.toml"
RULES = tomllib.loads(SPEC.read_text())
NETWORK = RULES["network"]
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
    if selected not in alternatives:
        raise ValueError("Review stage two shortlist")
    return (
        [selected] + [x for x in alternatives if x != selected] + [NETWORK["reserve"]]
    )


def stages(all_options=False):
    parent = study("Baghdad")
    g = parent["geography"]
    active = g["cases"]["extended"]
    n = active["net"]
    if len(set(ORDER)) != len(ORDER) or not set(ORDER) <= set(n["lines"]):
        raise ValueError("Count a complete service once")
    options = choices() if all_options else [NETWORK["next"]]
    for extra in [[], *options]:
        codes = NETWORK["first"] + extra
        items = []
        for k in codes:
            line = n["lines"][k]
            ids = line["station_ids"]
            items.append(
                dict(
                    code=k,
                    geometry=line["geometry"],
                    stops=[
                        {
                            key: v
                            for key, v in n["stations"][s].items()
                            if key != "lines"
                        }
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
        # Retain the full-network allowances for protecting later interfaces,
        # including the charged side of future crossings on these routes.
        profile = {
            k: dict(active["profile"][k], candidate=net["candidate_id"]) for k in codes
        }
        yield dict(
            city="Baghdad",
            parent=parent["study_id"],
            scale=g["scale"],
            checks=checks,
            net=net,
            profile=profile,
        )


def stamp():
    return dict(
        parent=study("Baghdad")["study_id"],
        builder=digest(Path(__file__)),
        routes=[s["net"]["candidate_id"] for s in stages(True)],
        walking_m=[OPEN["selection"]["short_walk_m"], A["walk_m"]],
    )


def survey(folder):
    verify_layers(folder)
    g = Area("Baghdad", folder)
    population = len(g.pop)
    cases = list(stages(True))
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
    return packet["stages"]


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
