"""The Central Euphrates alternative uses one passenger network and fare account."""

from .inputs import HERE, railway, study
from .survey import CITIES, REGION
from .metropolitan import validate_region

MID = HERE / REGION


def region(rows):
    cities = {r["name"]: r["source"] for r in rows if r["name"] in CITIES}
    d = study(REGION)
    g = d["geography"]
    if cities != g["detail"]["urban_candidates"]:
        raise ValueError("Outdated city geometry")
    net = validate_region(study)
    account = railway(REGION)
    routes = []
    for k, l in net["lines"].items():
        timing = d["systems"]["service"]["rolling_stock_lines"][k]
        routes.append(
            dict(
                line=k,
                stops=l["station_ids"],
                loop=l["loop"],
                km=l["one_way_km"],
                minutes=timing["one_direction_running_and_dwell_s"] / 60,
                active=timing["active_trainsets"],
                urban_lines=g["detail"]["joins"].get(k, {}).get("urban_lines", [k]),
            )
        )
    detail = dict(
        name="Central Euphrates",
        study_id=d["study_id"],
        routes=routes,
        stations=net["stations"],
        fleet=account["fleet"],
        km=account["km"],
        fare_zones=1,
        city_networks=cities,
        transfer_entry_charge=0,
        one_seat_pairs=g["detail"]["through_pairs"],
        additional_access=[
            x
            for p in g["cases"]["extended"]["profile"].values()
            for x in p.get("paths", [])
        ],
    )
    return account, detail


def connections(detail):
    net = study(REGION)["geography"]["cases"]["extended"]["net"]
    items = []
    for r in detail["routes"]:
        items.append(
            dict(
                type="Feature",
                properties=r,
                geometry=dict(
                    type="LineString", coordinates=net["lines"][r["line"]]["geometry"]
                ),
            )
        )
    for s in net["stations"].values():
        items.append(
            dict(
                type="Feature",
                properties={k: s[k] for k in ("id", "name", "lines")},
                geometry=dict(type="Point", coordinates=s["coordinates"]),
            )
        )
    return dict(type="FeatureCollection", features=items)
