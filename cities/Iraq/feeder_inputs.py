"""Read one project policy and bind it to the active Iraqi layout identities."""

import csv
import gzip
import json
import tomllib
from pathlib import Path

from engineering.station_rail.common import identity, digest
from . import inputs, survey

SPEC = survey.HERE / "feeders.toml"
POLICY = tomllib.loads(SPEC.read_text())
STREET = POLICY["street"]
DUTY = POLICY["duty"]
TRIALS = POLICY["trials"]
DEMAND = POLICY["demand"]
CYCLE = POLICY["cycle"]
SNAPSHOT = survey.HERE / "data/catchments.json.gz"
OPENINGS = ("First", "Together")
ORDERS = ("Order1", "Order2")
NAMES = (*survey.NAMES, *OPENINGS, *ORDERS)
LICENCE = (
    "© OpenStreetMap contributors, ODbL 1.0. "
    "WorldPop 2026 Iraq population, University of Southampton, CC BY 4.0."
)


def station_budget(sites, daily_usd=None):
    daily_usd = DUTY["daily_usd"] if daily_usd is None else daily_usd
    return sites * daily_usd * DUTY["days"] / 1e6


def scope(name, sites, near, far, rails, revision):
    def station(site):
        lines = sorted(site["lines"])
        if not lines or len(set(lines)) != len(lines) or not set(lines) <= rails.keys():
            raise ValueError("Station on a closed line in " + name)
        return dict(coordinates=site["coordinates"], lines=lines)

    return dict(
        name=name,
        near=near,
        far=far,
        rail=rails,
        revision=revision,
        sites={k: station(v) for k, v in sites.items()},
    )


def layouts(name, root):
    """Street candidates belong to one station list and one railway geometry."""
    record = inputs.study(name)
    active = record["geography"]["cases"]["extended"]
    a = active["access"]
    net = active["net"]
    yield scope(
        name,
        net["stations"],
        a["people_800m"],
        a["people"],
        {k: line["geometry"] for k, line in net["lines"].items()},
        dict(
            study=record["study_id"],
            candidate=net["candidate_id"],
            evaluation=record["systems"]["evaluation_id"],
        ),
    )
    if name != "Baghdad":
        return
    folder = root / "First-lines"
    first = json.loads((folder / "summary.json").read_bytes())["candidate"]

    def lines_from(folder):
        return {
            f["properties"]["line"]: f["geometry"]["coordinates"]
            for f in json.loads((folder / "network.geojson").read_bytes())["features"]
            if f["geometry"]["type"] == "LineString"
        }

    for key in OPENINGS:
        sites = {}
        with (folder / "stations.csv").open() as fh:
            for r in csv.DictReader(fh):
                if key == "First" and r["line"] != "M09":
                    continue
                x = sites.setdefault(
                    r["station"],
                    dict(coordinates=[float(r["lon"]), float(r["lat"])], lines=[]),
                )
                x["lines"].append(r["line"])
        a = first[key]["access"]
        rails = {
            k: v
            for k, v in lines_from(folder).items()
            if k == "M09" or key == "Together"
        }
        yield scope(
            key,
            sites,
            a["short_walk"],
            a["long_walk"],
            rails,
            dict(
                study=record["study_id"],
                candidate=first[key]["costs"][0]["candidate"],
                evaluation=[c["evaluation"] for c in first[key]["costs"]],
            ),
        )
    from .stage_access import stages, NETWORK

    folder = root / "Baghdad-stages"
    if (folder / "reference/plan.json").exists():
        folder = folder / "reference"
    orders = json.loads((folder / "plan.json").read_bytes())["orders"][
        str(NETWORK["interval_s"])
    ]
    for key, active, order in zip(ORDERS, stages(), orders[:2], strict=True):
        net = active["net"]
        if len(net["stations"]) != order["sites"] or set(net["lines"]) != set(
            order["codes"]
        ):
            raise ValueError("Mismatch with stage services")
        yield scope(
            key,
            net["stations"],
            order["near"],
            order["reached"],
            {k: line["geometry"] for k, line in net["lines"].items()},
            dict(
                study=record["study_id"],
                candidate=net["candidate_id"],
                evaluation=order["evaluation"],
                assembly=order["assembly"],
            ),
        )


def smaller_layouts():
    """Standalone Baghdad comparisons have their own walking and bus assignments."""
    from . import stage_access

    for name, walk in stage_access.smaller_reviews().items():
        case = stage_access.layout(walk["codes"])
        n = case["net"]
        if (
            n["candidate_id"] != walk["candidate"]
            or len(n["stations"]) != walk["sites"]
        ):
            raise ValueError("Founding comparison station mismatch")
        yield scope(
            name,
            n["stations"],
            walk["near"],
            walk["reached"],
            {k: v["geometry"] for k, v in n["lines"].items()},
            dict(candidate=n["candidate_id"], study=case["parent"]),
        )


def stamp():
    return dict(
        method=POLICY["method"],
        street=STREET,
        cycle=CYCLE,
        minutes=DUTY["cycle_min"],
        limits=survey.A,
        layers=survey.PARAM["inputs"],
        builder=digest(SPEC.with_name("feeder_geography.py")),
        access=digest(SPEC.with_name("geography.py")),
        extractor=digest(Path(survey.__file__)),
        centres={name: survey.centre(name) for name in survey.NAMES},
    )


def attach(layout, evidence):
    key = layout["name"]
    if (
        identity(layout) != evidence["layout"]
        or evidence["sites"].keys() != layout["sites"].keys()
    ):
        raise ValueError("Feeder geometry or identity changed in " + key)
    for k, site in layout["sites"].items():
        site.update(evidence["sites"][k])
    layout["layout_id"] = evidence["layout"]
    return layout


def snapshot(path):
    from .stage_access import smaller_scopes

    obj = json.loads(gzip.decompress(path.read_bytes()))
    if (
        obj["basis"] != stamp()
        or set(obj["networks"]) != set(NAMES)
        or set(obj.get("comparisons", {})) != set(smaller_scopes())
    ):
        raise ValueError(
            "Refresh feeder catchments against the pinned street and population data"
        )
    return obj


def load_smaller(path=SNAPSHOT):
    comparison = snapshot(path)["comparisons"]
    for layout in smaller_layouts():
        yield attach(layout, comparison[layout["name"]])


def load(root=survey.HERE, path=SNAPSHOT):
    obj = snapshot(path)
    for city in survey.NAMES:
        for layout in layouts(city, root):
            yield attach(layout, obj["networks"][layout["name"]])
