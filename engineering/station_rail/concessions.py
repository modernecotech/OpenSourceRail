"""Independent arithmetic checks on the published Iraqi concession schedules."""

import csv
import gzip
import json
import math
import tomllib
from collections import defaultdict
from pathlib import Path

from . import ROOT
from .publication import _ordinary_file, digest

IRAQ = Path("cities/Iraq")
DATA = IRAQ / "data"
FIRST_LINES = IRAQ / "First-lines"
STAGES = IRAQ / "Baghdad-stages"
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
    hours = (
        mobility["peak_hours"]
        + mobility["shoulder_hours"] * mobility["shoulder_load"]
        + quiet * mobility["quiet_load"]
    ) * (1 + mobility["reverse"])
    paid = revenue = distance = active = fleet = maximum = 0
    groups = defaultdict(list)
    for line in lines:
        key = (*name, line["group"], line["line"])
        groups[line["group"]].append(line)
        gaps = int(line["gaps"])
        stops = float(line["stops_per_trip"])
        daily = float(line["daily"])
        peak = (
            daily * stops / (hours * gaps * (1 if gaps == 1 else mobility["section"]))
        )
        equal(line["common_profile_peak"], peak, (key, "uniform peak"))
        role = line["passenger_pattern"]
        if name[0] == "Baghdad":
            load = mobility["baghdad_loads"]
            if role == "orbital":
                effective = (
                    (
                        mobility["peak_hours"]
                        + mobility["shoulder_hours"] * load["ring_shoulder"]
                        + quiet * load["ring_quiet"]
                    )
                    * (1 + load["ring_reverse"])
                    * load["ring_mean_section"]
                )
            elif role in ("through", "urban-gap"):
                reverse = (
                    load["commuter_reverse"]
                    if role == "through"
                    else mobility["reverse"]
                )
                effective = (
                    hours
                    / (1 + mobility["reverse"])
                    * (1 + reverse)
                    * mobility["section"]
                )
            else:
                raise ValueError("Unknown directional profile")
            peak = max(peak, daily * stops / gaps / effective)
        elif role != "standard":
            raise ValueError("Pattern outside Baghdad")
        equal(line["peak"], peak, (key, "peak"))
        capacity = float(line["places"]) * 0.85 * 0.99
        tph = max(float(line["original_tph"]), math.ceil(peak / capacity))
        equal(line["tph"], tph, (key, "frequency"))
        equal(line["usable"], capacity * tph, (key, "places"))
        equal(line["seconds"], 3600 / tph, (key, "headway"))
        maximum = max(maximum, tph)
        sets = max(
            int(line["original_active"]),
            int(line["circuits"]) * math.ceil(float(line["cycle_minutes"]) * tph / 60),
        )
        equal(line["active"], sets, (key, "in service"))
        active += sets
        km = float(line["original_train_km"]) * tph / float(line["original_tph"])
        equal(line["train_km"], km, (key, "train km"))
        distance += km
        base = policy["entry"] + stops * policy["stop"]
        price = base + float(case["km_rate"]) * float(line["km_per_trip"])
        journeys = (
            daily * collection * (price / base) ** policy["commercial"]["elasticity"]
        )
        equal(line["ticket"], price, (key, "fare"))
        equal(line["paid_daily"], journeys, (key, "paid journeys"))
        paid += journeys
        revenue += journeys * price
    for group in groups.values():
        extra = sum(int(x["active"]) - int(x["original_active"]) for x in group)
        total = int(group[0]["original_group_fleet"]) + math.ceil(
            extra * (1 + mobility["spares"])
        )
        in_service = sum(int(x["active"]) for x in group)
        spare = mobility["baghdad_spares" if name[0] == "Baghdad" else "spares"]
        total = max(total, in_service + math.ceil(in_service * spare - 1e-10))
        for row in group:
            equal(row["group_fleet"], total, (name, row["group"], "fleet"))
        fleet += total
    for field, value in dict(
        fleet=fleet,
        active=active,
        spares=fleet - active,
        max_tph=maximum,
        train_km=distance,
        paid_daily=paid,
        ticket=revenue / paid,
    ).items():
        equal(case[field], value, (name, field))
    if (maximum > mobility["max_tph"]) != (case["review"] == "Frequency hold"):
        raise ValueError(f"Frequency disposition differs for {name}")
    return revenue * 365 / 1e6


def shareholder(bid, annual, cash, years, policy, finance):
    name = bid["network"]
    if set(cash) != set(range(years + 1)):
        raise ValueError(f"Incomplete shareholder schedule for {name}")
    deposit = float(bid["export_loan"]) * (1 / policy["loan_share"] - 1)
    equal(bid["buyer_deposit"], deposit, (name, "deposit"))
    signing = (
        float(bid["loan"]) * policy["fee"]
        + float(bid["export_loan"]) * finance["premium_share"]
    )
    equal(bid["signing_charges"], signing, (name, "signing charges"))
    equal(cash[0], -float(bid["formation"]) - deposit - signing, (name, "formation"))
    equal(bid["signing_cash"], -cash[0], (name, "initial cash"))
    opening = (
        min(year for year, row in annual.items() if float(row["debt_service"])) - 1
    )
    held = float(bid["working"]) + float(bid["debt_reserve"])
    debt = 0
    for year, row in sorted(annual.items()):

        def amount(field):
            return float(row[field])

        payment = amount("partner_service") + amount("buyer_service")
        draw = amount("partner_draw") + amount("buyer_draw")
        debt += draw + amount("interest") - payment
        equal(row["debt_balance"], debt, (name, year, "debt"))
        net = (
            amount("fares")
            + amount("commercial")
            + amount("service_fee")
            + amount("release")
            - amount("opex")
            - amount("reserve")
            - payment
            - amount("fees")
            - amount("capital")
            + draw
            + held * ((year == years) - (year == opening))
        )
        # The annual project ledger is gross of the deposit. The investor
        # already paid it and the up-front lender charges at signing.
        standby = (
            float(bid["loan"])
            * finance["standby_rate"]
            * max(0, opening + 1 - year)
            / opening
        )
        equal(
            amount("fees"),
            signing * (year == 1) + standby,
            (name, year, "lender charges"),
        )
        net += (deposit / opening if year <= opening else 0) + signing * (year == 1)
        equal(cash[year], net, (name, year, "shareholder cash"))
    equal(debt, 0, (name, "final debt"))
    equal(
        bid["total_equity_calls"],
        -sum(v for v in cash.values() if v < 0),
        (name, "equity"),
    )
    equal(
        sum(v / (1 + float(bid["irr"])) ** y for y, v in cash.items()), 0, (name, "IRR")
    )


def guideway(root, plan, bid, lines, receipt):
    """Match the priced lines to an independently totalled civil profile."""
    name = bid["network"]
    if name == "Baghdad":
        path = Path("cities/Baghdad/concession")
    elif name == "Mid-Euphrates":
        path = IRAQ / name
    else:
        path = (
            Path("cities/catalogue/west-asia/Iraq") / name / "engineering/metropolitan"
        )
    record = path / "study.json.gz"
    if record.as_posix() not in receipt:
        raise ValueError("Unbound guideway " + name)
    with gzip.open(root / record) as stream:
        study = json.load(stream)
    track = study["geography"]["cases"]["extended"]
    net = track["net"]
    if (
        plan["study_id"] != study["study_id"]
        or plan["candidate"] != net["candidate_id"]
        or study["name"] != name
        or set(net["lines"]) != {x["line"] for x in lines}
        or {x["group"] for x in lines} != {name}
    ):
        raise ValueError("Different service or geometry for " + name)
    equal(plan["services"], len(lines), name)
    equal(plan["stations"], len(net["stations"]), name)
    equal(plan["fleet"], int(bid["original_fleet"]), name)
    power = study["systems"]["power"]
    energy = power["solar_used_gwh"] + power["annual_grid_gwh"]
    equal(plan["electricity_gwh"], energy, (name, "load"))
    equal(
        plan["solar_fraction"],
        power["solar_used_gwh"] / energy,
        (name, "solar fraction"),
    )
    if (
        power["pantographs"]
        or power["continuous_contact_supply_m"]
        or power["measured_safety"]
        or power["train"]["battery_qualified"]
    ):
        raise ValueError("Wrong power concept or approval status")
    totals = defaultdict(float)
    for x in lines:
        k = x["line"]
        equal(x["calls"], len(net["lines"][k]["station_ids"]), (name, k, "calls"))
        if (
            name == "Baghdad"
            and x["passenger_pattern"] != net["lines"][k]["service_role"]
        ):
            raise ValueError(f"Wrong passenger pattern on {k}")
        operation = power["lines"][k]
        if (
            not operation["reduced_power_clear"]
            or operation["slower_margin_kwh"] < 0
            or operation["reduced_missed_bound_kwh"] > power["train"]["working_kwh"]
        ):
            raise ValueError(("Charge deficit", name, k))
        timetable = study["systems"]["service"]["rolling_stock_lines"][k]
        loop = net["lines"][k]["loop"]
        elapsed = (
            sum(timetable["speed_screen"]["leg_seconds"])
            + (int(x["calls"]) - (0 if loop else 2)) * operation["dwell_s"]
        )
        cycle = (
            elapsed
            if loop
            else 2 * (elapsed + study["systems"]["service"]["terminal_turnback_s"])
        )
        equal(x["cycle_minutes"], cycle / 60, (name, k, "scheduled interval"))
        equal(operation["circulation_s"], cycle, (name, k, "charge cycle"))
        position = 0
        for run in track["profile"][k]["runs"]:
            equal(run["start_m"], position, (name, k, "break"))
            length = run["end_m"] - position
            if length <= 0 or run["kind"] not in ("ground", "ramp", "elevated"):
                raise ValueError("Invalid guideway run")
            totals[run["kind"]] += length / 1000
            position = run["end_m"]
        equal(x["route_km"], position / 1000, (name, k, "length"))
    for key in ("ground", "elevated", "ramp"):
        equal(plan[key + "_km"], totals[key], (name, key))
    equal(plan["route_km"], sum(totals.values()), name)
    budget = study["costs"]
    level = "optimised"
    for scope, key in (
        ("installed", f"saving_{level}_usd_m"),
        ("whole_life", f"whole_life_{level}_saving_usd_m"),
    ):
        for layout in ("raised", "extended"):
            if set(budget[layout][scope]) != {level}:
                raise ValueError((name, layout, scope, "price basis"))
        delta = budget["raised"][scope][level] - budget["extended"][scope][level]
        equal(plan[key], delta, (name, scope, level))
    equal(
        plan["mixed_optimised_usd_m"],
        budget["extended"]["installed"][level],
        (name, "mixed"),
    )
    equal(
        plan["raised_optimised_usd_m"],
        budget["raised"]["installed"][level],
        (name, "raised"),
    )


def funding_checks(folder, policy, opening, mandate, finance):
    """Read the ordinary CSV files, without importing the finance calculator."""
    with (folder / "financing.csv").open(newline="") as f:
        proposals = indexed(csv.DictReader(f), "network", "case")
    schedules = defaultdict(dict)
    with (folder / "loan-cash.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            key = row["network"], row["case"]
            year = int(row["year"])
            if year in schedules[key]:
                raise ValueError(("Duplicate loan year", key, year))
            schedules[key][year] = row
    cases = set(proposals)
    if cases != set(schedules) or not cases:
        raise ValueError("Missing loan account")
    for name, amount in (("First", 200), ("Together", 200), ("Together", 500)):
        if (name, f"sponsor {amount} average ticket") not in cases:
            raise ValueError(("Missing entry proposal", name))
    required = set(range(policy["years"] + 1))
    for key, data in proposals.items():
        if set(schedules[key]) != required:
            raise ValueError(("Incomplete funding term", key))

        def value(k):
            return float(data[k])

        def check(k, x):
            equal(data[k], x, (*key, k))

        if data["eligibility_confirmed"] != "False" or data["commitment"] != "False":
            raise ValueError(("Unverified credit", key))
        build = int(data["years_to_open"])
        sale_days = opening["service"]["equivalent_days"] if data["capacity"] else 365
        check("uk", value("export") * policy["uk_share"])
        check("export", value("uk") + value("other_content"))
        check("eligible_loan", value("export") * policy["loan_share"])
        check("down_payment", value("iraqi_down") + value("equity_down"))
        check("export", value("eligible_loan") + value("down_payment"))
        check("bank", value("iraqi_down") + value("bank_local"))
        check("outside", value("bank_local") + value("equity_local"))
        check("equity_works", value("equity_local") + value("equity_down"))
        check("principal", value("eligible_loan") + value("bank"))
        check("installed", value("outside") + value("export"))
        check("installed", value("equity_works") + value("principal"))
        check("arrangement_fee", policy["fee"] * value("principal"))
        check("premium", finance["premium_share"] * value("eligible_loan"))
        check(
            "undrawn_fee",
            finance["standby_rate"]
            * (value("principal") - value("iraqi_down"))
            * (build + 1)
            / 2,
        )
        check(
            "fees", value("arrangement_fee") + value("premium") + value("undrawn_fee")
        )
        check("seed", sum(mandate["development"].values()))
        opening_balance = value("working") + value("debt_reserve")
        advance = value("iraqi_down")
        signing = value("arrangement_fee") + value("premium")
        balances = {"export": 0.0, "bank": advance}
        flows = [-value("seed") - value("equity_down") - signing]
        check("signing_equity", -flows[0])
        first = schedules[key][0]
        year_zero = dict(
            formation=value("seed"),
            capital=value("down_payment"),
            bank_draw=advance,
            bank_balance=advance,
            fee=signing,
            equity_cash=flows[0],
        )
        for field in first.keys() - {"network", "case", "cover", "year"}:
            equal(first[field], year_zero.get(field, 0), (*key, "signing", field))
        equal(schedules[key][0]["equity_cash"], flows[0], (*key, "formation"))
        fund = interest = 0
        coverage = []
        service = []
        for y in range(1, policy["years"] + 1):
            t = y - build
            row = schedules[key][y]

            def amount(field):
                return float(row[field])

            def reconcile(field, want):
                equal(row[field], want, (*key, y, field))

            pay = draw = 0
            for lender, field in (("bank", "bank"), ("export", "eligible_loan")):
                rate = value(lender + "_rate")
                years = int(data[lender + "_term"])
                principal = value(field)
                drawn = (
                    (principal - (advance if lender == "bank" else 0)) / build
                    if t <= 0
                    else 0
                )
                accrued = balances[lender] * rate
                part = 0
                if 0 < t <= years:
                    if lender == "export" and data["equal_principal"] == "True":
                        part = principal / years
                    else:
                        # Payment is obtained from the present value of $1 annuities.
                        part = (
                            principal
                            / sum((1 + rate) ** -k for k in range(1, years + 1))
                            - accrued
                        )
                if t <= 0:
                    interest += accrued
                pay += part + accrued
                draw += drawn
                balances[lender] += drawn - part
                if t == years:
                    equal(balances[lender], 0, (*key, y, "maturity"))
                    balances[lender] = 0.0
                for label, v in [
                    ("draw", drawn),
                    ("interest", accrued),
                    ("principal", part),
                    ("balance", balances[lender]),
                ]:
                    reconcile(lender + "_" + label, v)
            reconcile("debt_payment", pay)
            reconcile("formation", 0)
            reconcile(
                "capital",
                (value("installed") - value("down_payment")) / build if t <= 0 else 0,
            )
            reconcile(
                "fee",
                finance["standby_rate"]
                * (value("principal") - advance)
                * max(0, build + 1 - y)
                / build,
            )
            reconcile(
                "liquidity", opening_balance * ((y == build) - (y == policy["years"]))
            )
            ramp = (
                0 if t <= 0 else (policy["ramp"] + [1])[min(t - 1, len(policy["ramp"]))]
            )
            trips = value("paid") * sale_days * ramp / 1e6
            reconcile("paid_m", trips)
            reconcile(
                "fares",
                trips
                * value("ticket")
                * value("settled_fraction")
                * (1 + value("fare_index")) ** max(0, t - 1),
            )
            reconcile("receipts", amount("fares") + amount("other"))
            index = (1 + value("cost_index")) ** (t - 1) if t > 0 else 0
            reconcile("opex", value("opex") * index)
            reconcile("reserve", value("reserve") * index)
            fund += amount("reserve") - amount("event")
            if fund < -1e-6:
                raise ValueError(("Overdrawn replacement reserve", key, y))
            reconcile("release", fund if y == policy["years"] else 0)
            fund -= amount("release")
            reconcile("fund", fund)
            net = amount("receipts") - amount("opex") - amount("reserve")
            reconcile("available", net)
            if t > 0 and pay > 0:
                coverage.append(net / pay)
                service.append(pay)
                reconcile("cover", coverage[-1])
            equity = (
                net
                + draw
                + amount("release")
                - amount("capital")
                - amount("fee")
                - pay
                - amount("liquidity")
            )
            reconcile("equity_cash", equity)
            flows.append(equity)
        for balance in balances.values():
            equal(balance, 0, (*key, "final principal"))
        check("debt_reserve", max(service) * mandate["debt_reserve_months"] / 12)
        check("cover", min(coverage))
        check("construction_interest", interest)
        check("through_opening", -sum(flows[: build + 1]))
        check("later_calls", -sum(min(v, 0) for v in flows[build + 1 :]))
        check("total_equity", -sum(min(v, 0) for v in flows))

        def npv(rate):
            return sum(v / (1 + rate) ** i for i, v in enumerate(flows))

        check("npv", npv(policy["hurdle"]))
        if data["irr"]:
            equal(npv(value("irr")), 0, (*key, "equity IRR"))
    return len(proposals)


def _check_investment_case(folder, terms, tranches):
    """Keep the priced first order distinct from the optional extension."""
    plan = json.loads((folder / "plan.json").read_bytes())
    if (
        plan.get("investment_case") != "first"
        or plan.get("control") != "reference/plan.json"
        or plan.get("scenarios") != "finance-tests.csv"
        or set(terms) != {("first only",), ("two closes",)}
    ):
        raise ValueError("Wrong Baghdad investment case or account links")
    for key, case, count in (
        ("first", "first only", 1),
        ("with_extension", "two closes", 2),
    ):
        if key not in plan:
            raise ValueError("Missing Baghdad financing scope " + key)
        model = plan[key]
        summary = model["terms"]
        if (
            summary["case"] != case
            or summary["stages"] != count
            or summary["subscriptions"] != "pro_rata"
            or terms[case,]["subscriptions"] != "pro_rata"
            or len(model["facilities"]) != count
        ):
            raise ValueError("Wrong Baghdad financing scope " + key)
        for field in (
            "stages",
            "installed",
            "all_in",
            "equity",
            "daily",
            "coverage",
            "lead_irr",
        ):
            equal(terms[case,][field], summary[field], (case, field))
        for stage, facility in enumerate(model["facilities"], 1):
            cash = tranches[case, str(stage)]
            for field in ("order", "reserve_evaluation", "finance_evaluation"):
                if facility[field] != cash[field]:
                    raise ValueError(f"Mismatched Baghdad {case} stage {stage} {field}")
            for field in (
                "total",
                "equity",
                "first_year_cash",
                "fresh_at_close",
                "later_calls",
                "first_quarter_cash",
                "cash_at_close",
            ):
                equal(cash[field], facility[field], (case, stage, field))


def stage_checks(folder, policy, mandate):
    """Reconcile successive closes, loan balances and dated investor cash.

    Use the externally readable CSV columns. Do not call the cost generator.
    A transfer to a restricted account is still cash owned by this company.
    """

    def table(name, *keys):
        with (folder / (name + ".csv")).open() as file:
            return indexed(csv.DictReader(file), *keys)

    terms = table("tests", "case")
    quarters = table("quarterly", "case", "q")
    years = table("annual", "case", "year")
    tranches = table("facilities", "case", "stage")
    subscriptions = table("subscriptions", "case", "pricing", "investor")
    if (folder / "revisions.csv").is_file():
        _check_investment_case(folder, terms, tranches)
        revisions = table("revisions", "stage")
        if set(revisions) != {(stage,) for _, stage in tranches}:
            raise ValueError("Unmatched commercial orders")
        for (_, step), cash in tranches.items():
            row = revisions[(step,)]
            if (
                row["revision"] == row["parent"]
                or row["revision"] != cash["order"]
                or row["parent"] != cash["parent_assembly"]
                or row["evaluation"] != cash["reserve_evaluation"]
                or len(cash["finance_evaluation"]) != 64
            ):
                raise ValueError("Mismatched commercial funding revision")
    n = policy["years"] * 4
    if (
        len(quarters) != n * len(terms)
        or len(years) * 4 != len(quarters)
        or len(tranches) != sum(int(r["stages"]) for r in terms.values())
    ):
        raise ValueError("Missing stage records")

    for (case,), test in terms.items():
        capital = [tranches[case, str(j + 1)] for j in range(int(test["stages"]))]
        pooled = test["subscriptions"] == "pro_rata"
        if pooled != (folder / "revisions.csv").is_file() or any(
            f["subscriptions"] != test["subscriptions"] for f in capital
        ):
            raise ValueError((case, "wrong shareholder policy"))
        for f in capital:
            equal(
                f["buyer"], float(f["contract"]) * policy["loan_share"], (case, "buyer")
            )
            equal(
                f["uk"],
                float(f["contract"]) * policy["uk_share"],
                (case, "origin target"),
            )
            equal(
                f["deposit"],
                float(f["contract"]) - float(f["buyer"]),
                (case, "deposit"),
            )
            equal(
                f["total"],
                sum(float(f[k]) for k in ("buyer", "bank", "equity")),
                (case, "capital"),
            )
        ledger = []
        previous = {"cash": 0, "buyer_out": 0, "bank_out": 0}
        for j in range(1, n + 1):
            x = {
                k: float(v)
                for k, v in quarters[case, str(j)].items()
                if k != "case" and v
            }

            def check(key, result):
                equal(x[key], result, (case, j, key))

            def add(*keys):
                return sum(x[k] for k in keys)

            check("opening_cash", previous["cash"])
            for loan in ("buyer", "bank"):
                k = loan + "_out"
                check(k, previous[k] + x[loan + "_draw"] - x[loan + "_principal"])
            due = defaultdict(float)
            for f in capital:
                elapsed = j - int(f["opening"])
                if elapsed <= 0:
                    continue
                intervals = int(f["export_term"]) * 2
                if elapsed <= intervals * 2 and elapsed % 2 == 0:
                    principal = float(f["buyer"]) / intervals
                    due["buyer_principal"] += principal
                    due["buyer_interest"] += (
                        principal
                        * (intervals + 1 - elapsed // 2)
                        * policy["rates"][-1]
                        / 2
                    )
                periods = mandate["partner_years"] * 4
                if elapsed <= periods:
                    rate = float(f["bank_rate"]) / 4
                    annuity = rate * float(f["bank"]) / (1 - (1 + rate) ** -periods)
                    principal = annuity / (1 + rate) ** (periods + 1 - elapsed)
                    due["bank_principal"] += principal
                    due["bank_interest"] += annuity - principal
            for field in (
                "bank_interest",
                "bank_principal",
                "buyer_interest",
                "buyer_principal",
            ):
                check(field, due[field])
            if pooled:
                check(
                    "equity", add("start_investor", "second_investor", "operating_call")
                )
            else:
                check("anchor", add("start_investor", "second_investor"))
            check("equity", add("anchor", "partner", "operating_call"))
            check("works", add("deposit", "work_after_deposit", "overrun"))
            check(
                "service",
                add(
                    "buyer_principal",
                    "buyer_interest",
                    "bank_principal",
                    "bank_interest",
                ),
            )
            check("cfads", x["receipts"] - add("operating", "provision"))
            check("bridge_repaid", x["bridge_draw"])
            check(
                "uses",
                add(
                    "works",
                    "build_interest",
                    "bridge_interest",
                    "fees",
                    "premium",
                    "undrawn_fee",
                    "formation",
                    "working",
                    "deposit_reserve",
                ),
            )
            check("net", x["paid_out"] - x["equity"])
            check(
                "cash",
                add(
                    "opening_cash",
                    "equity",
                    "buyer_draw",
                    "bank_draw",
                    "receipts",
                    "working",
                    "deposit_reserve",
                )
                - add("uses", "operating", "renewal_bill", "service", "paid_out"),
            )
            check("cash", add("end_cash", "liquidity", "renewal_balance", "available"))
            if (
                min(
                    x[k]
                    for k in (
                        "buyer_out",
                        "bank_out",
                        "end_cash",
                        "liquidity",
                        "renewal_balance",
                        "available",
                    )
                )
                < -1e-6
            ):
                raise ValueError((case, j, "negative balance"))
            ledger.append(x)
            previous = x
            if j % 4 == 0:
                for key, v in years[case, str(j // 4)].items():
                    if key in ("case", "year"):
                        continue
                    part = ledger[-4:]
                    if key == "cover":
                        service = sum(r["service"] for r in part)
                        if service < 1e-7 and not v:
                            continue
                        actual = sum(r["cfads"] for r in part) / service
                    elif key == "peak_before_reimbursement":
                        actual = max(r["before_reimbursement"] for r in part)
                    elif key == "opening_cash":
                        actual = part[0][key]
                    elif key in (
                        "buyer_out",
                        "bank_out",
                        "cash",
                        "end_cash",
                        "liquidity",
                        "available",
                        "renewal_balance",
                    ):
                        actual = part[-1][key]
                    else:
                        actual = sum(r[key] for r in part)
                    equal(v, actual, (case, j, "annual", key))
        for key in ("buyer_out", "bank_out", "cash"):
            equal(previous[key], 0, (case, "expiry", key))
        equal(test["all_in"], sum(x["uses"] for x in ledger), (case, "uses"))
        if pooled:
            # Rebuild cash calls from actual quarterly invoices and loan draws.
            # The sponsor subscribes before each construction year, not per invoice.
            def need(rows):
                return sum(v["uses"] - v["buyer_draw"] - v["bank_draw"] for v in rows)

            for i, row in enumerate(ledger):
                amount = need(ledger[i : i + 4]) if i % 4 == 0 else 0
                equal(
                    row["anchor"] + row["partner"] + row["retained_for_build"],
                    amount,
                    (case, i + 1, "cash call"),
                )
            months = mandate["debt_reserve_months"]
            if months <= 0 or months % 3:
                raise ValueError("Check quarterly reserve requirement")
            if len(capital) == 1:
                due = max(
                    sum(x["service"] for x in ledger[i : i + months // 3])
                    for i in range(n)
                )
                equal(
                    capital[0]["debt_reserve"],
                    due,
                    (case, "actual consecutive debt payments"),
                )
            f = capital[0]
            equal(f["first_quarter_cash"], need(ledger[:1]), (case, "first quarter"))
            equal(f["first_year_cash"], need(ledger[:4]), (case, "first year"))
            equal(
                test["equity"],
                sum(r["equity"] for r in ledger),
                (case, "paid-in capital"),
            )
            equal(
                test["equity"],
                float(test["all_in"])
                - float(test["buyer"])
                - float(test["bank"])
                - float(test["retained"])
                + float(test["rescue"]),
                (case, "funding gap"),
            )
        for f in capital:
            k = "start_investor" if f["stage"] == "1" else "second_investor"
            equal(ledger[int(f["start"])][k], float(f["anchor"]), (case, k))
            if pooled:
                equal(f["first_year_cash"], float(f["anchor"]), (case, k, "first call"))
                equal(
                    f["fresh_at_close"],
                    float(f["first_year_cash"]) - float(f["seed"]),
                    (case, k, "development credit"),
                )
                equal(
                    f["cash_at_close"],
                    sum(
                        float(f[part]) for part in ("deposit", "fee", "premium", "seed")
                    ),
                    (case, k, "signing"),
                )
                equal(
                    f["later_calls"],
                    float(f["equity"]) - float(f["first_year_cash"]),
                    (case, k, "later calls"),
                )
                equal(
                    f["equity"],
                    sum(r[k] for r in ledger) + float(f["retained"]),
                    (case, k, "subscribed"),
                )
        for who, col in (
            ("all", "equity"),
            ("start_investor", "start_investor"),
            ("second_investor", "second_investor"),
            ("partner", "partner"),
        ):
            if pooled and who == "partner":
                # In this ledger "partner" records later calls to the same people.
                if (case, "investors", who) in subscriptions:
                    raise ValueError((case, "duplicate investor"))
                continue
            paid = sum(r[col] for r in ledger)
            if paid < 1e-7:
                continue
            rec = subscriptions[case, "investors", who]
            equal(rec["paid"], paid, (case, who, "paid"))
            net = [0.0] * (n + 1)
            owned = issued = 0.0
            for i, row in enumerate(ledger):
                issued += row["equity"]
                owned += row[col]
                net[i] -= row[col]
                net[i + 1] += row["paid_out"] * owned / issued
            equal(rec["fraction"], owned / issued, (case, who, "ownership"))

            def npv(rate):
                return math.fsum(v / (1 + rate) ** (t / 4) for t, v in enumerate(net))

            equal(rec["npv"], npv(policy["hurdle"]), (case, who, "present value"))
            if rec["irr"]:
                equal(npv(float(rec["irr"])), 0, (case, who, "return"))
            if who == "all":
                equal(test["npv"], npv(policy["hurdle"]), (case, "summary NPV"))
            if who == "start_investor" and rec["irr"]:
                equal(test["lead_irr"], float(rec["irr"]), (case, "founder"))
    return len(quarters)


def _check_outputs(root, outputs):
    """Check the published layout independently of the hashes in the receipt."""
    books = ("Investment-plan.pdf", "Investor-brief.pdf", "README.md")
    accounts = (
        "quarterly.csv",
        "annual.csv",
        "subscriptions.csv",
        "facilities.csv",
        "tests.csv",
        "issues.csv",
        "lenders.csv",
        "tranches.csv",
        "plan.json",
        "routes.csv",
        "construction.csv",
        "bills.csv",
        "renewals.csv",
        "README.md",
    )
    required = {
        IRAQ: ("README.md", "FUNDING.md", "COSTS.md"),
        COMPANY: books,
        DATA: (
            "README.md",
            "accounts.json",
            "commercial-sites.csv",
            "scenarios.csv",
            "pilot-financing.json",
            "independent.csv",
            "staffing.csv",
            "service.csv",
            "demand.csv",
            "annual.csv",
            "investor-cash.csv",
            "investor-capital.csv",
            "financing.csv",
            "loan-cash.csv",
            "funding-thresholds.csv",
            "cost-basis.json",
            "speed-tests.csv",
            "deck-orders.csv",
            "turn-limits.csv",
            "Speed-and-cost.html",
            "speed.html",
            "equipment.csv",
            "FEEDERS.md",
            "basis.json",
            "Iraq_Feeder_Planner.html",
            "baghdad-runs.csv",
            "baghdad-loads.csv",
            "stations.csv",
            "stages.csv",
            "networks.csv",
            "supply.csv",
            "duties.csv",
        ),
        FIRST_LINES: (
            "README.md",
            "shortlist.csv",
            "windows.csv",
            "site-checks.csv",
            "scenarios.csv",
            "charging.csv",
            "buy-list.csv",
            "export-scope.csv",
            "hourly-power.csv",
            "stations.csv",
            "network.svg",
            "network.geojson",
            "summary.json",
        ),
        STAGES / "reference": accounts,
        STAGES: (
            *accounts,
            "network.geojson",
            "network.svg",
            "delivery.json",
            "package-costs.csv",
            "labour.csv",
            "milestones.csv",
            "labour-order.csv",
            "revisions.csv",
            "DELIVERY.md",
            "Quote-check.html",
            "PRODUCTION.md",
            "basis.json",
            "concurrent.csv",
            "installation.csv",
            "daily-pay.csv",
            "production.csv",
            "finance-tests.csv",
            "opening-fares.csv",
            "hourly.csv",
            "configurations.csv",
            "rotation.csv",
            "plant-order.csv",
            "reserve-quarterly.csv",
            "reserve-renewals.csv",
        ),
    }
    for folder, names in required.items():
        for name in names:
            path = (folder / name).relative_to(IRAQ).as_posix()
            if path not in outputs:
                raise ValueError("Missing concession evidence " + path)

    # The workbook is published separately and bound by publication.sources.
    _ordinary_file(root, COMPANY / "Baghdad-capital.xlsx")
    # The generator compares files it produces. Also catch superseded files
    # left in the checkout even if a new manifest no longer lists them.
    allowed = {root / COMPANY / name for name in (*books, "Baghdad-capital.xlsx")}
    for folder in (COMPANY, IRAQ / "Feeders", IRAQ / "Reserves"):
        for path in (root / folder).rglob("*"):
            if path not in allowed and (path.is_file() or path.is_symlink()):
                raise ValueError(f"Retired Iraq publication {path.relative_to(root)}")
    for path in (
        "First-lines/Field-book.pdf",
        "First-lines/Procurement-and-finance.pdf",
        "Baghdad-stages/Reference.md",
        "Baghdad-stages/Delivery-and-costs.pdf",
    ):
        if (root / IRAQ / path).exists() or (root / IRAQ / path).is_symlink():
            raise ValueError("Retired Iraq publication " + path)


def verify(root=ROOT):
    root = Path(root)
    folder = root / DATA
    manifest = json.loads(_ordinary_file(root, DATA / "manifest.json").read_bytes())
    for section, base in (("inputs", root), ("outputs", root / IRAQ)):
        if not manifest[section]:
            raise ValueError("Empty concession receipt")
        for path, expected in manifest[section].items():
            if digest(_ordinary_file(base, path)) != expected:
                raise ValueError(f"Stale Iraq concession {path}")

    _check_outputs(root, manifest["outputs"])

    def rows(file):
        with (folder / file).open(newline="") as stream:
            return list(csv.DictReader(stream))

    policy = tomllib.loads((root / IRAQ / "plan.toml").read_text())
    finance = tomllib.loads((root / IRAQ / "raises.toml").read_text())["mandate"]
    profile = json.loads(
        (root / "engineering/city_reports/planning-policy.json").read_bytes()
    )["finance"]
    cases = indexed(rows("demand.csv"), "network", "scenario")
    bids = indexed(rows("independent.csv"), "network")
    if any(r["cost_basis"] != "optimised" for r in bids.values()):
        raise ValueError("Unexpected concession price basis")
    plans = indexed(rows("guideway.csv"), "network")
    if (
        plans.keys() != bids.keys()
        or (DATA / "guideway.csv").as_posix() not in manifest["inputs"]
    ):
        raise ValueError("Guideway register differs")
    expected = {
        (n, k)
        for n, in bids
        for k in ("independent", "matched strong", "matched concentrated")
    }
    expected.update(
        (n, "matched range " + k)
        for n in policy["mobility"]["targets"]
        for k in ("low", "high")
    )
    if set(cases) != expected:
        raise ValueError("Concession scenario inventory differs")
    for name in (
        "publish.py",
        "report.py",
        "fronts.py",
        "reserve_publication.py",
        "stage_publication.py",
        "plan.toml",
        "mandate.toml",
        "cost-basis.toml",
        "energy.toml",
        "local-production.toml",
        "funding.toml",
        "opening.toml",
        "raises.toml",
        "delivery.toml",
        "commercial-delivery.toml",
        "industrial.toml",
        "installation.toml",
        "feeders.toml",
        "data/catchments.json.gz",
        "First-lines/survey.json.gz",
        "feeder-planner.js",
        "quote-check.html",
        "Baghdad-stages/walks.json",
        "sun-hours.json.gz",
    ):
        if (IRAQ / name).as_posix() not in manifest["inputs"]:
            raise ValueError("Unbound concession input " + name)
    for filename in (
        "engineering/city_reports/planning-policy.json",
        "engineering/operating-reserves.toml",
        "engineering/operating_reserves.py",
        "engineering/feeder_service.py",
        "cities/Baghdad/engineering/mechanical/civil/rail_fed_assumptions.toml",
        "cities/Baghdad/engineering/prototype/rapid-production/compare.py",
    ):
        if filename not in manifest["inputs"]:
            raise ValueError("Unbound engineering input " + filename)
    mandate = tomllib.loads((root / IRAQ / "mandate.toml").read_text())
    stage_checks(root / STAGES / "reference", policy, mandate)
    stage_checks(root / STAGES, policy, mandate)
    lines = defaultdict(list)
    for (n, k, _, _), row in indexed(
        rows("service.csv"), "network", "scenario", "group", "line"
    ).items():
        lines[n, k].append(row)
    if set(lines) != expected:
        raise ValueError("Service scenario inventory differs")
    schedules = defaultdict(dict)
    for (n, k, y), row in indexed(
        rows("annual.csv"), "name", "scenario", "year"
    ).items():
        schedules[n, k][int(y)] = row
    investors = defaultdict(dict)
    for (n, _, y), row in indexed(
        [x for x in rows("investor-cash.csv") if x["case"] == "independent"],
        "network",
        "case",
        "year",
    ).items():
        investors[n][int(y)] = float(row["net_equity_usd_m"])
    years = policy["years"]
    for key, case in cases.items():
        fares = service(case, lines[key], policy, profile["collection_fraction"])
        schedule = schedules[key]
        if set(schedule) != set(range(1, years + 1)):
            raise ValueError(f"Incomplete concession term for {key}")
        start = min(y for y, row in schedule.items() if float(row["paid_m"]))
        for y, row in schedule.items():
            age = y - start
            ramp = (
                0 if age < 0 else (policy["ramp"] + [1])[min(age, len(policy["ramp"]))]
            )
            equal(
                row["fares"],
                fares * ramp * (1 + policy["inflation"]) ** age,
                (key, y, "fares"),
            )
        if key[1] == "independent":
            bid = bids[key[0],]
            for field in ("paid_daily", "max_tph", "fleet", "irr"):
                equal(bid[field], float(case[field]), (key, field))
            guideway(root, plans[key[0],], bid, lines[key], manifest["inputs"])
            shareholder(bid, schedule, investors[key[0]], years, policy, finance)
    totals = funding_checks(
        folder,
        policy,
        tomllib.loads((root / IRAQ / "opening.toml").read_text()),
        mandate,
        finance,
    )
    return dict(
        bids=len(bids),
        cases=len(cases),
        lines=sum(map(len, lines.values())),
        financing=totals,
    )


if __name__ == "__main__":
    print(verify())
