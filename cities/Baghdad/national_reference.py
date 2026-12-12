"""Read the published metropolitan cost case for Iraq's national study.

Run from the repository with python3 cities/Baghdad/national_reference.py.
The output is an identity and scope check, never an additional capital line.
"""

import hashlib
import json
from math import isclose, isfinite
from pathlib import Path


def reference(raw):
    case = json.loads(raw)
    if case["schema"] != "osr-baghdad-metropolitan/1":
        raise ValueError("Unsupported metropolitan publication")
    cost, summary, network = case["cost"], case["summary"], case["network"]
    if len({obj["candidate_id"] for obj in (network, summary, cost)}) != 1:
        raise ValueError("Mixed Baghdad candidate IDs")
    service, power = cost["service"], cost["power"]
    lines = service["rolling_stock_lines"]
    if lines.keys() != network["lines"].keys() or len(lines) != summary["lines"]:
        raise ValueError("Costed services differ from the network")
    sites = {s for line in network["lines"].values() for s in line["station_ids"]}
    km = sum(line["route_km"] for line in lines.values())
    if len(sites) != summary["stations"] or round(km, 2) != summary["route_km"]:
        raise ValueError("Route distance or station count mismatch")
    gwh = service["running_train_km_year"] * power["grid_kwh_per_train_km_allowance"] / 1e6
    capital = cost["cost_cases"]["base"]["installed_planning_usd_m"]
    if not all(isfinite(v) and v > 0 for v in (km, gwh, capital)):
        raise ValueError("Invalid planning quantity")
    if not isclose(gwh, power["annual_grid_gwh"], rel_tol=1e-10):
        raise ValueError("Inconsistent annual grid allowance")
    base = cost["cost_cases"]["base"]
    operations = sum(base["annual_operations_usd_m"].values())
    if not isclose(operations, base["annual_operations_total_usd_m"], rel_tol=1e-10):
        raise ValueError("Annual cost components do not reconcile")
    years, rate = cost["years"], cost["discount_rate"]
    # The city owns opening dates and fares. Retain all components due at the same age.
    renewals = base["renewals"]
    if any(not 1 <= r["year"] <= years or r["usd_m"] < 0 for r in renewals):
        raise ValueError("Invalid renewal age or cost")
    present = capital + sum(operations / (1 + rate) ** y for y in range(1, years + 1))
    present += sum(r["usd_m"] / (1 + rate) ** r["year"] for r in renewals)
    if not isclose(present, base["whole_life_present_usd_m"], rel_tol=1e-10):
        raise ValueError("Whole-life cost does not reconcile")
    return {
        "contract": "iraq.transition/1",
        "status": "assumed",
        "coverage": "Baghdad proposed full metropolitan network, base planning case",
        "publication_id": case["publication_id"],
        "candidate_id": cost["candidate_id"],
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "services": sorted(lines),
        "unique_stations": len(sites),
        "route_km": round(km, 6),
        "costed_headway_s": service["directional_headway_s"],
        "annual_grid_gwh": gwh,
        "annual_train_km": service["running_train_km_year"],
        "annual_operations_usd_m": operations,
        "renewals_by_operating_year": renewals,
        "operating_years": years,
        "installed_planning_usd_m": capital,
    }


if __name__ == "__main__":
    data = Path(__file__).with_name("metropolitan-network.json").read_bytes()
    print(json.dumps(reference(data), indent=2))
