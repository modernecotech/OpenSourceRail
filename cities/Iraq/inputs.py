"""Replay selected railway quantities. Monetary units are USD millions."""

import json
from functools import lru_cache
from math import ceil
from .survey import HERE, ROOT, IQ, NAMES, REGION
from .evaluation import source, verified, CASES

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


@lru_cache(maxsize=len(NAMES))
def study(name):
    d = verified(source(name))
    if d["name"] != name:
        raise ValueError("Unknown network " + name)
    return d


def railway(name):
    """One physical network and one service plan per independent concession."""
    record = study(name)
    cost = record["systems"]
    active = record["geography"]["cases"]["extended"]
    net = active["net"]
    q = cost["quantities"]
    s = cost["service"]
    lines = s["rolling_stock_lines"]
    if (
        q["tunnel_km"]
        or q["ground_m"] <= 0
        or cost["candidate_id"] != net["candidate_id"]
        or set(lines) != set(net["lines"])
        or (name == "Baghdad" and len(lines) != 8)
    ):
        raise ValueError("Concession identity " + name)
    # Allow the standard deck programme and at least six further months
    # for fit-out and trials. Other activities could delay service further.
    build = max(
        9 if name == "Baghdad" else 8 if name == REGION else 5,
        ceil(cost["programme"]["last_standard_deck_day"] / 365 + 0.5),
    )
    if build > 10:
        raise ValueError("Rephase construction and renewals " + name)
    demand = [
        (
            BAGHDAD_PEAK,
            s["nominal_places_per_hour_direction"] * 0.85 * 0.99,
            s["operating_hours_day"],
            s["running_train_km_year"] / s["running_train_km_day"],
            l["station_calls"] - int(not net["lines"][k]["loop"]),
        )
        for k, l in lines.items()
    ]
    data = dict(
        name=name,
        km=q["service_route_km"],
        ad_km=q["elevated_m"] / 1000,
        ground_km=q["ground_m"] / 1000,
        ramp_km=q["ramp_m"] / 1000,
        suburban_km=q["suburban_m"] / 1000,
        elevated_sites=q["station_sites"] - q["ground_sites"],
        savings=record["savings"],
        lines=len(lines),
        sites=q["station_sites"],
        fleet=s["fleet_trainsets"],
        build=build,
        source=cost["candidate_id"],
        evaluation=record["study_id"],
        service_limits=[list(row) for row in demand],
        **market(demand),
    )
    data.update(budgets(cost, build))
    return data


def export_lines(row):
    scope = export_policy()
    group = dict(row["direct_scope_usd_m"], design=row["design_usd_m"])
    for label, share in scope.items():
        if not 0 < share <= 1:
            raise ValueError("Export scope")
        yield dict(
            item=label,
            gross=group[label],
            fraction=share,
            included=group[label] * share,
        )


@lru_cache(maxsize=1)
def export_policy():
    import tomllib

    return tomllib.loads((HERE / "funding.toml").read_text())["package"]


def budgets(cost, build):
    from .finance import YEARS, P

    data = {}
    for c, row in cost["cost_cases"].items():
        direct = row["direct_scope_usd_m"]
        # Ask for support only on the potential export element.
        package = sum(v["included"] for v in export_lines(row))
        data[c] = dict(
            capital=row["installed_planning_usd_m"],
            land_saved=sum(row["yard_rent_removed_usd_m"].values())
            * row["installed_planning_usd_m"]
            / row["direct_total_usd_m"],
            package=package,
            workforce=0,  # No separable payroll credit at the source.
            opex=row["annual_operations_total_usd_m"],
            # Only renew assets in use after the spend. Price handback on
            # expiry, including the return of the last serviceable sets.
            events=[
                [e["year"], e["usd_m"]]
                for e in row["renewals"]
                if 0 < e["year"] < YEARS - build
            ]
            + [[YEARS - build, P["handback_share"] * row["installed_planning_usd_m"]]],
        )
    return data


def rebuild():
    rows = [railway(n) for n in NAMES if n != REGION]
    if len(rows) != 18 or rows[0]["name"] != "Baghdad":
        raise ValueError("Review Iraq concession scope")
    return rows
