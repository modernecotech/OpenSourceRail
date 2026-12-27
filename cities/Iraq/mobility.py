"""Demand first. Provisional service and incremental cost, with unchanged alignments."""

import csv
import gzip
import json
import tomllib
from math import ceil, cos, radians, isclose
from .finance import P, PROFILE, fare, priced
from .inputs import IQ, ROOT
from .regional import CITIES

D = P["mobility"]
REGION = "Mid-Euphrates"


def destinations(folder, stops, files):
    """Nearest line to each distinct destination polygon centre, without double counting."""
    path = folder / "map-context.json.gz"
    files.add(path)
    with gzip.open(path) as f:
        polygons = json.load(f)["layers"]["landuse"]
    hits = dict.fromkeys(stops, 0)
    seen = set()
    for feature in polygons:
        if feature["properties"]["kind"] not in {
            "school",
            "college",
            "university",
            "hospital",
            "commercial",
            "industrial",
            "retail",
        }:
            continue
        geometry = feature["geometry"]
        if geometry["type"] not in ("Polygon", "MultiPolygon"):
            continue
        coords = geometry["coordinates"]
        ring = coords[0] if geometry["type"] == "Polygon" else coords[0][0]
        xs, ys = zip(*ring)
        x, y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        key = feature.get("id") or (x, y)
        if key in seen:
            continue
        seen.add(key)
        scale = cos(radians(y))
        distance, line = min(
            (((lon - x) * scale) ** 2 + (lat - y) ** 2, k)
            for k, points in stops.items()
            for lon, lat in points
        )
        if distance * 111320**2 <= D["destination_radius_m"] ** 2:
            hits[line] += 1
    return len(seen), hits


def city_inputs(r, files):
    name = r["name"]
    folder = IQ / name
    path = folder / "city.json"
    files.add(path)
    population = json.loads(path.read_bytes())["city"]["population"]
    stops, services = {}, []
    if name == "Baghdad":
        path = ROOT / "cities/Baghdad/metropolitan-network.json"
        files.add(path)
        doc = json.loads(path.read_bytes())
        net = doc["network"]
        for k, x in doc["cost"]["service"]["rolling_stock_lines"].items():
            line = net["lines"][k]
            stops[k] = [
                net["stations"][i]["coordinates"] for i in line["station_chainage_km"]
            ]
            services.append(
                dict(
                    code=k,
                    km=x["route_km"],
                    gaps=x["station_calls"] - int(not line["loop"]),
                    minutes=x["circulation_s"] / 60,
                    circuits=2 if line["loop"] else 1,
                    active=x["active_trainsets"],
                    tph=3600 / doc["cost"]["service"]["directional_headway_s"],
                    places=doc["cost"]["service"]["nominal_places_per_hour_direction"]
                    * doc["cost"]["service"]["directional_headway_s"]
                    / 3600,
                    train_km=x["running_train_km_day"] * 365,
                )
            )
        costs = {}
        for key, c in doc["cost"]["cost_cases"].items():
            cap = c["direct_scope_usd_m"]
            op = c["annual_operations_usd_m"]
            costs[key] = [
                cap["vehicles"],
                cap["stations_access"],
                sum(
                    cap[k]
                    for k in (
                        "line_traction_supply",
                        "grid_charging_buffers",
                        "signalling_comms",
                        "brake_protection_recovery",
                    )
                ),
                op["electricity"]
                + op["vehicles_and_operations"]
                + op["line_power_maintenance"],
            ]
    else:
        folder = folder / "engineering/outline"
        with (folder / "stations.csv").open() as f:
            for row in csv.DictReader(f):
                stops.setdefault(row["line_id"], []).append(
                    (float(row["longitude"]), float(row["latitude"]))
                )
        doc = json.loads((folder / "summary.json").read_bytes())
        for x in doc["lines"]:
            services.append(
                dict(
                    code=x["line_id"],
                    km=x["route_km"],
                    gaps=x["operational_station_complexes"]
                    - int(x["shape"] == "radial"),
                    minutes=x["round_trip_minutes"],
                    circuits=2 if x["shape"] == "ring" else 1,
                    active=x["active_trainsets"],
                    tph=x["departures_per_hour_per_direction"],
                    places=x["capacity_pphpd"] / x["departures_per_hour_per_direction"],
                    train_km=x["annual_train_km"],
                )
            )
        costs = {}
        for key in ("low", "base", "high"):
            cap = doc["costs"]["capital_by_scope_usd"]
            op = doc["costs"]["annual_opex_by_scope_usd"]
            costs[key] = [
                cap["rolling-stock"][key] / 1e6,
                cap["stations-power"][key] / 1e6,
                (cap["stations-power"][key] + cap["recovery"][key]) / 1e6,
                sum(
                    op[k][key]
                    for k in ("energy", "maintenance", "recovery", "reliability")
                )
                / 1e6,
            ]
    total, hits = destinations(IQ / name, stops, files)
    for line in services:
        line.update(destinations=hits[line["code"]], calls=len(stops[line["code"]]))
    return dict(
        name=name,
        population=population,
        mapped=total,
        near=sum(hits.values()),
        services=services,
        costs=costs,
        fleet=r["fleet"],
    )


def prepare_travel(rows, detail, files):
    cities = {}
    for r in rows:
        if r["name"] != REGION:
            cities[r["name"]] = city_inputs(r, files)
            r["travel"] = [cities[r["name"]]]
    p = ROOT / "cities/Iraq/Mid-Euphrates/design.toml"

    spec = tomllib.loads(p.read_text())
    extras = dict(
        name="Connectors",
        population=0,
        mapped=0,
        near=0,
        fleet=detail["fleet"],
        services=[
            dict(
                code=x["line"],
                km=x["km"],
                gaps=len(x["legs_km"]),
                minutes=2 * (x["minutes"] + spec["turn_minutes"]),
                circuits=1,
                active=x["active"],
                tph=60 / spec["minutes"],
                places=276,
                train_km=x["annual_train_km"],
                destinations=len(x["stops"]),
                calls=len(x["stops"]),
            )
            for x in detail["routes"]
        ],
        costs={
            k: [
                detail["fleet"] * spec["train"][i],
                sum(len(x["stops"]) for x in detail["routes"]) * spec["station"][i],
                detail["km"] * spec["guideway_per_km"][i],
                sum(x["annual_train_km"] for x in detail["routes"])
                * spec["train_km_usd"][i]
                / 1e6,
            ]
            for i, k in enumerate(("low", "base", "high"))
        },
    )
    for r in rows:
        if r["name"] == REGION:
            r["travel"] = [cities[k] for k in CITIES] + [extras]


def allocate(r):
    """Linked journeys per day before the distance premium and collection losses."""
    n = r["name"]
    year = P["automation"]["start_year"] + r["build"]
    share = (
        D["regional_share"]
        if n == REGION
        else D["baghdad_share"] if n == "Baghdad" else D["rail_share"]
    )
    visits = D["regional_visitors"] if n == REGION else D["visitors"]
    urban = {}
    population = 0
    for group in r["travel"]:
        opening = group["population"] * (1 + D["growth"]) ** (year - D["base_year"])
        population += opening
        access = 1 - D["destination_weight"] * (
            1 - group["near"] / max(1, group["mapped"])
        )
        urban[group["name"]] = (
            opening
            * D["journeys"]
            * D["reach"]
            * access
            * share
            * (1 + D["induced"])
            * (1 + visits)
        )
    if n == REGION:
        for k in CITIES:
            urban[k] *= 1 - D["regional_connector_fraction"]
        urban["Connectors"] = (
            sum(urban.values())
            * D["regional_connector_fraction"]
            / (1 - D["regional_connector_fraction"])
        )
    return population, share, urban


def plan(r, weight, scale=1):
    """Preserve the costed timetable as a service floor. Add whole departures as needed."""
    if scale <= 0 or not 0 <= weight <= 1:
        raise ValueError("Invalid demand or capital weight")
    if (
        not 0 < D["reach"] <= 1
        or not 0 < D["section"] <= 1
        or not 0 <= D["destination_weight"] <= 1
        or not 0 < D["regional_connector_fraction"] < 1
    ):
        raise ValueError("Invalid mobility fractions")
    row = priced(r, weight)
    bid = row["bid"]
    population, share, urban = allocate(r)
    if not 0 < share * scale <= 1 or population <= 0:
        raise ValueError("Demand exceeds the market")
    service = []
    markets = []
    fleet = works = vehicles = operating = 0
    extra_hours = 18 - D["peak_hours"] - D["shoulder_hours"]
    hours = (
        D["peak_hours"]
        + D["shoulder_hours"] * D["shoulder_load"]
        + extra_hours * D["quiet_load"]
    )
    direction_hours = hours * (1 + D["reverse"])
    for g in r["travel"]:
        lines = g["services"]
        weights = [
            (x["calls"] * x["km"]) ** 0.5
            * (1 + D["destination_weight"] * x["destinations"] / x["calls"])
            for x in lines
        ]
        part = []
        for l, w in zip(lines, weights):
            daily = urban[g["name"]] * scale * w / sum(weights)
            gaps = l["gaps"]
            fraction = (
                0.35
                if g["name"] == "Connectors"
                else min(0.35, D["max_boarding_km"] / l["km"])
            )
            stops = max(1, gaps * fraction) * PROFILE["boardings_per_linked_trip"]
            # The only section is both the mean and the busiest section.
            section = 1.0 if gaps == 1 else D["section"]
            peak = daily * stops / gaps / (direction_hours * section)
            usable = l["places"] * 0.85 * 0.99
            tph = max(l["tph"], ceil(peak / usable))
            # Each direction of a ring has an independent circulation.
            active = max(l["active"], l["circuits"] * ceil(l["minutes"] * tph / 60))
            km = l["train_km"] * tph / l["tph"]
            part.append(
                dict(
                    group=g["name"],
                    line=l["code"],
                    destinations=l["destinations"],
                    daily=daily,
                    peak=peak,
                    usable=usable * tph,
                    original_tph=l["tph"],
                    cycle_minutes=l["minutes"],
                    circuits=l["circuits"],
                    original_active=l["active"],
                    places=l["places"],
                    original_train_km=l["train_km"],
                    calls=l["calls"],
                    route_km=l["km"],
                    tph=tph,
                    seconds=3600 / tph,
                    active=active,
                    train_km=km,
                    gaps=gaps,
                )
            )
            m = dict(trips=daily * 365, stops=stops, km=stops * l["km"] / gaps)
            if r["name"] == REGION:
                m["group"] = g["name"]
            markets.append(m)
        ratio = max(
            0, sum(x["train_km"] for x in part) / sum(x["train_km"] for x in lines) - 1
        )
        active = sum(x["active"] for x in part)
        new = g["fleet"] + ceil(
            (active - sum(x["active"] for x in lines)) * (1 + D["spares"])
        )
        fleet += new
        stock, stations, systems, run = [
            lo + (base - lo) * weight
            for lo, base in zip(g["costs"]["low"], g["costs"]["base"])
        ]
        trains = stock * (new - g["fleet"]) / g["fleet"]
        vehicles += trains
        works += (
            ratio * (stations * D["station_fraction"] + systems * D["systems_fraction"])
            + trains * D["depot_per_train"]
        )
        operating += ratio * run
        for x in part:
            x["group_fleet"] = new
            x["original_group_fleet"] = g["fleet"]
        service.extend(part)
    if len(service) != r["lines"] or not isclose(
        sum(m["trips"] for m in markets), sum(urban.values()) * scale * 365
    ):
        raise ValueError("Service allocation mismatch")
    original_hours = sum(
        x["fraction_of_service_hours"] * x["peak_flow_fraction"] * 18
        for x in PROFILE["time_profile"]
    )
    original_peak_entries = r["trips"] / 365 / original_hours
    extra_entries = max(0, sum(urban.values()) * scale / hours - original_peak_entries)
    gates = ceil(extra_entries / D["gate_per_hour"])
    works += gates * D["gate_usd_m"]
    operating += gates * D["gate_usd_m"] * D["gate_upkeep"]
    works += (vehicles + works) * (D["installation_factor"] - 1)
    bid["capital"] += works + vehicles
    bid["package"] += vehicles
    bid["opex"] += operating
    bid["events"] += [
        [15, works * D["renewal_fraction"]],
        [25, vehicles],
        [P["years"] - r["build"], 0.03 * (works + vehicles)],
    ]
    return dict(
        row,
        fleet=fleet,
        markets=markets,
        trips=sum(m["trips"] for m in markets),
        intervals=sum(m["trips"] * m["stops"] for m in markets),
        capacity=sum(2 * 18 * 365 * x["usable"] * x["gaps"] for x in service),
        service=service,
        mobility=dict(
            opening_population=population,
            rail_share=share * scale,
            extra_gates=gates,
            original_fleet=r["fleet"],
            extra_stock=vehicles,
            extra_infrastructure=works,
            extra_operations=operating,
            annual_train_km=sum(x["train_km"] for x in service),
            active_trains=sum(x["active"] for x in service),
            market_scale=scale,
            capital_weight=weight,
            max_tph=max(x["tph"] for x in service),
            frequency_hold=any(x["tph"] > D["max_tph"] for x in service),
        ),
    )


def scale_for(row, rate, target):
    paid = sum(
        m["trips"]
        * (1 + rate * m["km"] / fare(m["stops"])) ** P["commercial"]["elasticity"]
        for m in row["markets"]
    )
    return target * 365 / (paid * PROFILE["collection_fraction"])
