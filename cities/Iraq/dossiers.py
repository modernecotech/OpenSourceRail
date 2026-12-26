"""Bind mapped quantities and operating measures to the financed networks."""

import gzip, json
from .inputs import IQ, ROOT


def network(r, detail, files):
    n = r["name"]
    if n == "Mid-Euphrates":
        lines = [
            dict(
                code=l["line"].title(),
                coords=[detail["points"][x][::-1] for x in l["stops"]],
                km=l["km"],
                calls=len(l["stops"]),
                minutes=l["minutes"],
                active=l["active"],
                seconds=900,
                drive="Open",
                km_year=l["annual_train_km"],
            )
            for l in detail["routes"]
        ]
        return lines, [(k, v[::-1]) for k, v in detail["points"].items()], detail
    if n == "Baghdad":
        path = ROOT / "cities/Baghdad/metropolitan-network.json"
        files.add(path)
        d = json.loads(path.read_text())
        if d["publication_id"] != r["evaluation"]:
            raise ValueError("Baghdad source drift")
        net = d["network"]
        lines = [
            dict(
                code=k,
                coords=net["lines"][k]["geometry"],
                km=l["route_km"],
                calls=l["station_calls"],
                minutes=l["one_direction_running_and_dwell_s"] / 60,
                active=l["active_trainsets"],
                seconds=d["cost"]["service"]["directional_headway_s"],
                drive="Powered",
                km_year=l["running_train_km_day"] * 365,
            )
            for k, l in d["cost"]["service"]["rolling_stock_lines"].items()
        ]
        return lines, [(k, v["coordinates"]) for k, v in net["stations"].items()], d
    folder = IQ / n / "engineering/outline"
    path = folder / "summary.json"
    files.add(path)
    d = json.loads(path.read_text())
    if d["source_ids"]["cost_evaluation_id"] != r["source"]:
        raise ValueError(n + " cost identity")

    def gis(name):
        path = folder / "gis" / (name + ".geojson.gz")
        files.add(path)
        with gzip.open(path) as f:
            items = json.load(f)["features"]
        for a in items:
            if a["properties"]["packet_id"] != d["source_ids"]["atlas_packet_id"]:
                raise ValueError(n + " geometry identity")
        return items

    routes = {
        a["properties"]["line_id"]: a["geometry"]["coordinates"] for a in gis("routes")
    }
    points = [(a["id"], a["geometry"]["coordinates"]) for a in gis("stations")]
    lines = [
        dict(
            code=l["line_id"].replace("line-", "L"),
            coords=routes[l["line_id"]],
            km=l["route_km"],
            calls=l["operational_station_complexes"],
            minutes=l["one_way_minutes"],
            active=l["active_trainsets"],
            seconds=l["headway_s"],
            drive={
                "powered-axle-continuous-research": "Axle",
                "station-launch-reference": "Launch",
            }[l["propulsion_kind"]],
            km_year=l["annual_train_km"],
        )
        for l in d["lines"]
    ]
    return lines, points, d
