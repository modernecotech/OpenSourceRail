"""Apply each feeder contract to the corresponding project ledger exactly once.

A network, a small opening and a cumulative order use different walking markets
and financing terms. Only compare like with like. No headcount or cash is
transferred between grants.
"""

from copy import deepcopy
from math import ceil, floor, isclose

from . import capital, first_cash, funding, independent, mobility, raises
from .feeders import DAYS, MARKET, COLLECT, P, O, M, DEMAND
from .feeder_inputs import OPENINGS, ORDERS


def matched(service, paid):
    """Size train service on the typical day before converting journeys to annual sales."""
    f = DAYS / 365
    result = dict(
        service,
        trips=service["trips"] * f,
        intervals=service["intervals"] * f,
        markets=[dict(m, trips=m["trips"] * f) for m in service["markets"]],
        sales_days=DAYS,
    )
    if not isclose(result["trips"] * COLLECT / DAYS, paid):
        raise ValueError("Service and sales allocation mismatch")
    return result


def network(row, g, label, res, *, walk_share=DEMAND["walk_share"], shops=False):
    """Price incremental boardings at the station's active services.

    The initial control retains the original citywide line weights to reproduce
    the source study. Return uses active station lines and a new fleet run.
    """
    d, _, loads = res
    if (
        row["name"] != g["name"]
        or d["network"] != g["name"]
        or g["name"] in OPENINGS + ORDERS
        or row["sites"] != d["sites"]
        or row["evaluation"] != g["revision"]["study"]
    ):
        raise ValueError("Wrong feeder network")
    if not 0 < walk_share <= 1 or not 0 <= g["near"] <= g["far"]:
        raise ValueError("Walk market")
    walk = (
        (g["near"] + (g["far"] - g["near"]) * O["outer_walk_weight"])
        * MARKET.journeys
        * walk_share
        * COLLECT
    )
    paid = walk + d["new_paid"]
    scale = paid / COLLECT / sum(mobility.allocate(row)[2].values())
    connections = (
        {k: v / COLLECT for k, v in loads.items()} if d["roads"] == "Return" else {}
    )
    service = matched(
        mobility.plan(
            row, scale, connections=connections, directional=d["roads"] == "Return"
        ),
        paid,
    )
    a, cash = independent.commercial(
        service,
        label,
        0,
        leases=shops,
        operate=shops,
        blocks=None if shops else 0,
        elasticity=0,
        fixed_ticket=d["rail_fare"],
        minibus_m=d["bus_cost_m"],
    )
    if (
        not isclose(a["annual_paid_m"] * M / DAYS, paid)
        or a["availability"]
        or (not shops and a["commercial"])
    ):
        raise ValueError("Feeder charges, support or shops duplicated")
    e = capital.equity(a, cash)
    debt = [x for x in cash if x["debt_service"]]
    gap = max(
        (P["coverage"] * x["debt_service"] - x["available"]) / (x["fares"] / paid)
        for x in debt
    )
    room = min(
        (x["available"] - P["coverage"] * x["debt_service"]) / x["cost_index"]
        for x in debt
    )
    full = max(0, d["operator_cost_m"] - max(0, d["bus_cost_m"] + room))
    if any(x["peak"] > x["usable"] + 1e-6 for x in service["service"]):
        raise ValueError("Unsized passenger service")
    gate = a["screen"] and independent.passes((a, cash))
    out = dict(
        d,
        scenario=label,
        walk_share=walk_share,
        commercial=shops,
        walk_paid=walk,
        paid_total=paid,
        fleet=a["fleet"],
        installed_m=a["installed"],
        through_opening_m=e["through_opening"],
        cover=a["min_dscr"],
        irr=e["irr"],
        npv_m=e["npv"],
        later_calls_m=e["later_calls"],
        frequency_hold=a["frequency_hold"],
        extra_for_cover_fixed_service=max(0, ceil(gap)),
        finance_screen=gate,
        unfunded_partner=d["outside_m"] > 1e-7,
        funded_screen=gate and d["outside_m"] < 1e-7,
        min_external_for_cover_m=full if d["plan"] == "Partner" else None,
        margin_for_cover_m=room,
        working_m=e["working"],
        opex_m=a["opex"],
        minimum_investor_daily=a["investor_minimum_daily"],
        max_tph=a["max_tph"],
        peak_ratio=max(x["peak"] / x["usable"] for x in service["service"]),
        cash_calls_m=e["total_equity_calls"],
        moic=e["moic"],
    )
    return out, service["service"], cash, e


def opening(g, candidate, res, seconds, *, revised=None):
    """Rebuild both debts and investor calls on the short section, including the minibus reserve."""
    d, _, loads = res
    key = g["name"]
    if (
        key not in OPENINGS
        or d["network"] != key
        or set(loads) - candidate["itinerary"]["shares"].keys()
    ):
        raise ValueError("Wrong opening")
    c = next(x for x in candidate["costs"] if x["headway_s"] == seconds)
    if (
        c["candidate"] != g["revision"]["candidate"]
        or c["evaluation"] not in g["revision"]["evaluation"]
        or c["sites"] != d["sites"]
    ):
        raise ValueError("Opening identity mismatch")
    account = revised or first_cash.sized_account(candidate, seconds)
    a = dict(account["terms"])
    orig = a["annual_paid_m"] * M / DAYS
    walk = orig * DEMAND["opening_fraction"]
    a["opex"] += d["bus_cost_m"]
    paid = walk + d["new_paid"]
    # A transfer uses space on both lines but still earns a single fare.
    mix = candidate["itinerary"]
    transfers = mix["change"]
    upper = O["places"] * O["usage"] * O["availability"] * 3600 / seconds
    peak = max(O["peak_fractions"]) / COLLECT
    show = {
        k: peak
        * (walk * v + (1 - transfers) * loads.get(k, 0) + transfers * d["new_paid"])
        for k, v in mix["shares"].items()
    }
    if not isclose(sum(show.values()), peak * (1 + transfers) * paid):
        raise ValueError("Check the number of linked boardings")
    line_cap = floor(upper * paid / max(show.values()))
    limit = min(c["cap_10"], line_cap)
    term, cash = funding.account(
        a,
        account["annual"],
        key,
        label=d["plan"],
        days=DAYS,
        cap=limit,
        sponsor_limit=funding.T["sponsor_limits"][0],
        ticket=d["rail_fare"],
        volume=paid / orig,
    )
    return (
        dict(
            d,
            headway=seconds,
            walk_paid=walk,
            paid_total=term["paid"],
            cover=term["cover"],
            irr=term["irr"],
            npv_m=term["npv"],
            through_opening_m=term["through_opening"],
            minimum=term["minimum"],
            capacity=term["capacity"],
            published_capacity=c["cap_10"],
            buyer_m=term["eligible_loan"],
            bank_m=term["bank"],
            all_in_m=term["through_opening"] + term["principal"],
            installed_m=term["installed"],
            line_capacity=line_cap,
            peak_ratio=max(show.values()) / upper,
            within_capacity=term["within_capacity"],
            shortfall_m=term["shortfall"],
            later_calls_m=term["later_calls"],
            finance_screen=term["screen"],
            funded_screen=term["screen"] and d["outside_m"] < 1e-7,
        ),
        cash,
    )


def phased(
    orders,
    layouts,
    results,
    locked=None,
    *,
    volume=1.0,
    ticket=raises.TICKET,
    programme="concurrent",
    comparison=None,
    escalation=raises.M["build_index"]
):
    """Cumulative demand, but incremental commitments and project accounts."""
    series = deepcopy(orders[:2])
    rows = []
    keys = (comparison,) if comparison else ORDERS
    for i, (key, sample, order) in enumerate(zip(keys, results, series, strict=True)):
        d, _, loads = sample
        g = layouts[key]
        if (
            d["network"] != key
            or d["sites"] != order["sites"]
            or set(loads) - set(order["codes"])
            or order["candidate"] != g["revision"]["candidate"]
            or order["assembly"] != g["revision"]["assembly"]
        ):
            raise ValueError("Stage identity mismatch")
        rates = order["rates"]["optimised"]
        rates["opex"] += d["bus_cost_m"]
        rates["upkeep"]["minibus"] = d["bus_cost_m"]
        b = order["boarding"]
        for x in b["lines"]:
            added = loads.get(x["line"], 0)
            scale = 1 + added / x["paid"]
            x["peak"] *= scale
            x["ratio"] *= scale
            x["paid"] += added
        busiest = max(b["lines"], key=lambda x: x["ratio"])
        b.update(
            paid=b["paid"] + d["new_paid"],
            busiest=busiest["line"],
            peak=busiest["peak"],
        )
        b["capacity"] = floor(b["paid"] / busiest["ratio"])
        if not isclose(sum(x["paid"] for x in b["lines"]), b["paid"]):
            raise ValueError("Overlapping stages")
        rows.append(
            dict(
                d,
                paid_total=b["paid"],
                peak=busiest["ratio"],
                busiest=busiest["line"],
                capacity=b["capacity"],
            )
        )
    for i, x in enumerate(rows):
        p = raises.programme(
            "feeder",
            count=i + 1,
            service_orders=series,
            comparison=comparison,
            escalation=escalation,
            calendar=programme if "programme_bid" in series[0] else "original",
            volume=volume,
            ticket=ticket,
            locked=locked[i] if locked else None,
        )
        t = p["terms"]
        if not isclose(
            t["daily"],
            x["paid_total"]
            * volume
            * (ticket / raises.TICKET) ** P["commercial"]["elasticity"],
        ):
            raise ValueError("Check the cumulative order volume")
        yield dict(
            x,
            cover=t["coverage"],
            lead_irr=t["lead_irr"],
            npv_m=t["npv"],
            addition_funding_m=p["facilities"][-1]["total"],
            finance_screen=t["screen"],
            funded_screen=t["screen"]
            and all(q["outside_m"] < 1e-7 for q in rows[: i + 1]),
            bank=[q["bank"] for q in p["facilities"]],
            additional_capital_m=t["additional"],
            initial_call_m=t["initial"],
            equity_m=t["equity"],
            irr=t["irr"],
            within_budget=t["within_envelopes"],
            annual_bus_increment_m=x["bus_cost_m"]
            - (rows[i - 1]["bus_cost_m"] if i else 0),
        ), p
