"""Bind the investor chapters to a single candidate and its construction profile."""

from .inputs import study
from .evaluation import source


def network(r, detail, files):
    name = r["name"]
    files.add(source(name))
    d = study(name)
    if r["evaluation"] != d["study_id"]:
        raise ValueError("Unpriced network " + name)
    net = d["geography"]["cases"]["extended"]["net"]
    service = d["systems"]["service"]["rolling_stock_lines"]
    lines = [
        dict(
            code=k,
            coords=line["geometry"],
            km=line["one_way_km"],
            calls=len(line["station_ids"]),
            minutes=service[k]["one_direction_running_and_dwell_s"] / 60,
            active=service[k]["active_trainsets"],
            loop=line["loop"],
        )
        for k, line in net["lines"].items()
    ]
    points = [(s["name"], s["coordinates"]) for s in net["stations"].values()]
    return lines, points, d
