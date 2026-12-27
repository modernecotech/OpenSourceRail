"""Replay selected railway quantities. Monetary units are USD millions."""

import json
from pathlib import Path
from math import ceil
from copy import deepcopy
from engineering.outline import (
    city_inputs,
    city_atlas,
    coordinator,
    planning_adapter,
    completion_publication,
    city_project_cost,
)
from cities.Baghdad import metropolitan_publication
from engineering.station_rail.common import identity

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IQ = ROOT / "cities/catalogue/west-asia/Iraq"
CASES = ("low", "base", "high")
PROFILE = json.loads(
    (ROOT / "engineering/city_reports/planning-policy.json").read_text()
)["finance"]


BAGHDAD_PEAK = 4000


def market(lines, p=PROFILE):
    """Annual linked trips and passenger intervals at full assumed demand."""
    hours = sum(
        t["fraction_of_service_hours"] * t["peak_flow_fraction"]
        for t in p["time_profile"]
    )
    rides = stops = capacity = 0
    for peak, usable, span, days, gaps in lines:
        if not 0 < peak <= usable or gaps < 1:
            raise ValueError("Peak outside service envelope")
        segments = (
            peak
            * span
            * days
            * hours
            * (1 + p["reverse_direction_peak_fraction"])
            * p["mean_section_to_peak_section_load_ratio"]
            * gaps
        )
        stops += segments
        rides += segments / max(1, gaps * p["average_trip_fraction_of_line_length"])
        capacity += 2 * usable * span * days * gaps
    return dict(
        trips=rides / p["boardings_per_linked_trip"], intervals=stops, capacity=capacity
    )


def outline(name, ctx):
    slug = name.lower()
    seed = city_atlas._read(
        ROOT / completion_publication.PUBLICATION / f"cities/{slug}.json.gz"
    )["planning_seed"]
    city, service = planning_adapter._reconstruct(seed, ROOT, ctx)
    lines = service["line_services"]

    def price(context):
        return city_project_cost.evaluate_city_cost(
            city, lines, context, policy=seed["rules"]
        )

    original = price(ctx["engineering"])
    if original["evaluation_id"] != seed["source_cost_evaluation_id"]:
        raise ValueError(name + " source cost drift")
    adjusted = dict(ctx["engineering"], spec=deepcopy(ctx["engineering"]["spec"]))
    adjusted["spec"]["capital"]["land_iqd_per_m2"] = [0.0] * 3
    cost = price(adjusted)
    r = cost["resources"]
    demand = []
    for l in lines:
        req = l["requirements"]
        demand.append(
            (
                req["peak_demand_pphpd"],
                l["service"]["planning_usable_capacity_pphpd"],
                req["operating_hours_per_day"],
                req["operating_days_per_year"],
                req["stations"] - int(l["shape"] == "radial"),
            )
        )
    capital = cost["capital_lines"]
    walk = next(l for l in capital if l["key"] == "protected-elevated-walkways")
    data = dict(
        name=name,
        km=r["network_route_km"],
        ad_km=walk["quantity"]["track_m"] / 2000,
        sites=r["access_sites"],
        lines=len(lines),
        fleet=r["total_trainsets"],
        build=5,
        source=original["evaluation_id"],
        evaluation=cost["evaluation_id"],
        **market(demand),
    )
    for i, c in enumerate(CASES):
        life = cost["lifecycle_lines"]
        events = []
        for line in life:
            for e in line["quantity"].get("events", []):
                if e["case"] == c:
                    events.append(
                        [
                            ceil(e["year"]),
                            e["present_value_usd"]
                            * (1 + r["real_discount_rate"]) ** e["year"]
                            / 1e6,
                        ]
                    )
            if line["scope"] == "disposal":
                events.append(
                    [
                        r["accounting_years"],
                        line["costs_usd"][c]
                        * (1 + r["real_discount_rate"]) ** r["accounting_years"]
                        / 1e6,
                    ]
                )
        package = (
            sum(
                l["costs_usd"][c]
                for l in capital
                if l["scope"] == "rolling-stock"
                or l["key"].startswith("line-")
                and "/" in l["key"]
                or l["key"]
                in (
                    "design-prototypes-independent-review",
                    "network-auxiliary-charging",
                    "network-protected-recovery-assets",
                )
            )
            / 1e6
        )
        data[c] = dict(
            capital=cost["installed_capital_usd"][c] / 1e6,
            land_saved=(
                original["installed_capital_usd"][c] - cost["installed_capital_usd"][c]
            )
            / 1e6,
            package=package,
            workforce=r["annual_operations_usd"][c] / 1e6,
            opex=sum(
                l["quantity"]["annual_usd"][i]
                for l in life
                if "annual_usd" in l["quantity"]
            )
            / 1e6,
            events=events,
        )
    return data


def baghdad():
    record = metropolitan_publication.evaluate()[0]
    cost = record["cost"]
    q = record["civil"]["quantities"]
    s = cost["service"]
    lines = s["rolling_stock_lines"]
    if (
        len(lines) != 8
        or q["tunnel_km"]
        or record["publication_id"]
        != json.loads(metropolitan_publication.RECORD.read_text())["publication_id"]
    ):
        raise ValueError("Review active Baghdad scope")
    demand = [
        (
            BAGHDAD_PEAK,
            s["nominal_places_per_hour_direction"] * 0.85 * 0.99,
            s["operating_hours_day"],
            s["running_train_km_year"] / s["running_train_km_day"],
            l["station_calls"] - int(not record["network"]["lines"][k]["loop"]),
        )
        for k, l in lines.items()
    ]
    data = dict(
        name="Baghdad",
        km=q["service_route_km"],
        ad_km=q["unique_guideway_km"],
        lines=len(lines),
        sites=q["station_sites"],
        fleet=s["fleet_trainsets"],
        build=9,
        source=cost["candidate_id"],
        evaluation=record["publication_id"],
        service_limits=[list(row) for row in demand],
        **market(demand),
    )
    for c, row in cost["cost_cases"].items():
        direct = row["direct_scope_usd_m"]
        package = row["design_usd_m"] + sum(
            direct[k]
            for k in (
                "vehicles",
                "line_traction_supply",
                "grid_charging_buffers",
                "brake_protection_recovery",
                "signalling_comms",
                "tooling_recovery",
            )
        )
        data[c] = dict(
            capital=row["installed_planning_usd_m"],
            land_saved=None,
            package=package,
            workforce=0,  # No separable payroll credit in Baghdad.
            opex=row["annual_operations_total_usd_m"],
            events=[[e["year"], e["usd_m"]] for e in row["renewals"]]
            + [[26, 0.03 * row["installed_planning_usd_m"]]],
        )
    return data


def rebuild():
    ctx = dict(
        engineering=coordinator.prepare(ROOT), geography=city_inputs.prepare(ROOT)
    )
    rows = []
    for path in sorted(IQ.glob("*/city.json")):
        name = path.parent.name
        row = baghdad() if name == "Baghdad" else outline(name, ctx)
        print(
            name,
            round(row["base"]["capital"]),
            round(row["intervals"] / row["trips"], 2),
            flush=True,
        )
        rows.append(row)
    if len(rows) != 18:
        raise ValueError("Review Iraq scope")
    return rows
