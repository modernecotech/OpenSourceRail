"""One priced investment release across the operator, service and funding studies."""

from copy import deepcopy
from pathlib import Path
import json
from math import fsum, isclose

from engineering import operating_reserves as reserve
from engineering.station_rail.common import identity
from . import (
    factory,
    feeder_publication as feeder,
    industrial,
    installation,
    parallel,
    raises,
    reserve_cases,
    reserve_experiments,
    reserve_funding,
    reserve_system as rs,
    stage_publication,
)
from .capital import write_csv
from .feeder_inputs import ORDERS, OPENINGS, SPEC as BUS, load
from .inputs import ROOT, HERE

SOURCES = [
    industrial.SPEC,
    installation.SPEC,
    parallel.SPEC,
    BUS,
    ROOT / "engineering/operating-reserves.toml",
    ROOT / "engineering/operating_reserves.py",
    ROOT / "engineering/feeder_service.py",
    HERE / "delivery.toml",
]


def plain(value):
    return json.loads(json.dumps(value, allow_nan=False, default=lambda a: a.item()))


def save_json(path, data):
    path.write_text(
        json.dumps(
            plain(data), sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False
        )
        + "\n"
    )


def organise(tables, cases, available):
    pair, flow = available[rs.PREFERRED]
    payments = [p for _, p in flow]
    for n, p in enumerate(payments):
        # Use the actual payment record without summing either concession twice.
        if p["terms"]["stages"] != n + 1 or not isclose(
            p["terms"]["all_in"], fsum(v["total"] for v in p["facilities"])
        ):
            raise ValueError("Calls and contracts disagree")
    payroll = list(installation.wage_terms())
    tables["daily-pay"] = payroll
    tables["installation-basis"] = [
        dict(
            **installation.supports(),
            **{k: v for k, v in installation.TERMS.items() if type(v) in (int, float)}
        )
    ]
    for i, label in enumerate(ORDERS):
        for k, (_, cash) in available.items():
            tables["stage-bill"].append(
                dict(
                    configuration=k,
                    order=i + 1,
                    scope="upkeep",
                    item="minibus",
                    increment_m=cash[i][0]["annual_bus_increment_m"],
                )
            )
    for name, data in tables.items():
        if not data or any(r.keys() != data[0].keys() for r in data):
            raise ValueError("Missing or inconsistent data " + name)
        if any(isinstance(v, (dict, list, tuple)) for r in data for v in r.values()):
            raise ValueError("Non-scalar cost " + name)
    return dict(
        preference=rs.PREFERRED,
        tables=tables,
        cases=cases,
        pair=pair,
        alone=payments[0],
        both=payments[1],
        wages=payroll,
        assumptions=dict(
            reserve=reserve.POLICY,
            labour=installation.TERMS,
            train_works=industrial.T,
            calendar=parallel.T,
        ),
        contract_awarded=False,
        finance_approved=False,
        physical_acceptance=False,
        concession_approved=False,
    )


def record(folder, review):
    folder.mkdir(exist_ok=True)
    tall = {}
    for name, rows in review["tables"].items():
        raw = feeder.csv_bytes(plain(rows))
        (folder / (name + ".csv")).write_bytes(raw)
        tall[name] = len(rows)
    core = {
        k: v for k, v in review.items() if k not in ("pair", "alone", "both", "tables")
    }
    core["tables"] = tall
    core["study"] = identity(plain(core))
    save_json(folder / "basis.json", core)


def relabel(cash, label):
    p = deepcopy(cash)
    p["terms"]["case"] = label
    for row in p["annual"] + p["quarterly"]:
        row["case"] = label
    return p


def compact(p):
    return {k: v for k, v in p.items() if k not in ("accounts", "quarterly")}


def purchases(pair):
    """Expose the physical and financial additions beyond the supplier basket."""
    for i, row in enumerate(pair):
        d = row["delivery"]
        yield dict(
            stage=i + 1,
            first_km=row["km"],
            interval=row["interval"],
            working=d["supply"]["active_fleet"],
            sets=row["fleet"],
            cars=row["cars"],
            parent=row["assembly"],
            revision=row["reserve_id"],
            evaluation=row["reserve_evaluation"],
        )


def replace_primary(root, review):
    """Keep the original engineering account behind a clearly labelled comparison."""
    name = root / "Baghdad-stages"
    old = name / "reference"
    old.mkdir(exist_ok=True)
    for item in (
        "annual.csv",
        "quarterly.csv",
        "tests.csv",
        "facilities.csv",
        "subscriptions.csv",
        "tranches.csv",
        "bills.csv",
        "renewals.csv",
        "lenders.csv",
        "issues.csv",
        "plan.json",
        "construction.csv",
        "routes.csv",
    ):
        (name / item).replace(old / item)
    guide = name / "README.md"
    import re

    prior = guide.read_text()
    prior = re.sub(
        r"\]\((?!https?://|\.\.|#)([-.\w]+\.(?:json|csv))\)",
        lambda m: "](reference/" + m[1] + ")" if (old / m[1]).is_file() else m[0],
        prior,
    )
    (name / "Reference.md").write_text(
        "# Construction comparison only\n\n[Use the current commercial programme and costs](README.md) for decisions. "
        "The following controls retain the former engineering account for reproduction.\n\n"
        + prior
    )
    (old / "README.md").write_text(
        "# Reproduction inputs\n\n"
        "The earlier cash and construction controls keep their matched rates and programmes. "
        "See the [current investment plan](../README.md) and [engineering scope](../Reference.md).\n"
    )
    pair = review["pair"]
    full = relabel(review["both"], "two closes")
    first = relabel(review["alone"], "first only")
    stages = [full, first]
    for key, path in (("quarterly", "quarterly"), ("annual", "annual")):
        write_csv(name / (path + ".csv"), [r for p in stages for r in p[key]])
    write_csv(name / "tests.csv", [p["terms"] for p in stages])
    write_csv(
        name / "facilities.csv",
        [
            dict(
                case=p["terms"]["case"],
                **{k: v for k, v in row.items() if k != "partial"}
            )
            for p in stages
            for row in p["facilities"]
        ],
    )
    write_csv(
        name / "subscriptions.csv",
        [
            dict(case=p["terms"]["case"], pricing=k, investor=owner, **s)
            for p in stages
            for k in ("investors", "repriced")
            for owner, s in p[k].items()
        ],
    )
    write_csv(name / "tranches.csv", [r for group in full["accounts"] for r in group])
    write_csv(name / "lenders.csv", list(raises.credit_exposure(full)))
    pricing = raises.price_second_issue(full, first)
    write_csv(name / "issues.csv", pricing["groups"])
    tables = review["tables"]

    def selected(key):
        return [x for x in tables[key] if x["configuration"] == rs.PREFERRED]

    for key, path in (
        ("stage-bill", "bills"),
        ("renewals", "renewals"),
        ("concurrent", "routes"),
        ("crews", "construction"),
        ("installation", "labour-order"),
    ):
        write_csv(
            name / (path + ".csv"),
            [x for x in selected(key) if x.get("network", "Order1") in ORDERS],
        )
    write_csv(name / "revisions.csv", list(purchases(pair)))
    save_json(
        name / "plan.json",
        dict(
            guidance=dict(raises.RULES, **review["assumptions"]),
            orders={raises.PEAK: pair},
            primary=compact(full),
            first=compact(first),
            issue=pricing,
            scenarios="../Reserves/finance-tests.csv",
            normal_fare=raises.TICKET,
            price_level="2026 USD million",
            basis="Commercial delivery. Cumulative physical orders and incremental financial closes.",
            control="reference/plan.json",
            financial_close=False,
            construction_release=False,
            raw_boardings="Prior to feeders. Passenger and revenue commitments are in the financial cases.",
            physical_acceptance=False,
        ),
    )
    brief = root / "First-lines" / "summary.json"
    original = json.loads(brief.read_text())
    original.update(
        investment={k: review["cases"][k][rs.PREFERRED] for k in OPENINGS},
        investment_basis="Four-minute operation with return feeders. Earlier geometry and financial controls are under candidate.",
        price_sensitivity="../Reserves/opening-fares.csv",
    )
    save_json(brief, original)


def publish(root, rows, first, stages, results, sources):
    from . import reserve_reader, reserve_pages

    layouts = {g["name"]: g for g in load(root)}
    tables, cases, available = reserve_cases.calculate(
        rows, first, stages, results, layouts
    )
    reserve_funding.solar_only(tables, stages)
    reserve_funding.test_funding(tables, available, layouts)
    reserve_funding.hourly(tables, available[rs.PREFERRED][0][0])
    reserve_experiments.enquiries(tables, first, cases, available)
    review = organise(tables, cases, available)
    sources.update(SOURCES)
    path = root / "Reserves"
    record(path, review)
    replace_primary(root, review)
    reserve_reader.write(path, review)
    reserve_pages.standalone(path, review, sources)
    return review
