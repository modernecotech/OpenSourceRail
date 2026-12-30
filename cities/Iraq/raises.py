"""Quarterly capital calls for two optional tranches in one Baghdad concession.

All amounts in USD millions. Each order needs signed commitments for its
full equity requirement. Each investor funds a pro rata share of net annual
calls. Only the earlier engineering comparison has fixed subscriptions.
"""

from math import isclose, fsum, ceil, floor
from itertools import accumulate
from .capital import SEED, REQUEST, present, irr
from .finance import P, YEARS
from .first_cash import O, RISKS, F
from .funding import BANK, TERM, T, instalment
from .stage_orders import M, NETWORK, RULES, works, orders

Q = 4
END = Q * YEARS
SUBSCRIPTIONS = RULES["subscriptions"]
TEST = RULES["test"]
TARGET = M["stage_target"]
STEP = M["interval_quarters"]
PEAK = NETWORK["interval_s"]
CPI = P["inflation"]
DAYS = O["equivalent_days"]
TICKET = T["test_ticket"]
RATE = P["rates"][-1]
BUYER_SHARE = P["loan_share"]
MIN_COVER = P["coverage"]
STRESS = RISKS["demand_down"]
LEVERAGE = F["debt_share"]
BUILD = M["build_quarters"]
YEARS_BUILD = BUILD // Q
HURDLE = P["hurdle"]


def total(rows, name):
    return fsum(r[name] for r in rows)


def by_year(values):
    return [fsum(values[i : i + Q]) for i in range(0, END, Q)]


def annual(rows, key):
    return by_year([r[key] for r in rows])


def entry(order, sequence, delay, accepted, ring=False, *, advance=0):
    """Hold the initial buyer tranche constant when the later close moves."""
    start = sequence * delay
    draw = "ring_" if sequence and ring else ""
    duration = (M["ring_build_quarters"] if draw else BUILD) - advance
    open_q = start + duration
    if (
        start % Q
        or start < 0
        or type(advance) is not int
        or advance < 0
        or advance % Q
        or duration < Q
        or duration % Q
        or BUILD % Q
        or delay < Q
        or max(P["term"], TERM) * Q > END - open_q
        or not 0 <= accepted <= 1
        or not 0 < BUYER_SHARE <= 0.85
    ):
        raise ValueError("Timing or loan coverage outside the concession")
    for k in (draw + "export_draw", draw + "local_draw"):
        if not M[k] or min(M[k]) < 0 or not isclose(sum(M[k]), 1):
            raise ValueError("Unfunded cash curve")
    contract = order["contract"] * accepted
    loan = BUYER_SHARE * contract
    return dict(
        stage=1 + sequence,
        start=start,
        opening=open_q,
        price_origin=BUILD - advance,
        draw=draw,
        base=order["installed"],
        proposed=order["contract"],
        contract=contract,
        uk=contract * P["uk_share"],
        buyer=loan,
        deposit=contract - loan,
        local=order["installed"] - contract,
    )


def operations(term, order, increments, *, ticket, volume, fares, settlement, costs):
    """Incremental riders only, ramping separately. Expiry is common to both lines."""
    first = term["opening"] // Q
    years = YEARS - first
    # The annual fare and wage indices start with the first passenger year.
    origin = term["price_origin"] // Q
    prices = [(1 + costs) ** (y - origin) for y in range(first, YEARS)]
    bill = []
    for age, index in enumerate(prices, 1):
        replacement = sum(
            item["amount"]
            for item in order["renewals"].values()
            if not age % item["age"]
        )
        # Hand back serviceable assets. Cover final-year renewals in addition to the exit works.
        due = replacement + (
            P["handback_share"] * order["installed"] if age == years else 0.0
        )
        bill.append(due * index)
    # Ensure the renewal account covers every due date including handback.
    reserve = max(
        x / y for x, y in zip(accumulate(bill), accumulate(prices), strict=True)
    )
    for i in range(END):
        y = i // Q
        offset = y - first
        live = offset >= 0
        ramp = 0 if not live else P["ramp"][offset] if offset < len(P["ramp"]) else 1.0
        paid = increments * ramp * volume * DAYS / Q / 1e6
        operating = order["opex"] * prices[offset] / Q if live else 0.0
        allocation = reserve * prices[offset] / Q if live else 0.0
        due = bill[offset] if live and (i + 1) % Q == 0 else 0.0
        # Interim receipts are limited to released routes. Pay the common
        # cost from the first train. Re-start the ordinary ramp at the
        # complete opening and do not carry volumes through a second time.
        if i in term.get("partial", {}):
            progress = term["partial"][i]
            paid = (
                increments * P["ramp"][0] * progress["volume"] * volume * DAYS / Q / 1e6
            )
            operating = order["opex"] * progress["cost"] / Q
            allocation = reserve * progress["cost"] / Q
        fare = ticket * (1 + fares) ** max(0, y - origin)
        sales = paid * fare * settlement
        yield dict(
            trips_m=paid,
            receipts=sales,
            operating=operating,
            provision=allocation,
            renewal_bill=due,
            cfads=sales - operating - allocation,
        )


def repayment(term, principal, bank, rate):
    """No grace. Semiannual export principal and quarterly bank annuity."""
    years = TERM if bank else term["export_term"]
    periods = Q if bank else 2
    step = Q // periods
    count = years * periods
    coupon = rate / periods
    regular = principal * instalment(coupon, count)
    balance = principal
    for i in range(1, END + 1):
        t = i - term["opening"]
        interest = due = 0.0
        if 0 < t <= years * Q and not t % step:
            interest = balance * coupon
            due = (
                balance
                if t == years * Q
                else regular - interest if bank else principal / count
            )
            balance -= due
        yield due, interest
    if abs(balance) > 1e-7:
        raise ValueError("Unpaid debt at handback")


def service(term, bank, rate):
    exposure = list(repayment(term, term["buyer"], False, RATE))
    local = list(repayment(term, bank, True, rate))
    return [
        dict(
            buyer_principal=a,
            buyer_interest=b,
            bank_principal=c,
            bank_interest=d,
            service=a + b + c + d,
        )
        for (a, b), (c, d) in zip(exposure, local, strict=True)
    ]


def available(info, margin, rate, prior, limit):
    """Protect the first ticket-only order even if expansion never happens.

    Fix each loan at its close. Later debt can use headroom only once.
    The commercial margin includes both reduced patronage and lower solar output.
    """
    standalone = service(info, 0, rate)
    unit = service(info, 1, rate)
    gross = annual(standalone, "service")
    demand = annual(unit, "service")
    capacity = [
        (c / MIN_COVER - p - f) / (u - f)
        for c, p, f, u in zip(margin, prior, gross, demand, strict=True)
        if u > f + 1e-9
    ]
    if not capacity:
        raise ValueError("Missing bank service")
    maximum = max(0, min(info["local"], info["base"] * LEVERAGE - info["buyer"]))
    return min(maximum, max(0, min(capacity))) if limit else maximum


def invoice_curve(annual_weights, quarters):
    """Interpolate the cumulative payment curve onto the new quarter ends.

    Integrate the original annual shares over exact overlaps. A revised
    construction date can never discard the last year's equipment invoices.
    Signing deposits are paid separately and retain their own dates.
    """
    n = len(annual_weights)
    if (
        type(quarters) is not int
        or quarters < Q
        or quarters % Q
        or not n
        or min(annual_weights) < 0
        or not isclose(fsum(annual_weights), 1)
    ):
        raise ValueError("Invalid work programme or invoice shares")
    if n * Q == quarters:
        return [w / Q for w in annual_weights for _ in range(Q)]
    return [
        fsum(
            w * max(0, min((j + 1) * n, (i + 1) * quarters) - max(j * n, i * quarters))
            for i, w in enumerate(annual_weights)
        )
        / quarters
        for j in range(quarters)
    ]


def invoices(term, bank, proportional=False):
    """Draw loans on measured shares of work after the separate deposit."""
    local, buyer = term["local"], term["buyer"]
    if not 0 <= bank <= local or local <= 0:
        raise ValueError("Invalid bank fraction")
    equity = local - bank
    available = bank
    draws = []
    duration = term["opening"] - term["start"]
    for a, b in zip(
        invoice_curve(M[term["draw"] + "local_draw"], duration),
        invoice_curve(M[term["draw"] + "export_draw"], duration),
        strict=True,
    ):
        work = a * local
        draw = a * bank if proportional else max(0.0, work - equity)
        draw = min(draw, available)
        available -= draw
        equity = max(0.0, equity - work + draw)
        draws.append((work, draw, b * buyer))
    if (
        equity > 1e-7
        or not isclose(fsum(x[1] for x in draws), bank, abs_tol=1e-7)
        or not isclose(fsum(x[2] for x in draws), buyer, abs_tol=1e-7)
    ):
        raise ValueError("Unallocated contract bill")
    return draws


def facility(
    data, bank, order, ops, *, rate, escalation, overrun, costs, bridge, proportional
):
    """Cash deposit up front. Loans only against end-quarter eligible invoices."""
    m = data.copy()
    pay = service(m, bank, rate)
    buyer = m["buyer"]
    opening = m["opening"]
    working = (
        order["opex"]
        * (1 + costs) ** ((opening - m["price_origin"]) // Q)
        * REQUEST["working_months"]
        / 12
    )
    months = REQUEST["debt_reserve_months"]
    if m["subscriptions"] == "pro_rata":
        # Semiannual export instalments decline as principal falls. Half of
        # the busiest year's total would understate the first six months.
        if not 0 < months <= 3 * len(pay) or months % 3:
            raise ValueError("Reserve period must be a whole number of quarters")
        periods = months // 3
        reserve = max(
            total(pay[i : i + periods], "service")
            for i in range(len(pay) - periods + 1)
        )
    else:
        # Retain the earlier annual convention for the reference ledger.
        reserve = max(annual(pay, "service")) * months / 12
    start = m["start"]
    # Optional separate revolver for one quarter of eligible invoices.
    # Pay suppliers first. Both permanent lenders reimburse at quarter end.
    claims = invoices(m, bank, proportional)
    line = max(b + c for _, b, c in claims) if bridge else 0.0
    fees = P["fee"] * (buyer + bank + line)
    premium = M["premium_share"] * buyer
    seed = SEED if m["stage"] == 1 else 0.0
    x = y = 0.0
    rows = []
    for i, (serv, earn) in enumerate(zip(pay, ops, strict=True)):
        t = i - start
        begin = t == 0
        finish = i + 1 == opening
        amount = loan = local = cost = standby = 0.0
        if start <= i < opening:
            work, local, loan = claims[t]
            amount = work + loan
            cost = (x * RATE + y * rate) / Q
            standby = (bank + buyer - x - y) * M["standby_rate"] / Q
        # A cost increase earns no automatic extension of either loan.
        increase = amount * ((1 + overrun) * (1 + escalation) ** ((i + 1) / Q) - 1)
        paid = m["deposit"] if begin else 0
        x += loan - serv["buyer_principal"]
        y += local - serv["bank_principal"]
        liquid_at = min(term_q for term_q in (opening, *m.get("partial", {})))
        wk = working if i + 1 == liquid_at else 0.0
        ds = reserve if finish else 0.0
        works_due = amount + paid + increase
        signing = fees + premium + seed if begin else 0.0
        float_draw = local + loan if bridge else 0.0
        float_interest = float_draw * rate / Q
        if start <= i < opening:
            standby += (line - float_draw) * M["standby_rate"] / Q
        uses = works_due + cost + signing + standby + wk + ds + float_interest
        rows.append(
            dict(
                q=i + 1,
                stage=m["stage"],
                year=i // Q + 1,
                deposit=paid,
                work_after_deposit=amount,
                overrun=increase,
                works=works_due,
                formation=seed if begin else 0,
                fees=fees if begin else 0,
                premium=premium if begin else 0,
                undrawn_fee=standby,
                build_interest=cost,
                bridge_draw=float_draw,
                bridge_repaid=float_draw,
                bridge_interest=float_interest,
                deposit_reserve=ds,
                working=wk,
                uses=uses,
                buyer_draw=loan,
                bank_draw=local,
                buyer_out=x,
                bank_out=y,
                net_need=uses - loan - local,
                **earn,
                **serv,
            )
        )
    if (
        max(abs(x), abs(y)) > 1e-6
        or not isclose(total(rows, "works"), m["base"] + total(rows, "overrun"))
        or min(r["net_need"] for r in rows) < -1e-7
    ):
        raise ValueError("Debt balance or invoiced scope")
    # On the commercial timetable size the first call AFTER debt, invoices,
    # reserves, interest and fees are known. Development cash sits inside it.
    # "anchor" and "partner" retain the ledger's earlier field names. They
    # represent first-year and later calls to the SAME pool in this case.
    first_year = total(rows[start : start + Q], "net_need")
    if m["subscriptions"] == "pro_rata":
        m["anchor"] = first_year
    else:
        m["anchor"] = RULES["historical"]["subscriptions_m"][m["stage"] - 1]
    # Subscribe at the start of the construction year. Pay the contractor
    # subsequently. Keep dedicated funds for each order, even during overlap.
    ahead = 0.0
    for i, r in enumerate(rows):
        r["begin_cash"] = ahead
        r["anchor"] = m["anchor"] if i == start else 0.0
        ahead += r["anchor"]
        call = max(0, total(rows[i : i + Q], "net_need") - ahead) if not i % Q else 0.0
        ahead += call - r["net_need"]
        if ahead < -1e-6:
            raise ValueError("Unfunded stage invoice")
        r.update(
            partner=call,
            end_cash=ahead,
            before_reimbursement=max(
                0.0, r["buyer_draw"] + r["bank_draw"] - ahead - r["bridge_draw"]
            ),
        )
    if abs(ahead) > 1e-5:
        raise ValueError("Anchor exceeds the construction cash needed")
    bound = next(
        (
            i + 1
            for i, a in enumerate(accumulate(r["net_need"] for r in rows))
            if a > m["anchor"] + 1e-7
        ),
        None,
    )
    paid = total(rows, "anchor") + total(rows, "partner")
    if not isclose(paid + buyer + bank, total(rows, "uses")):
        raise ValueError("Financial close failed to balance")
    # Incremental repayments alone give a useful warning for the second stage.
    inc = min(
        (
            v / w
            for v, w in zip(annual(rows, "cfads"), annual(rows, "service"), strict=True)
            if w > 1e-7
        ),
        default=None,
    )
    m.update(
        bank=bank,
        fee=fees,
        premium=premium,
        interest=total(rows, "build_interest"),
        bridge_limit=line,
        bridge_interest=total(rows, "bridge_interest"),
        undrawn_fee=total(rows, "undrawn_fee"),
        working=working,
        debt_reserve=reserve,
        seed=seed,
        total=total(rows, "uses"),
        installed=total(rows, "works"),
        gap=total(rows, "uses") - TARGET,
        partner=total(rows, "partner"),
        equity=paid,
        incremental_cover=inc,
        local_ceiling=min(m["local"], m["contract"] * TEST["local_ceiling"]),
        cash_at_close=m["deposit"] + fees + premium + seed,
        first_year_cash=first_year,
        first_quarter_cash=rows[start]["net_need"],
        fresh_at_close=first_year - seed,
        later_calls=paid - first_year,
        first_unfunded=bound,
        bank_rate=rate,
        local_equity_first=not proportional,
        first_bank_draw=next(
            (row["q"] for row in rows if row["bank_draw"] > 1e-7), None
        ),
        ten_percent=T["bank_downpayment_share"] * m["contract"],
        five_percent=m["deposit"] - T["bank_downpayment_share"] * m["contract"],
        works_gap_after_split=m["base"]
        - buyer
        - T["bank_downpayment_share"] * m["contract"]
        - m["anchor"],
    )
    return m, rows


# A single borrower pays both tranches from this network only. Keep liquidity,
# future replacements and the two unspent construction accounts segregated.
TOTALS = (
    "anchor",
    "partner",
    "formation",
    "deposit",
    "work_after_deposit",
    "overrun",
    "works",
    "fees",
    "premium",
    "undrawn_fee",
    "build_interest",
    "deposit_reserve",
    "working",
    "uses",
    "bridge_draw",
    "bridge_repaid",
    "bridge_interest",
    "buyer_draw",
    "bank_draw",
    "trips_m",
    "receipts",
    "operating",
    "provision",
    "renewal_bill",
    "cfads",
    "buyer_principal",
    "buyer_interest",
    "bank_principal",
    "bank_interest",
    "service",
)
BALANCES = (
    "buyer_out",
    "bank_out",
    "end_cash",
    "liquidity",
    "renewal_balance",
    "available",
    "cash",
)


def waterfall(stacks, last, label, reuse, *, pooled=False):
    protect = renewals = cash = total_cash = 0.0
    flow = []
    year_cover = [
        (a / b if b > 1e-8 else None)
        for a, b in zip(
            by_year([total(s, "cfads") for s in zip(*stacks, strict=True)]),
            by_year([total(s, "service") for s in zip(*stacks, strict=True)]),
            strict=True,
        )
    ]
    for i, lot in enumerate(zip(*stacks, strict=True)):
        x = dict(
            case=label,
            q=i + 1,
            year=i // Q + 1,
            period=i % Q + 1,
            opening_cash=total_cash,
            start_investor=lot[0]["anchor"],
            second_investor=lot[1]["anchor"] if len(lot) == 2 else 0.0,
        )
        x.update({key: total(lot, key) for key in TOTALS + BALANCES[:3]})
        x["before_reimbursement"] = total(lot, "before_reimbursement")
        # With both banks' consent, transfer only prior-year residual operating
        # cash after the last cover test. The subscriber backstop remains.
        released_to_build = 0.0
        if (
            reuse
            and len(lot) == 2
            and i
            and not i % Q
            and year_cover[i // Q - 1] is not None
            and year_cover[i // Q - 1] >= MIN_COVER - 1e-8
        ):
            released_to_build = max(0, min(cash, lot[1]["partner"]))
            cash -= released_to_build
            x["partner"] -= released_to_build
        if pooled:
            # A subscriber in each order participates in ALL its cash calls.
            # "partner" is still the total of follow-on calls in this period.
            x["start_investor"] += lot[0]["partner"]
            if len(lot) > 1:
                x["second_investor"] += lot[1]["partner"] - released_to_build
        x["retained_for_build"] = released_to_build
        protect += x["deposit_reserve"] + x["working"]
        renewals += x["provision"] - x["renewal_bill"]
        if min(protect, renewals) < -1e-6:
            raise ValueError("Short reserve")
        cash += x["cfads"] - x["service"]
        # Do not fund operations out of undrawn loans or next year's equity.
        rescue = max(0, -cash)
        cash += rescue
        released = 0
        year_end = (i + 1) % Q == 0
        coverage = year_cover[i // Q]
        if i + 1 == END:
            released = protect + renewals
            cash += released
            protect = renewals = 0
        dividend = (
            cash
            if year_end
            and i + 1 > last
            and (coverage is None or coverage >= MIN_COVER - 1e-8)
            else 0
        )
        cash -= dividend
        total_cash = cash + protect + renewals + x["end_cash"]
        equity = x["anchor"] + x["partner"] + rescue
        funding = equity + x["buyer_draw"] + x["bank_draw"] + x["bridge_draw"]
        spending = x["uses"] - x["working"] - x["deposit_reserve"] + x["bridge_repaid"]
        # True bank reconciliation: moving money between project accounts is
        # neither a second receipt nor an extra payment to third parties.
        check = (
            x["opening_cash"]
            + funding
            + x["receipts"]
            - spending
            - x["operating"]
            - x["renewal_bill"]
            - x["service"]
            - dividend
            - total_cash
        )
        if abs(check) > 1e-6 or total_cash < -1e-6:
            raise ValueError("Quarterly cash does not balance")
        x.update(
            operating_call=rescue,
            equity=equity,
            paid_out=dividend,
            net=dividend - equity,
            released=released,
            liquidity=protect,
            renewal_balance=renewals,
            available=cash,
            cash=total_cash,
            residual=check,
            cover=coverage if year_end else None,
        )
        flow.append(x)
    if abs(total_cash) > 1e-6:
        raise ValueError("Unallocated terminal value")
    return flow


def recap(flow):
    for y in range(YEARS):
        section = flow[Q * y : Q * (y + 1)]
        row = section[-1]
        yield dict(
            case=row["case"],
            year=y + 1,
            opening_cash=section[0]["opening_cash"],
            peak_before_reimbursement=max(x["before_reimbursement"] for x in section),
            **{
                k: total(section, k)
                for k in (
                    "start_investor",
                    "second_investor",
                    *TOTALS,
                    "retained_for_build",
                    "operating_call",
                    "equity",
                    "paid_out",
                    "net",
                    "released",
                    "residual",
                )
            },
            **{k: row[k] for k in BALANCES + ("cover",)},
        )


def investors(flow, step_up=0.0, *, pooled=False):
    """Equal ordinary shares or later issues priced on a negotiated annual rise.

    A higher issue price changes the distribution split only. No new money,
    promised return or equity transfer is assumed from the timing test.
    """
    amounts = {
        k: [0.0] * (END + 1)
        for k in ("start_investor", "second_investor", "partner", "operating_call")
        if k != "partner" or not pooled
    }
    proceeds = {k: 0.0 for k in amounts}
    contributed = {k: total(flow, k) for k in amounts}
    shares = {k: 0.0 for k in amounts}
    for i, x in enumerate(flow):
        for key, seq in amounts.items():
            seq[i] -= x[key]
            shares[key] += x[key] / (1 + step_up) ** (i / Q)
        pool = sum(shares.values())
        for k, seq in amounts.items():
            portion = (shares[k] / pool) * x["paid_out"]
            proceeds[k] += portion
            seq[i + 1] += portion
    amounts["all"] = [sum(p) for p in zip(*amounts.values(), strict=True)]
    contributed["all"] = sum(contributed.values())
    proceeds["all"] = sum(proceeds.values())
    if not isclose(proceeds["all"], total(flow, "paid_out"), abs_tol=1e-6):
        raise ValueError("Distribution split")
    capital = {}
    for k, x in amounts.items():
        if contributed[k] < 1e-8:
            continue
        r = irr(x)
        npv = present(x, (1 + HURDLE) ** (1 / Q) - 1)
        recovered = list(accumulate(x))
        last = max((i for i, v in enumerate(recovered) if v < -1e-7), default=-1)
        capital[k] = dict(
            paid=contributed[k],
            fraction=shares[k] / pool if k != "all" else 1.0,
            received=proceeds[k],
            multiple=proceeds[k] / contributed[k],
            npv=npv,
            payback_year=(last + 1) / Q if 0 <= last < END else None,
            irr=(1 + r) ** Q - 1 if r is not None else None,
        )
    return capital


def programme(
    label,
    *,
    level="optimised",
    interval=PEAK,
    delay=STEP,
    advance=0,
    count=2,
    option=1,
    reuse=False,
    bridge=False,
    proportional=False,
    volume=1.0,
    ticket=TICKET,
    fares=CPI,
    costs=CPI,
    settlement=1.0,
    rate=BANK,
    escalation=M["build_index"],
    accepted=1.0,
    overrun=0.0,
    cap=True,
    locked=None,
    follow_volume=1.0,
    service_orders=None,
    comparison=None,
    export_term=P["term"],
    calendar="original",
):
    if calendar not in (
        "original",
        "concurrent",
        "at completion",
        "after batch proof",
        "former dates",
    ):
        raise ValueError("Unpriced opening strategy")
    if calendar != "original" and (
        service_orders is None or advance or delay != STEP or option != 1
    ):
        raise ValueError("Supply a matched priced calendar")
    if (
        count not in (1, 2)
        or type(advance) is not int
        or advance not in (0, TEST["earlier_quarters"])
        or type(delay) is not int
        or delay < Q
        or delay % Q
        or type(export_term) is not int
        or type(option) is not int
        or option < 1
        or not 0 <= accepted <= 1
        or min(volume, settlement, rate, ticket, follow_volume, export_term) <= 0
        or export_term > YEARS - (BUILD - advance + (count - 1) * delay) / Q
        or settlement > 1
        or min(costs, fares, escalation, overrun) < 0
        or locked is not None
        and len(locked) != count
    ):
        raise ValueError("Stage sensitivity")
    if comparison and (
        service_orders is None
        or count != 1
        or len(service_orders) != 1
        or interval != PEAK
        or calendar != "concurrent"
        or level != "optimised"
    ):
        raise ValueError(
            "Each smaller layout must stand alone on the same operating basis"
        )
    series = orders()[interval] if service_orders is None else service_orders
    if service_orders is not None:
        from .stage_orders import smaller_order

        base = [smaller_order(comparison)] if comparison else orders()[interval]
        if (
            (not comparison and len(series) <= option)
            or len(series) > len(base)
            or any(
                x[k] != base[j][k]
                for j, x in enumerate(series)
                for k in (
                    "candidate",
                    "assembly",
                    "evaluation",
                    "interval",
                    "codes",
                    "sites",
                )
            )
        ):
            raise ValueError("Mismatched service alternative")
    if comparison:
        # A self-contained tender has no later assets to affect renewal dates.
        inputs = [series[0]["rates"][level]]
        network = [series[0]]
    else:
        inputs = works(level, interval, option, series=series)[:count]
        network = [series[0], series[option]][:count]
    factor = (ticket / TICKET) ** P["commercial"]["elasticity"]
    prior = [0.0] * YEARS
    margin = [0.0] * YEARS
    pooled = calendar != "original"
    if pooled and SUBSCRIPTIONS["include_solar_loss"] is not True:
        raise ValueError(
            "Commercial debt must cover simultaneous demand and solar losses"
        )
    if SUBSCRIPTIONS["method"] != "pro_rata" or SUBSCRIPTIONS["local_loan_step_m"] <= 0:
        raise ValueError("Unrecognised subscription method or local loan step")
    previous_solar = 0
    previous = 0
    tickets = []
    covers = []
    stacks = []
    contracts = []
    for j, (order, plan) in enumerate(zip(inputs, network, strict=True)):
        # The seven-weight curve pays for building M16 in this tranche.
        # An existing ring in the cumulative network does not require it again.
        ring_order = "M16" in set(plan["codes"]).difference(
            network[j - 1]["codes"] if j else ()
        )
        move = advance
        if calendar != "original":
            from .parallel import T as targets

            site = plan["programme_bid"]
            duration = targets["opening_quarters"][j]
            if calendar == "after batch proof":
                duration += Q
            if calendar == "former dates":
                duration = M["ring_build_quarters"] if j and ring_order else BUILD
            # The funded year cannot start before handover in any configuration.
            # Keep the original fixed comparison window when the works fit it.
            start_month = j * STEP * 3
            necessary = max(r["earn_month"] for r in site["routes"])
            if necessary != site["latest_month"] or start_month != site["start"]:
                raise ValueError("Mismatched works and finance calendar")
            if calendar == "after batch proof":
                necessary = max(
                    necessary, max(z["wait_for_last"] for z in site["routes"])
                )
            duration = max(duration, Q * ceil((necessary - start_month) / 12))
            move = (M["ring_build_quarters"] if j and ring_order else BUILD) - duration
        term = entry(order, j, delay, accepted, ring_order, advance=move)
        term["subscriptions"] = SUBSCRIPTIONS["method"] if pooled else "historical"
        if calendar != "original":
            term["price_origin"] = duration if not j else contracts[0]["opening"]
            if term["opening"] * 3 < necessary or (
                j and contracts[0]["opening"] > term["opening"]
            ):
                raise ValueError("Opening before handover or an earlier order")
            if calendar == "concurrent" and term["opening"] * 3 != site["completion"]:
                raise ValueError("Construction and loan dates differ")
            if calendar == "concurrent" and site["window_clear"] and j == 0:
                schedules = {v["line"]: v for v in site["phase"]}
                if {r["line"]: r["earn_month"] for r in site["routes"]} != {
                    k: 3 * v["begin"] for k, v in schedules.items()
                }:
                    raise ValueError("Early fares do not match route handover")
                partial = {}
                for quarter in range(site["fare_month"] // 3, term["opening"]):
                    live = [
                        x
                        for x in plan["boarding"]["lines"]
                        if schedules[x["line"]]["begin"] <= quarter
                    ]
                    if not live:
                        continue
                    share = fsum(x["paid"] for x in live) / plan["boarding"]["paid"]
                    fleet = sum(schedules[x["line"]]["active"] for x in live) / sum(
                        x["active"] for x in schedules.values()
                    )
                    common = targets["early_fixed_share"]
                    partial[quarter] = dict(
                        volume=share * targets["interim_demand"],
                        cost=common + (1 - common) * fleet,
                    )
                term["partial"] = partial
        if term["opening"] + export_term * Q > END:
            raise ValueError("Tranche exceeds concession")
        term["export_term"] = export_term
        gross = plan["boarding"]["paid"] * factor
        if j:
            gross = previous + (gross - previous) * follow_volume
        daily = gross - previous
        if daily <= 0:
            raise ValueError("Re-evaluate incremental use")
        previous = gross
        tickets.append(daily * volume)
        covers.append(gross * volume <= plan["boarding"]["capacity"])

        def operating(share, prices=order):
            return list(
                operations(
                    term,
                    prices,
                    daily,
                    ticket=ticket,
                    volume=share,
                    fares=fares,
                    settlement=settlement,
                    costs=costs,
                )
            )

        cash = operating(volume)
        downside = order
        if pooled and SUBSCRIPTIONS["include_solar_loss"]:
            from .reserve_funding import solar_premium

            cumulative = solar_premium(plan)
            extra = cumulative - previous_solar
            previous_solar = cumulative
            # The actual weak-sun case has already bought this energy.
            if not plan.get("sun_loss_priced"):
                downside = dict(order, opex=order["opex"] + extra)
        stress = annual(operating(STRESS, downside), "cfads")
        margin = [a + b for a, b in zip(margin, stress, strict=True)]
        bank = (
            locked[j]
            if locked is not None
            else available(term, margin, rate, prior, cap)
        )
        if pooled and locked is None:
            unit = SUBSCRIPTIONS["local_loan_step_m"]
            bank = unit * floor(bank / unit)
        if bank < 0 or bank > term["local"] + 1e-7:
            raise ValueError("Bank loan outside eligible local works")
        capital, stack = facility(
            term,
            bank,
            order,
            cash,
            rate=rate,
            escalation=escalation,
            overrun=overrun,
            costs=costs,
            bridge=bridge,
            proportional=proportional,
        )
        capital.update(
            additional_paid=daily * volume,
            km=plan["km"] - (network[0]["km"] if j else 0),
            sites=plan["sites"] - (network[0]["sites"] if j else 0),
            order=plan.get("reserve_id", plan["assembly"]),
        )
        if "reserve_id" in plan:
            from engineering.station_rail.common import identity

            capital.update(
                parent_assembly=plan["assembly"],
                reserve_evaluation=plan["reserve_evaluation"],
            )
            capital["finance_evaluation"] = identity(
                [
                    plan["reserve_evaluation"],
                    term,
                    order,
                    volume,
                    ticket,
                    fares,
                    settlement,
                    costs,
                    escalation,
                    rate,
                    overrun,
                    bridge,
                    calendar,
                    bank,
                ]
            )
        prior = [a + b for a, b in zip(prior, annual(stack, "service"), strict=True)]
        # Test the amounts actually requested, including fixed principal in
        # the stress cases. Sizing one loan correctly cannot validate another.
        stressed = min(
            (
                cash / debt
                for cash, debt in zip(margin, prior, strict=True)
                if debt > 1e-7
            ),
            default=None,
        )
        leverage = (capital["buyer"] + bank) / term["base"]
        capital.update(
            works_leverage=leverage,
            leverage_ok=leverage <= LEVERAGE + 1e-9,
            stress_cover=stressed,
            stress_ok=stressed is None or stressed >= MIN_COVER - 1e-7,
        )
        contracts.append(capital)
        stacks.append(stack)
    flow = waterfall(stacks, contracts[-1]["opening"], label, reuse, pooled=pooled)
    retained = total(flow, "retained_for_build")
    for x in contracts:
        x["retained"] = retained if x["stage"] == 2 else 0.0
        x["partner_drawn"] = x["partner"] - x["retained"]
        x["capital_drawn"] = x["equity"] - x["retained"]
    annual_rows = list(recap(flow))
    owners = investors(flow, pooled=pooled)
    reprice = investors(flow, HURDLE, pooled=pooled)
    vals = owners["all"]
    checks = [row for row in annual_rows if row["cover"] is not None]
    weakest = min(checks, key=lambda x: x["cover"])
    cover = weakest["cover"]
    # Scaling the same sold journeys through all years and phases. Hold lenders
    # fixed. Do not change the timetable or drop replacement contributions.
    fraction = max(
        (row["service"] * MIN_COVER + row["operating"] + row["provision"])
        / row["receipts"]
        for row in checks
    )
    mature = total(contracts, "additional_paid")
    tests = dict(
        pricing=level,
        option=option if count == 2 else 0,
        interval=interval,
        delay=delay,
        advance=advance,
        accepted=accepted,
        rate=rate,
        settlement=settlement,
        ticket=ticket,
        passengers=volume,
        second_demand=follow_volume,
        export_term=export_term,
        fares=fares,
        costs=costs,
        escalation=escalation,
        overrun=overrun,
        capped=cap,
    )
    reference = investors(
        waterfall(stacks[:1], contracts[0]["opening"], label, False, pooled=pooled),
        pooled=pooled,
    )["all"]["npv"]
    gap = vals["npv"] - reference
    key = dict(
        case=label,
        bridge=bridge,
        peak_bridge=max(x["bridge_draw"] for x in flow),
        temporary_shortfall=max(x["before_reimbursement"] for x in flow),
        stages=count,
        subscriptions=contracts[0]["subscriptions"],
        **tests,
        km=network[-1]["km"],
        daily=mature,
        threshold=mature * fraction,
        first_threshold=tickets[0] * fraction,
        capacity=all(covers),
        coverage=cover,
        low_year=weakest["year"],
        installed=total(flow, "works"),
        all_in=total(flow, "uses"),
        buyer=total(flow, "buyer_draw"),
        bank=total(flow, "bank_draw"),
        initial=total(flow, "anchor"),
        additional=total(flow, "partner"),
        retained=retained,
        rescue=total(flow, "operating_call"),
        equity=vals["paid"],
        irr=vals["irr"],
        npv=vals["npv"],
        lead_irr=owners["start_investor"]["irr"],
        lead_fraction=owners["start_investor"]["fraction"],
        staged_price_irr=reprice["start_investor"]["irr"],
        within_envelopes=all(x["gap"] < 1e-6 for x in contracts),
        leverage_ok=all(x["leverage_ok"] for x in contracts),
        stress_ok=all(x["stress_ok"] for x in contracts),
        increment_npv=gap,
        shareholder_hurdle=all(x["npv"] >= -1e-6 for x in owners.values()),
        cash_test=all(covers)
        and cover >= MIN_COVER - 1e-7
        and total(flow, "operating_call") < 1e-6
        and vals["npv"] > 0,
    )
    key["screen"] = (
        key["cash_test"]
        and key["leverage_ok"]
        and key["stress_ok"]
        and (pooled or key["within_envelopes"])
        and key["shareholder_hurdle"]
        and (count == 1 or gap >= 0)
    )
    return dict(
        terms=key,
        facilities=contracts,
        investors=owners,
        repriced=reprice,
        quarterly=flow,
        annual=annual_rows,
        accounts=stacks,
    )


def credit_exposure(plan):
    """Requested amounts, unpaid principal and balances at each quarter end.

    A lender can be committed before delivery. Keep the total signed amounts
    visible alongside drawn principal. UKEF decides how it counts commitments,
    interest, guarantees, premiums and foreign-exchange risk.
    """
    for row in plan["quarterly"]:
        current = [f for f in plan["facilities"] if f["start"] < row["q"]]
        yield dict(
            q=row["q"],
            year=row["year"],
            orders=len(current),
            buyer_signed=total(current, "buyer"),
            buyer_balance=row["buyer_out"],
            bank_signed=total(current, "bank"),
            bank_balance=row["bank_out"],
            debt_balance=row["buyer_out"] + row["bank_out"],
        )


def inflation_room(account):
    """Largest common annual invoice increase within a single fixed envelope.

    The deposit and committed loans stay fixed, as in the inflation stress.
    Equity must pay all escalation on work after signature. No part of this
    headroom is considered contracted cash.
    """
    use = total(account, "uses")
    if use > TARGET:
        # Even unchanged prices exceed this historical comparator.
        return None
    if not any(x["work_after_deposit"] > 0 for x in account):
        raise ValueError("No room for escalation")

    def cost(rate):
        return use + fsum(
            x["work_after_deposit"] * ((1 + rate) ** (x["q"] / Q) - 1) for x in account
        )

    lo, hi = 0.0, 1.0
    if cost(hi) <= TARGET:
        raise ValueError("Review escalation range")
    for _ in range(48):
        middle = (lo + hi) / 2
        if cost(middle) <= TARGET:
            lo = middle
        else:
            hi = middle
    return lo


def trials():
    base = programme("two closes")
    loans = [x["bank"] for x in base["facilities"]]
    yield base
    yield programme("first only", count=1)
    yield programme("second delayed", delay=TEST["delay_quarters"], locked=loans)
    yield programme("90% traffic", volume=STRESS, locked=loans)
    yield programme("75% traffic", volume=T["volume_stress"], locked=loans)
    yield programme("80% debt", cap=False)
    # Deliberately exceed the policy ceiling to bound the claim that an
    # Iraqi bank could finance every invoice outside the export package.
    yield programme(
        "all local debt", cap=False, locked=[x["local"] for x in base["facilities"]]
    )
    yield programme("cost increase", overrun=RISKS["cost_overrun"], locked=loans)
    yield programme("build inflation", escalation=TEST["escalation"], locked=loans)
    yield programme("no indexing", fares=0, costs=0, locked=loans)
    yield programme("fixed fares", fares=0, locked=loans)
    yield programme("collection loss", settlement=F["conversion_stress"], locked=loans)
    yield programme("higher rate", rate=BANK + TEST["rate_shock"], locked=loans)
    yield programme("limited exports", accepted=T["accepted_fraction"])
    yield programme("no buyer loan", accepted=0)
    yield programme("longer interval", interval=max(NETWORK["comparison_s"]))
    yield programme("shorter interval", interval=min(NETWORK["comparison_s"]))
    yield programme("higher receipt", ticket=TEST["alternative_fare"])
    yield programme("longer export term", export_term=T["extended_term"])
    for j, case in enumerate(orders()[PEAK][2:], 2):
        yield programme(
            "add " + " ".join(case["codes"][len(NETWORK["first"]) :]), option=j
        )
    yield programme("advance invoices", bridge=True, locked=loans)
    yield programme("pro rata bank", proportional=True, locked=loans)
    yield programme("reuse surplus", reuse=True, locked=loans)
    yield programme("expansion slow", follow_volume=T["volume_stress"], locked=loans)
    yield programme("first only at 90%", count=1, volume=STRESS, locked=loans[:1])
    yield programme(
        "first only at 75%", count=1, volume=T["volume_stress"], locked=loans[:1]
    )

    # Earlier opening is a quotation target conditional on physical handover.
    # Keep a failed fixed-loan trial and separately resize the debt.
    fast = TEST["earlier_quarters"]
    yield programme("earlier fixed loans", advance=fast, locked=loans)
    resized = programme("earlier resized loans", advance=fast)
    yield resized
    earlier = [x["bank"] for x in resized["facilities"]]
    yield programme("earlier first only", advance=fast, count=1, locked=earlier[:1])
    yield programme("earlier 90% traffic", advance=fast, volume=STRESS, locked=earlier)
    yield programme(
        "earlier escalation",
        advance=fast,
        escalation=TEST["escalation"],
        locked=earlier,
    )
    yield programme(
        "higher receipt fixed loans", ticket=TEST["alternative_fare"], locked=loans
    )


def expansion_limit(both, first):
    """At fixed prices and debt, when does expanding match the first order alone?"""
    target = first["terms"]["npv"]
    loans = [x["bank"] for x in both["facilities"]]

    def evaluate(factor):
        return programme("decision boundary", locked=loans, follow_volume=factor)

    left, right = 0.01, 3.0
    if not evaluate(left)["terms"]["npv"] < target < evaluate(right)["terms"]["npv"]:
        raise ValueError("Review additional demand range")
    for _ in range(35):
        trial = (left + right) / 2
        if evaluate(trial)["terms"]["npv"] >= target:
            right = trial
        else:
            left = trial
    test = evaluate(right)
    return dict(
        incremental_npv=both["terms"]["npv"] - target,
        first_npv=target,
        required_extra=test["facilities"][-1]["additional_paid"],
        required_total=test["terms"]["daily"],
        capacity_ok=test["terms"]["capacity"],
        alternative_npv=test["terms"]["npv"],
        increase=right - 1,
    )


def price_second_issue(expanded, first, proposed=None):
    """Price the two rounds independently, with equal rights within a round.

    All shares in each round are issued at its pre-agreed price as funds are
    called. No dividends precede the last call. In that case an existing share
    must retain its discounted dividends from stopping after the first order.
    The earliest new subscriber must still recover the price at the hurdle rate.
    """
    qrate = (1 + HURDLE) ** (1 / Q) - 1
    a, b = expanded["facilities"]
    first_order, extension = expanded["accounts"]
    if first["accounts"] != [first_order] or any(
        x["terms"]["retained"] or x["terms"]["rescue"] > 1e-7 for x in (first, expanded)
    ):
        raise ValueError(
            "Issue comparison requires the identical first round and no other calls"
        )

    def dividends(plan):
        rows = plan["quarterly"]
        start = next(i for i, x in enumerate(rows) if x["paid_out"] > 1e-7)
        if any(x["equity"] > 1e-7 for x in rows[start + 1 :]):
            raise ValueError("Reprice each distribution at the shares then issued")
        return [0.0] + [x["paid_out"] for x in rows]

    dist = dividends(expanded)
    old = present(dividends(first), qrate)
    both = present(dist, qrate)
    first_cash, next_cash = a["equity"], b["equity"]
    floor = next_cash * old / (first_cash * (both - old)) if both > old else None
    ceiling = (both * (1 + qrate) ** b["start"] - next_cash) / first_cash
    possible = floor is not None and floor <= ceiling
    # A route can be worth protecting without justifying a second issue.
    # Preserve the failed price interval and the equal-price comparison. Do
    # not invent a clearing price or abandon publication of the first order.
    if proposed is None and possible:
        proposed = (floor + ceiling) / 2
    if proposed is not None and proposed <= 0:
        raise ValueError("Subscription price must be positive")
    groups = []
    for price in ((1.0,) if proposed is None else (1.0, proposed)):
        first_group = len(groups)
        units = first_cash + next_cash / price
        for j, (accounts, basis) in enumerate(
            ((first_order, 1.0), (extension, price)), 1
        ):
            pooled = a["subscriptions"] == "pro_rata"
            for kind in (("syndicate",) if pooled else ("anchor", "partner")):
                calls = [
                    (x["anchor"] + x["partner"]) if pooled else x[kind]
                    for x in accounts
                ] + [0.0]
                paid = fsum(calls)
                portion = paid / basis / units
                net = [v * portion - c for v, c in zip(dist, calls, strict=True)]
                rate = irr(net)
                baseline = (
                    (old * paid / first_cash - present(calls, qrate)) if j == 1 else 0.0
                )
                groups.append(
                    dict(
                        case=expanded["terms"]["case"],
                        second_price=price,
                        stage=j,
                        subscriber=kind,
                        paid=paid,
                        price=basis,
                        fraction=portion,
                        npv=present(net, qrate),
                        outside_npv=baseline,
                        gain=present(net, qrate) - baseline,
                        irr=None if rate is None else (1 + rate) ** Q - 1,
                        floor=floor,
                        ceiling=ceiling,
                        interval_feasible=possible,
                        feasible=possible and floor <= price <= ceiling,
                    )
                )
        if not isclose(
            total(groups[first_group:], "npv"), expanded["terms"]["npv"], abs_tol=1e-6
        ):
            raise ValueError("Issue price must conserve project value")
    return dict(
        minimum=floor,
        maximum=ceiling,
        midpoint=(floor + ceiling) / 2 if possible else None,
        proposed_price=proposed,
        possible=possible,
        groups=groups,
    )
