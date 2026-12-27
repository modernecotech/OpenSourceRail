"""Incremental two-line planning comparison, with one regional fare account."""

from math import radians, sin, cos, asin, sqrt, ceil
import json, tomllib
from .inputs import HERE, IQ, CASES, market, identity

MID = HERE / "Mid-Euphrates"
CITIES = ("Karbala", "Hillah", "Najaf")


def distance(a, b):
    x, y = map(radians, a)
    u, v = map(radians, b)
    return 12742 * asin(
        sqrt(sin((x - u) / 2) ** 2 + cos(x) * cos(u) * sin((y - v) / 2) ** 2)
    )


def region(rows):
    p = tomllib.loads((MID / "design.toml").read_text())
    points = p["points"].copy()
    local = [r for r in rows if r["name"] in CITIES]
    if len(local) != 3:
        raise ValueError("Incomplete urban network")
    for name in CITIES:
        city = json.loads((IQ / name / "city.json").read_text())["city"]
        points[name] = [city["centroid_lat"], city["centroid_lon"]]
    routes = []
    demand = []
    for key in ("air", "towns"):
        names = p[key]
        legs = [
            distance(points[a], points[b]) * p["detour"]
            for a, b in zip(names, names[1:])
        ]
        km = sum(legs)
        minutes = 60 * km / p["commercial_kmh"]
        active = ceil(2 * (minutes + p["turn_minutes"]) / p["minutes"])
        routes.append(
            dict(
                line=key,
                stops=names,
                legs_km=legs,
                km=km,
                minutes=minutes,
                active=active,
                annual_train_km=2 * km * 60 / p["minutes"] * 18 * 365,
            )
        )
        demand.append((800, 276 * 60 / p["minutes"] * 0.85 * 0.99, 18, 365, len(legs)))
    if set(p["air"]) & set(p["towns"]) != {"Karbala", "Najaf"} or set(
        p["air"] + p["towns"]
    ) != set(points):
        raise ValueError("Check connections")
    km = sum(r["km"] for r in routes)
    fleet = ceil(sum(r["active"] for r in routes) * (1 + p["reserve"]))
    detail = dict(points=points, routes=routes, km=km, fleet=fleet)
    extra = dict(
        name="Connectors",
        lines=2,
        km=km,
        ad_km=km,
        fleet=fleet,
        sites=len(points) - 3,
        **market(demand)
    )
    parts = local + [extra]
    data = {k: sum(r[k] for r in parts) for k in extra if k != "name"}
    data.update(
        name="Mid-Euphrates",
        build=5,
        source=[r["evaluation"] for r in local],
        evaluation=identity([p, detail, local]),
    )
    for i, c in enumerate(CASES):
        infrastructure = (
            km * p["guideway_per_km"][i]
            + sum(len(r["stops"]) for r in routes) * p["station"][i]
            + p["depot"][i]
        )
        trains = fleet * p["train"][i]
        direct = infrastructure + trains
        cap = direct * 1.30
        extra[c] = dict(
            capital=cap,
            package=trains + 0.15 * infrastructure + 0.10 * direct,
            land_saved=0,
            workforce=0,  # Crew provision bundled into train-km.
            opex=sum(r["annual_train_km"] for r in routes) * p["train_km_usd"][i] / 1e6
            + infrastructure * p["maintenance"][i],
            events=[[15, 0.1 * infrastructure], [25, trains], [30, 0.03 * cap]],
        )
        data[c] = {
            k: sum(r[c][k] for r in parts)
            for k in ("capital", "opex", "land_saved", "package", "workforce")
        }
        data[c]["events"] = [e for r in parts for e in r[c]["events"]]
    return data, dict(detail, increment=extra)
