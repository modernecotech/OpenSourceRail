"""Buyer-credit request and commercial alternatives, one project per account.

All values in nominal USD millions unless otherwise stated. Only the operating
case, renewals, supplier scope and installation come from the source account.
Rebuild both loans and every investor cash flow from zero.
"""

from itertools import accumulate
import tomllib
from math import ceil, isclose
from .capital import SEED, REQUEST, irr, present, write_csv
from .finance import HERE, P, YEARS
from .first_routes import OPEN

SPEC = HERE / "funding.toml"
ASSUMPTIONS = tomllib.loads(SPEC.read_text())
T = ASSUMPTIONS["terms"]
LIMITS = T["sponsor_limits"]
O = OPEN["service"]
F = OPEN["finance"]
BANK = REQUEST["partner_rate"]
TERM = REQUEST["partner_years"]
CPI = P["inflation"]
FULL = "five per cent"
DIRECT = "down payment only"
HALF = "fifteen per cent"
BUYER = "buyer only"
CEILING = "all eligible ceiling"


def instalment(rate, years):
    if not 0 < rate < 1 or type(years) != int or years <= 0:
        raise ValueError("Loan inputs")
    return rate / (1 - (1 + rate) ** -years)


def account(
    terms,
    cash,
    name,
    *,
    label,
    days,
    cap=None,
    structure=FULL,
    ticket=None,
    volume=1.0,
    settlement=1.0,
    costs=CPI,
    fares=CPI,
    export_years=P["term"],
    export_rate=P["rates"][-1],
    bank_rate=BANK,
    bank_years=TERM,
    accept=1.0,
    overrun=0.0,
    equal_principal=True,
    sponsor_limit=None,
):
    """Fund the direct payment and the part outside the export package once.

    Equal end-of-year draws. The project pays construction interest in cash,
    pays bank fees on signing in year one and sets aside liquidity at opening.
    All debt amortises from the first operating year. No recycling of interest.
    """
    a = terms
    built = a["build"]
    life = YEARS - built
    share = P["loan_share"]
    bank_part = T["bank_downpayment_share"]
    equity_floor = T["minimum_works_equity"]
    if (
        len(cash) != YEARS
        or a["availability"]
        or not 0 <= accept <= 1
        or not 0 < share <= 0.85
        or not 0 <= bank_part <= 1 - share
        or not 0 < equity_floor <= 1
        or max(export_years, bank_years) > life
        or not 0 < volume <= 1
        or not 0 < settlement <= 1
        or ticket is not None
        and ticket <= 0
        or overrun < 0
    ):
        raise ValueError("Funding scope")
    capital = a["installed"]
    works = capital * (1 + overrun)
    enquiry = a["contract"]
    export = (capital if structure == CEILING else enquiry) * accept
    if not 0 <= export <= capital or not 0 < enquiry < capital:
        raise ValueError("Export boundary")
    guaranteed = share * export
    drawdown = bank_part * export if structure != BUYER else 0
    balance = capital - export
    annual_export = guaranteed * (
        1 / export_years + export_rate
        if equal_principal
        else instalment(export_rate, export_years)
    )
    k = instalment(bank_rate, bank_years)
    working = REQUEST["working_months"] / 12 * a["opex"] + a["shop_stock"]
    dsra = REQUEST["debt_reserve_months"] / 12
    interest_factor = (built - 1) / 2

    def sponsor(bank):
        return (
            works
            - guaranteed
            - bank
            + SEED
            + working
            + (guaranteed + bank) * P["fee"]
            + (guaranteed * export_rate + bank * bank_rate) * interest_factor
            + (annual_export + bank * k) * dsra
        )

    maximum = (1 - equity_floor) * capital - guaranteed
    if sponsor_limit is not None:
        if sponsor_limit <= 0 or structure != FULL or overrun:
            raise ValueError("Invalid sponsor limit")
        saving = sponsor(0) - sponsor(1)
        if saving <= 0:
            raise ValueError("Borrowing cannot reduce the cash requirement")
        # A lender may prefer a cash down payment if the company has funds.
        # Draw the bank increment on local works first. The direct contribution
        # still comes from the buyer, pending written approval of any debt.
        bank = min(maximum, max(0, (sponsor(0) - sponsor_limit) / saving))
        drawdown = max(0, bank - balance)
    elif structure in (DIRECT, BUYER, CEILING):
        bank = drawdown
    elif structure in (HALF, FULL):
        bank = (share if structure == HALF else 1 - equity_floor) * capital - guaranteed
        drawdown = min(bank, drawdown)
    else:
        raise ValueError("Unknown source")
    local = bank - drawdown
    if (
        min(
            bank,
            drawdown,
            local,
            bank_part * export - drawdown,
            balance - local,
            maximum - bank,
            export - guaranteed - drawdown,
        )
        < -1e-7
    ):
        raise ValueError("Funding overlap")
    rate = ticket if ticket is not None else a["ticket"]
    fee = (guaranteed + bank) * P["fee"]
    service = annual_export + bank * k
    liquidity = service * dsra + working
    annual = a["annual_paid_m"]
    paid = annual * 1e6 / days
    # Rebuild the sinking fund even when the inflation path changes. Deposits
    # track costs. Individual replacements cannot deplete the account below zero.
    reserve = spent = weight = 0
    for y, x in enumerate(cash, 1):
        if x["year"] != y or x["name"] != a["name"] or x["scenario"] != a["scenario"]:
            raise ValueError("Unmatched operating cash")
        if y <= built:
            continue
        j = (1 + costs) ** (y - built - 1)
        weight += j
        spent += x["renewal_or_exit"] / x["cost_index"] * j
        reserve = max(reserve, spent / weight)
    ledgers = []
    flows = [-SEED]
    urs = iraq = fund = 0.0
    cov = float("inf")
    necessary = 0.0
    pv_trips = []
    for y, x in enumerate(cash, 1):
        t = y - built
        draw_e = guaranteed / built if t <= 0 else 0
        draw_i = bank / built if t <= 0 else 0
        support = urs * export_rate
        commercial = iraq * bank_rate
        p1 = p2 = 0.0
        if 0 < t <= export_years:
            p1 = (
                urs
                if t == export_years
                else (
                    guaranteed / export_years
                    if equal_principal
                    else annual_export - support
                )
            )
        if 0 < t <= bank_years:
            p2 = iraq if t == bank_years else bank * k - commercial
        urs += draw_e - p1
        iraq += draw_i - p2
        debt = p1 + p2 + support + commercial
        if (
            min(urs, iraq, p1, p2) < -1e-6
            or y == YEARS
            and (abs(urs) + abs(iraq) > 1e-6)
        ):
            raise ValueError("Principal and interest")
        ramp = x["paid_m"] / annual
        index = (1 + costs) ** max(t - 1, 0)
        receipts = (
            x["paid_m"] * rate * (1 + fares) ** max(t - 1, 0) * settlement * volume
        )
        # Reduce only passenger-linked sales with the traffic shock.
        margin = (a["station_sales"] - a["station_variable"]) * ramp * index
        independent = x["commercial"] / x["cost_index"] * index - margin
        revenue = receipts + independent + margin * volume
        operating = a["opex"] * index if t > 0 else 0.0
        contribution = reserve * index if t > 0 else 0.0
        event = x["renewal_or_exit"] / x["cost_index"] * index
        fund += contribution - event
        release = fund if y == YEARS else 0.0
        fund -= release
        if fund < -1e-6:
            raise ValueError("Renewal not covered")
        available = revenue - operating - contribution
        if t > 0 and debt > 0:
            cov = min(cov, available / debt)
            necessary = max(
                necessary,
                volume
                * (P["coverage"] * debt + operating + contribution - independent)
                / (receipts + margin * volume),
            )
        capital_call = works / built if t <= 0 else 0.0
        fees = fee if y == 1 else 0.0
        escrow = liquidity * ((y == built) - (y == YEARS))
        net = (
            draw_e + draw_i - capital_call - fees - debt + available + release - escrow
        )
        flows.append(net)
        pv_trips.append(receipts / volume + margin)
        ledgers.append(
            dict(
                network=name,
                case=label,
                year=y,
                capital=capital_call,
                export_draw=draw_e,
                bank_draw=draw_i,
                export_interest=support,
                bank_interest=commercial,
                export_principal=p1,
                bank_principal=p2,
                export_balance=urs,
                bank_balance=iraq,
                debt_payment=debt,
                fee=fees,
                liquidity=escrow,
                paid_m=x["paid_m"] * volume,
                fares=receipts,
                other=independent + margin * volume,
                receipts=revenue,
                opex=operating,
                reserve=contribution,
                event=event,
                fund=fund,
                release=release,
                available=available,
                cover=available / debt if t > 0 and debt else None,
                equity_cash=net,
            )
        )
    before = -sum(flows[: built + 1])
    calls = -sum(min(v, 0) for v in flows)
    surplus = sum(max(v, 0) for v in flows)
    npv = present(flows, P["hurdle"])
    necessary = max(0, necessary, volume - npv / present([0] + pv_trips, P["hurdle"]))
    minimum = ceil(necessary * paid - 1e-8)
    minimum_budget = max(
        0, before - (sponsor_limit if sponsor_limit is not None else before)
    )
    within = cap is None or paid * volume <= cap + 1e-6
    passed = (
        cov >= P["coverage"] - 1e-8
        and npv >= -1e-6
        and calls - before < 1e-6
        and within
        and minimum_budget < 1e-6
        and not a.get("frequency_hold")
    )
    if not isclose(before, sponsor(bank), abs_tol=1e-6) or not isclose(
        ledgers[built]["debt_payment"], service
    ):
        raise ValueError("Opening reconciliation")

    def burden(i):
        row = ledgers[built + i - 1]
        return row["debt_payment"] / row["receipts"]

    result = dict(
        network=name,
        case=label,
        source=a["scenario"],
        structure="local works first" if sponsor_limit is not None else structure,
        years_to_open=built,
        installed=works,
        proposed_package=enquiry,
        export=export,
        uk=P["uk_share"] * export,
        other_content=(1 - P["uk_share"]) * export,
        eligible_loan=guaranteed,
        down_payment=export - guaranteed,
        iraqi_down=drawdown,
        equity_down=export - guaranteed - drawdown,
        outside=balance + works - capital,
        bank_local=local,
        equity_local=balance + works - capital - local,
        bank=bank,
        principal=guaranteed + bank,
        equity_works=works - guaranteed - bank,
        export_term=export_years,
        export_rate=export_rate,
        equal_principal=equal_principal,
        bank_term=bank_years,
        bank_rate=bank_rate,
        fees=fee,
        construction_interest=interest_factor
        * (guaranteed * export_rate + bank * bank_rate),
        seed=SEED,
        working=working,
        debt_reserve=liquidity - working,
        first_year=-(flows[0] + flows[1]),
        through_opening=before,
        later_calls=calls - before,
        total_equity=calls,
        sponsor_limit=sponsor_limit,
        shortfall=minimum_budget if minimum_budget > 1e-7 else 0,
        moic=surplus / calls,
        irr=irr(flows),
        npv=npv,
        payback=next((i for i, x in enumerate(accumulate(flows)) if x >= 0), None),
        ticket=rate,
        paid=paid * volume,
        minimum=minimum,
        capacity=cap,
        within_capacity=within,
        fare_index=fares,
        cost_index=costs,
        settled_fraction=settlement,
        reserve=reserve,
        opex=a["opex"],
        first_available=ledgers[built]["available"],
        first_service=service,
        cover=cov,
        burden_1=burden(1),
        burden_3=burden(3),
        burden_10=burden(10),
        screen=passed,
        eligibility_confirmed=False,
        commitment=False,
    )
    seed = dict.fromkeys(ledgers[0], 0)
    seed.update(network=name, case=label, year=0, equity_cash=-SEED, cover=None)
    return result, [seed, *ledgers]


def headroom(name, a, cash, days, label, volume, cap=None):
    """Offer only as much private debt as the weakest year can service.

    The buyer pays the entire 15% directly. No construction interest is
    capitalised. Compare at most 95% works debt for the smaller openings
    and 85% for a full concession. Retain a failed test if no solution.
    """
    args = dict(
        label=label,
        volume=volume,
        cap=cap,
        days=days,
        ticket=T["test_ticket"] if cap else None,
    )
    buyer, entries = account(a, cash, name, structure=BUYER, **args)
    k = instalment(BANK, TERM)
    available = min(
        (x["available"] / P["coverage"] - x["debt_payment"]) / k
        for x in entries
        if a["build"] < x["year"] <= a["build"] + TERM
    )
    maximum = 1 - T["minimum_works_equity"] if cap else P["loan_share"]
    loan = max(
        0,
        min(available, maximum * a["installed"] - buyer["principal"], buyer["outside"]),
    )
    saving = (
        1
        - P["fee"]
        - BANK * (a["build"] - 1) / 2
        - k * REQUEST["debt_reserve_months"] / 12
    )
    needs = buyer["through_opening"] - loan * saving
    # Round the extra lender request down to a $1,000 increment.
    return account(a, cash, name, sponsor_limit=ceil(needs * 1000) / 1000, **args)


def scenarios(name, a, cash, days, cap=None, *, opening=False):
    def trial(label, **params):
        return account(a, cash, name, label=label, days=days, cap=cap, **params)

    for key in (BUYER, DIRECT, HALF, FULL, CEILING):
        yield trial(key, structure=key)
    for limit in LIMITS:
        yield trial("sponsor " + str(limit), sponsor_limit=limit)
    if not opening:
        yield headroom(
            name, a, cash, days, "prompt repayment", OPEN["trials"]["demand_down"]
        )
        return
    for scale in (1.0, OPEN["trials"]["demand_down"], T["volume_stress"]):
        yield headroom(name, a, cash, days, f"minimum cash {scale:.0%}", scale, cap)
    for limit in LIMITS:
        for suffix, kwargs in (
            ("average ticket", {}),
            ("quieter", {"volume": OPEN["trials"]["demand_down"]}),
            ("three quarters", {"volume": T["volume_stress"]}),
            ("tight budget", {"ticket": OPEN["trials"]["public_ticket"]}),
            ("flat prices", {"costs": 0, "fares": 0}),
            ("fare freeze", {"fares": 0}),
            ("conversion", {"settlement": F["conversion_stress"]}),
            (
                "short bank",
                {
                    "bank_rate": T["commercial_stress_rate"],
                    "bank_years": T["commercial_stress_years"],
                },
            ),
        ):
            yield trial(
                f"sponsor {limit} {suffix}",
                sponsor_limit=limit,
                **{"ticket": T["test_ticket"], **kwargs},
            )
    for label, change in (
        ("ninety per cent", dict(volume=OPEN["trials"]["demand_down"])),
        ("seventy five per cent", dict(volume=T["volume_stress"])),
        ("conversion", dict(settlement=F["conversion_stress"])),
        (
            "short bank term",
            dict(
                bank_rate=T["commercial_stress_rate"],
                bank_years=T["commercial_stress_years"],
            ),
        ),
        ("smaller contract", dict(accept=T["accepted_fraction"])),
        ("no export loan", dict(accept=0.0)),
        ("flat prices", dict(fares=0, costs=0)),
        ("fare freeze", dict(fares=0)),
        ("lower rate", dict(export_rate=P["rates"][0])),
        ("extended", dict(export_years=T["extended_term"])),
        ("level payment", dict(equal_principal=False)),
        ("overrun", dict(overrun=OPEN["trials"]["cost_overrun"])),
        (
            "combined",
            dict(
                overrun=OPEN["trials"]["cost_overrun"],
                volume=T["volume_stress"],
                settlement=F["conversion_stress"],
                fares=0,
                bank_rate=T["commercial_stress_rate"],
                bank_years=T["commercial_stress_years"],
            ),
        ),
    ):
        yield trial(label, **change)
    for ticket in O["flat_prices"]:
        for s in (HALF, FULL):
            yield trial(f"{s} at {ticket:.2f}", ticket=ticket, structure=s)
        if ticket == T["test_ticket"]:
            yield trial(
                "lower fare and traffic",
                ticket=ticket,
                volume=OPEN["trials"]["demand_down"],
            )
    yield trial(
        "lower fare, less debt",
        ticket=OPEN["trials"]["public_ticket"],
        structure=HALF,
        volume=OPEN["trials"]["demand_down"],
    )


def publish(out, first, results, annual):
    # Use cash before any public service payments. Do not pool projects.
    rows = []
    years = []
    first["flows"] = {}
    findings = {}
    ceilings = []

    def store(key, pair):
        row, flow = pair
        if row["case"] in findings.setdefault(key, {}):
            raise ValueError("Duplicate structure")
        findings[key][row["case"]] = row
        rows.append(row)
        years.extend(flow)
        if key in ("First", "Together", "Crossing"):
            first["flows"][key, row["case"]] = flow

    for key in ("First", "Crossing", "Together"):
        c = first["candidate"][key]
        peak = c["field"]["peak_limit"]
        days = O["equivalent_days"]
        for pair in scenarios(key, c["terms"], c["annual"], days, peak, opening=True):
            store(key, pair)
        for name, case in c["alternative_accounts"].items():
            for s in (HALF, FULL):
                store(
                    key,
                    account(
                        case["terms"],
                        case["annual"],
                        key,
                        label=name + " / " + s,
                        days=days,
                        cap=peak,
                        structure=s,
                    ),
                )
        ceilings.extend(opening_cases(key, c, store))
    write_csv(out / "bid-limits.csv", ceilings)
    for (network, scenario), a in results.items():
        if scenario != "matched private":
            continue
        service = [
            r for r in annual if r["name"] == network and r["scenario"] == scenario
        ]
        for pair in scenarios(network, a, service, 365):
            store(network, pair)
    if len(findings) != 22:
        raise ValueError("Funding population")
    write_csv(out / "financing.csv", rows)
    write_csv(out / "loan-cash.csv", years)
    first["funding"] = findings
    first["ceilings"] = ceilings
    return findings


def quote_limit(name, case, limit, volume, ticket):
    """Maximum price between the two evaluated rate sets. No service reduction.

    Rebuild the reserve and the two loans on each step. The two endpoints
    have the same installation, demand, wear years and cash flow calendar.
    """
    low = case["alternative_accounts"]["low cost"]

    def blend(a, b, x):
        return a + (b - a) * x

    def attempt(x):
        a = case["terms"]
        l = low["terms"]
        for k in ("build", "km", "fleet", "annual_paid_m", "ticket", "shop_stock"):
            if a[k] != l[k]:
                raise ValueError("Mixed quote scope")
        terms = dict(
            a, **{k: blend(l[k], a[k], x) for k in ("installed", "contract", "opex")}
        )
        cash = [
            dict(
                y, renewal_or_exit=blend(z["renewal_or_exit"], y["renewal_or_exit"], x)
            )
            for y, z in zip(case["annual"], low["annual"], strict=True)
        ]
        return account(
            terms,
            cash,
            name,
            days=O["equivalent_days"],
            cap=case["field"]["peak_limit"],
            label=f"ceiling {limit} at {volume:.0%} and {ticket:.2f}",
            volume=volume,
            ticket=ticket,
            sponsor_limit=limit,
        )

    lo, hi = 0.0, 1.0
    lower = attempt(0)
    upper = attempt(1)
    if not lower[0]["screen"]:
        return 0.0, lower
    if upper[0]["screen"]:
        return 1.0, upper
    for _ in range(36):
        mid = (lo + hi) / 2
        if attempt(mid)[0]["screen"]:
            lo = mid
        else:
            hi = mid
    return lo, attempt(lo)


def opening_cases(key, c, store):
    days = O["equivalent_days"]
    peak = c["field"]["peak_limit"]
    rows = []
    # Isolate the effect of the proposed blend at the same service, fare and
    # passenger count. The earlier alternatives use the distance tariff.
    local = c["alternative_accounts"]["low cost"]
    for structure in (DIRECT, HALF, FULL):
        for volume in ((1.0,) if structure == DIRECT else (1.0, T["volume_stress"])):
            store(
                key,
                account(
                    local["terms"],
                    local["annual"],
                    key,
                    label=f"low cost {structure} at {T['test_ticket']:.2f} {volume:.0%}",
                    days=days,
                    cap=peak,
                    structure=structure,
                    ticket=T["test_ticket"],
                    volume=volume,
                ),
            )
    for limit in LIMITS:
        for level in ("low cost", "high cost", "shops"):
            scope = c["alternative_accounts"][level]
            for label, volume in (
                ("test", 1.0),
                ("quieter", OPEN["trials"]["demand_down"]),
                ("three quarters", T["volume_stress"]),
            ):
                store(
                    key,
                    account(
                        scope["terms"],
                        scope["annual"],
                        key,
                        label=f"{level} {limit} {label}",
                        days=days,
                        cap=peak,
                        ticket=T["test_ticket"],
                        volume=volume,
                        sponsor_limit=limit,
                    ),
                )
        for price in (OPEN["trials"]["public_ticket"], T["test_ticket"]):
            for volume in (OPEN["trials"]["demand_down"], T["volume_stress"]):
                weight, pair = quote_limit(key, c, limit, volume, price)
                store(key, pair)
                r = pair[0]
                rows.append(
                    dict(
                        network=key,
                        case=r["case"],
                        limit=limit,
                        ticket=price,
                        load=volume,
                        low_weight=1 - weight,
                        base_weight=weight,
                        maximum_tested_usd_m=r["installed"] if r["screen"] else None,
                        iraqi_bank=r["bank"],
                        export_loan=r["eligible_loan"],
                        through_opening=r["through_opening"],
                        minimum_paid=r["minimum"],
                        coverage=r["cover"],
                        irr=r["irr"],
                        clear=r["screen"],
                    )
                )
        for seconds, options in c["sized_accounts"].items():
            match = next(t for t in c["costs"] if t["headway_s"] == int(seconds))
            for fraction in O["capture_trials"][:-1]:
                volume = fraction / O["illustrative_capture"]
                store(
                    key,
                    account(
                        options["terms"],
                        options["annual"],
                        key,
                        label=f"size {limit} {seconds} s {fraction:.0%}",
                        days=days,
                        cap=match["cap_8"],
                        ticket=T["test_ticket"],
                        volume=volume,
                        sponsor_limit=limit,
                    ),
                )
    return rows
