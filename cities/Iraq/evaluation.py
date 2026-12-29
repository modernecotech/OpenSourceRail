"""Independent concession candidates with matched construction controls."""

import json
from pathlib import Path
from functools import lru_cache

from engineering.station_rail.common import identity, digest
from engineering.outline import metro_network
from .survey import HERE, ROOT, IQ, PARAM, A, REGION, WORK, CITIES
from .profile import elevated
from .construction import price, CASES
from .screening import read, save
from .corridors import validate


def folder(name):
    if name == REGION:
        return HERE / name
    if name == "Baghdad":
        return ROOT / "cities" / name / "concession"
    return IQ / name / "engineering/metropolitan"


def source(name):
    return folder(name) / "study.json.gz"


def baselines():
    d = json.loads((ROOT / "cities/Baghdad/metropolitan-network.json").read_bytes())
    return d["source_sha256"]


@lru_cache(maxsize=1)
def common():
    files = [
        HERE / (p + ".py")
        for p in (
            "survey",
            "geography",
            "corridors",
            "urban",
            "avoidance",
            "curves",
            "screening",
            "profile",
            "construction",
            "girder_delivery",
            "evaluation",
        )
    ]
    from . import factory, weather

    files.extend(factory.sources())
    files.extend(
        [
            HERE / "energy.py",
            HERE / "local_cost.py",
            HERE / "weather.py",
            weather.SAMPLE,
            HERE / "metro.toml",
            HERE / REGION / "design.toml",
            ROOT / "cities/Baghdad/metropolitan-network.json",
            ROOT / "engineering/outline/metro_network.py",
            ROOT / "engineering/outline/city_civil.py",
            ROOT / "engineering/station_rail/common.py",
        ]
    )
    for file, value in baselines().items():
        if digest(ROOT / file) != value:
            raise ValueError("Baghdad source changed " + file)
    return {str(f.relative_to(ROOT)): digest(f) for f in files}


def dependencies(name):
    local = [(IQ / n / "city.json") for n in (CITIES if name == REGION else [name])]
    if name == REGION:
        local.append(HERE / "regional_access.py")
    if name not in ("Baghdad", REGION):
        local.extend(
            IQ / name / "engineering/outline" / f
            for f in ("stations.csv", "summary.json")
        )
    return common() | {str(p.relative_to(ROOT)): digest(p) for p in local}


def challenge(case, system):
    return dict(
        candidate=case["net"]["candidate_id"],
        evaluation=system["evaluation_id"],
        checks=case["checks"],
        stations=len(case["net"]["stations"]),
        lines=len(case["net"]["lines"]),
        route_km=system["quantities"]["service_route_km"],
        ground_km=system["quantities"].get("ground_m", 0) / 1000,
        people=case["access"]["people"],
        near=case["access"]["near"],
        one_way_s={
            k: row["one_direction_running_and_dwell_s"]
            for k, row in system["service"]["rolling_stock_lines"].items()
        },
        radius_m={
            k: row["speed_screen"]["sampled_minimum_radius_m"]
            for k, row in system["service"]["rolling_stock_lines"].items()
        },
        minimum_inside_m={
            k: row["speed_screen"]["minimum_inside_radius_m"]
            for k, row in system["service"]["rolling_stock_lines"].items()
        },
        minimum_radius_holds=sum(
            row["speed_screen"]["minimum_radius_holds"]
            for row in system["service"]["rolling_stock_lines"].values()
        ),
        fleet=system["service"]["fleet_trainsets"],
        cars=system["service"]["cars"],
        train_km=system["service"]["running_train_km_year"],
        paid_casting_and_deck=system["workforce"]["paid_deck_and_casting_hours"],
        stock_days=system["programme"]["last_standard_deck_day"],
        supply=system["power"]["nominal_supply_sites"],
        installed={
            k: t["installed_planning_usd_m"] for k, t in system["cost_cases"].items()
        },
        whole_life={
            k: t["whole_life_present_usd_m"] for k, t in system["cost_cases"].items()
        },
    )


def assess(gis):
    name = gis["name"]
    if gis["source_sha256"] != dependencies(name):
        raise ValueError("Stale survey " + name)
    cases = gis["cases"]
    active = cases["extended"]
    controls = {}
    cache = {}
    # Pricing the through service at ground and elevated, before any change
    # to frequency or fare, isolates the construction decision.
    for title, case in cases.items():
        if not case["net"]["lines"]:
            raise ValueError("Empty set is not a service")
        validate(case["net"], gis["scale"])
        token = identity([case["net"], case["profile"]])
        if token not in cache:
            cache[token] = price(case["net"], case["profile"], gis["scale"], name=name)
        controls[title] = cache[token]
    full = controls["extended"]
    raised = price(
        active["net"],
        elevated(active["profile"]),
        gis["scale"],
        name=name,
        surface=active["profile"],
    )
    if raised["service"] != full["service"] or any(
        raised["power"][k] != full["power"][k]
        for k in ("nominal_supply_sites", "nominal_protection_sections")
    ):
        raise ValueError("Changed service or omitted power")
    costs = {}
    measures = {}
    for key, result in (controls | {"raised": raised}).items():
        case = cases.get(key, active)
        row = challenge(case, result)
        costs[key] = row
        m = case["access"]
        holds = [
            "Vertical geometry, utilities, property, accessibility and safety approvals remain open.",
            "Procurement prices and ridership require independent validation.",
        ]
        if any(
            x < PARAM["alignment"]["target_radius_m"] for x in row["radius_m"].values()
        ):
            holds.append(
                "Trial curvature below the concept target. Recheck speed, transition and vehicle limits."
            )
        if row["minimum_radius_holds"]:
            holds.append(
                f"{row['minimum_radius_holds']} inside radii are below the girder screen. "
                "Rework the alignment, clearances and structure before setting speeds."
            )
        if case["checks"]["unlinked_stations"]:
            holds.append("Confirm street entrances at isolated platforms.")
        if any(t["slower_margin_kwh"] < 0 for t in result["power"]["lines"].values()):
            holds.append(
                "Restore charge power or extend dwell after thermal derating or a late connection."
            )
        if case["checks"]["stop_gaps"]:
            holds.append("Investigate long or close station intervals.")
        if case["checks"]["sensitive_area_conflicts"]:
            holds.append("Unresolved restricted-area conflict.")
        measures[key] = dict(
            scope=dict(
                walking=identity([gis["box"], PARAM["inputs"], A]),
                service="Baghdad-six-minute-18h",
                cost="Iraq-local-battery-2026-30y",
            ),
            population_access_pct={
                "WorldPop-2026": 100 * m["people"] / m["population"]
            },
            destination_walk_m={
                k: m["settlement_walk_m"].get(k) for k in gis["targets"]
            },
            holds=holds,
            installed_cost=row["installed"]["optimised"],
            whole_life_cost=row["whole_life"]["optimised"],
            route_count=row["lines"],
            station_count=row["stations"],
        )
    compare = metro_network.compare(
        measures,
        required_destinations=gis["targets"],
        population_grids=["WorldPop-2026"],
        walk_limit_m=A["walk_m"],
        reference_id="raised",
    )
    if compare["eligible_economic_lead"] is not None:
        raise ValueError("Premature cost selection")
    ground = full["quantities"].get("ground_m", 0)
    if ground <= 0:
        raise ValueError("No suburban surface option " + name)
    savings = {}
    for k in CASES:
        delta = costs["raised"]["installed"][k] - costs["extended"]["installed"][k]
        pv = costs["raised"]["whole_life"][k] - costs["extended"]["whole_life"][k]
        c = full["cost_cases"][k]
        savings[k] = dict(
            installed_usd_m=delta,
            present_usd_m=pv,
            per_ground_km_usd_m=delta * 1000 / ground,
            no_station_credit_usd_m=delta - c["uncut_station_increment_usd_m"],
            full_common_and_stations_usd_m=delta
            - c["uncut_station_increment_usd_m"]
            - c["full_common_increment_usd_m"],
        )
    study = dict(
        name=name,
        schema=PARAM["method"],
        source_sha256=dependencies(name),
        inputs=PARAM,
        geography=gis,
        comparison=compare,
        costs=costs,
        systems=full,
        raised=raised,
        savings=savings,
        physical_acceptance=False,
        procurement_release=False,
        operating_release=False,
    )
    study["study_id"] = identity(study)
    return study


def worker(name):
    path = WORK / "gis" / (name + ".gz")
    d = assess(read(path))
    save(WORK / "priced" / (name + ".gz"), d)
    x = d["costs"]["extended"]
    print(
        name,
        round(x["route_km"], 2),
        round(x["ground_km"], 2),
        x["stations"],
        x["fleet"],
        round(x["installed"]["optimised"]),
        round(d["savings"]["optimised"]["installed_usd_m"], 2),
        flush=True,
    )


def verified(path):
    data = read(path)
    name = data["name"]
    if name not in (*[p.parent.name for p in IQ.glob("*/city.json")], REGION) or (
        path.name == "study.json.gz" and path != source(name)
    ):
        raise ValueError("Unexpected city identity")
    if (
        data["physical_acceptance"]
        or data["procurement_release"]
        or data["operating_release"]
    ):
        raise ValueError("Premature release")
    token = data.pop("study_id")
    if identity(data) != token or data["source_sha256"] != dependencies(name):
        raise ValueError("Rebuild the metropolitan evidence for " + name)
    data["study_id"] = token
    return data
