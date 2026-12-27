"""Independent arithmetic checks on the published Iraqi concession schedules."""
import csv
import json
import math
import tomllib
from collections import defaultdict
from pathlib import Path

from . import ROOT
from .publication import _ordinary_file, digest

IRAQ = Path("cities/Iraq")
COMPANY = IRAQ / "Iraqi-Railway-Company"


def equal(actual, expected, context):
    # annual.csv is rounded to eight decimal places in USD millions.
    if not math.isclose(float(actual), expected, abs_tol=1e-6, rel_tol=1e-10):
        raise ValueError(f"{context} differs ({actual} vs {expected})")


def indexed(rows, *fields):
    result = {}
    for row in rows:
        key = tuple(row[f] for f in fields)
        if key in result:
            raise ValueError(f"Duplicate concession row {key}")
        result[key] = row
    return result


def service(case, lines, policy, collection):
    name = case["network"], case["scenario"]
    mobility = policy["mobility"]
    quiet = 18 - mobility["peak_hours"] - mobility["shoulder_hours"]
    hours = (mobility["peak_hours"] + mobility["shoulder_hours"] * mobility["shoulder_load"]
             + quiet * mobility["quiet_load"]) * (1 + mobility["reverse"])
    paid = revenue = distance = active = fleet = maximum = 0
    groups = defaultdict(list)
    for line in lines:
        key = (*name, line["group"], line["line"])
        groups[line["group"]].append(line)
        gaps = int(line["gaps"])
        stops = float(line["stops_per_trip"])
        daily = float(line["daily"])
        peak = daily * stops / (hours * gaps * (1 if gaps == 1 else mobility["section"]))
        equal(line["peak"], peak, (key, "peak"))
        capacity = float(line["places"]) * .85 * .99
        tph = max(float(line["original_tph"]), math.ceil(peak / capacity))
        equal(line["tph"], tph, (key, "frequency"))
        equal(line["usable"], capacity * tph, (key, "places"))
        equal(line["seconds"], 3600 / tph, (key, "headway"))
        maximum = max(maximum, tph)
        sets = max(int(line["original_active"]),
                   int(line["circuits"]) * math.ceil(float(line["cycle_minutes"]) * tph / 60))
        equal(line["active"], sets, (key, "in service"))
        active += sets
        km = float(line["original_train_km"]) * tph / float(line["original_tph"])
        equal(line["train_km"], km, (key, "train km"))
        distance += km
        base = policy["entry"] + stops * policy["stop"]
        price = base + float(case["km_rate"]) * float(line["km_per_trip"])
        journeys = daily * collection * (price / base) ** policy["commercial"]["elasticity"]
        equal(line["ticket"], price, (key, "fare"))
        equal(line["paid_daily"], journeys, (key, "paid journeys"))
        paid += journeys
        revenue += journeys * price
    for group in groups.values():
        extra = sum(int(x["active"]) - int(x["original_active"]) for x in group)
        total = int(group[0]["original_group_fleet"]) + math.ceil(extra * (1 + mobility["spares"]))
        for row in group:
            equal(row["group_fleet"], total, (name, row["group"], "fleet"))
        fleet += total
    for field, value in dict(fleet=fleet, active=active, spares=fleet-active, max_tph=maximum,
                             train_km=distance, paid_daily=paid, ticket=revenue/paid).items():
        equal(case[field], value, (name, field))
    if (maximum > mobility["max_tph"]) != (case["review"] == "Frequency hold"):
        raise ValueError(f"Frequency disposition differs for {name}")
    return revenue * 365 / 1e6


def shareholder(bid, annual, cash, years):
    name = bid["network"]
    if set(cash) != set(range(years+1)):
        raise ValueError(f"Incomplete shareholder schedule for {name}")
    equal(cash[0], -float(bid["formation"]), (name, "formation"))
    opening = min(year for year, row in annual.items() if float(row["debt_service"])) - 1
    held = float(bid["working"]) + float(bid["debt_reserve"])
    debt = 0
    for year, row in sorted(annual.items()):
        def amount(field):
            return float(row[field])
        payment = amount("partner_service") + amount("buyer_service")
        draw = amount("partner_draw") + amount("buyer_draw")
        debt += draw + amount("interest") - payment
        equal(row["debt_balance"], debt, (name, year, "debt"))
        net = (amount("fares") + amount("commercial") + amount("service_fee") + amount("release")
               - amount("opex") - amount("reserve") - payment - amount("fees") - amount("capital")
               + draw + held * ((year == years) - (year == opening)))
        equal(cash[year], net, (name, year, "shareholder cash"))
    equal(debt, 0, (name, "final debt"))
    equal(bid["total_equity_calls"], -sum(v for v in cash.values() if v < 0), (name, "equity"))
    equal(sum(v / (1 + float(bid["irr"])) ** y for y, v in cash.items()), 0, (name, "IRR"))


def verify(root=ROOT):
    root = Path(root)
    folder = root / COMPANY
    manifest = json.loads((folder / "manifest.json").read_bytes())
    for section, base in (("inputs", root), ("outputs", root / IRAQ)):
        if not manifest[section]:
            raise ValueError("Empty concession receipt")
        for path, expected in manifest[section].items():
            if digest(_ordinary_file(base, path)) != expected:
                raise ValueError(f"Stale Iraq concession {path}")

    def rows(file):
        with (folder / file).open(newline="") as stream:
            return list(csv.DictReader(stream))

    policy = tomllib.loads((root / IRAQ / "plan.toml").read_text())
    profile = json.loads((root / "engineering/city_reports/planning-policy.json").read_bytes())["finance"]
    cases = indexed(rows("demand.csv"), "network", "scenario")
    bids = indexed(rows("independent.csv"), "network")
    expected = {(n, k) for n, in bids for k in ("independent", "matched strong")}
    expected.update((n, "matched range " + k) for n in policy["mobility"]["targets"] for k in ("low", "high"))
    if set(cases) != expected:
        raise ValueError("Concession scenario inventory differs")
    required = {f"Proposals/{n}.pdf" for n, in bids} | {
        "Investment-plan.pdf", "independent.csv", "staffing.csv", "service.csv",
        "demand.csv", "annual.csv", "investor-cash.csv"}
    if not all("Iraqi-Railway-Company/" + f in manifest["outputs"] for f in required):
        raise ValueError("Incomplete concession receipt")
    lines = defaultdict(list)
    for (n, k, _, _), row in indexed(rows("service.csv"), "network", "scenario", "group", "line").items():
        lines[n, k].append(row)
    if set(lines) != expected:
        raise ValueError("Service scenario inventory differs")
    schedules = defaultdict(dict)
    for (n, k, y), row in indexed(rows("annual.csv"), "name", "scenario", "year").items():
        schedules[n, k][int(y)] = row
    investors = defaultdict(dict)
    for (n, _, y), row in indexed([x for x in rows("investor-cash.csv") if x["case"] == "independent"],
                                  "network", "case", "year").items():
        investors[n][int(y)] = float(row["net_equity_usd_m"])
    years = policy["years"]
    for key, case in cases.items():
        fares = service(case, lines[key], policy, profile["collection_fraction"])
        schedule = schedules[key]
        if set(schedule) != set(range(1, years+1)):
            raise ValueError(f"Incomplete concession term for {key}")
        start = min(y for y, row in schedule.items() if float(row["paid_m"]))
        for y, row in schedule.items():
            age = y - start
            ramp = 0 if age < 0 else (policy["ramp"] + [1])[min(age, len(policy["ramp"]))]
            equal(row["fares"], fares * ramp * (1+policy["inflation"])**age, (key, y, "fares"))
        if key[1] == "independent":
            bid = bids[key[0],]
            for field in ("paid_daily", "max_tph", "fleet", "irr"):
                equal(bid[field], float(case[field]), (key, field))
            shareholder(bid, schedule, investors[key[0]], years)
    return dict(bids=len(bids), cases=len(cases), lines=sum(map(len, lines.values())))


if __name__ == "__main__":
    print(verify())
