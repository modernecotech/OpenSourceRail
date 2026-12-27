"""One project, one borrower. No transfers from other concessions."""

from math import ceil
from .capital import equity
from .finance import evaluate, priced, P, YEARS

PRIMARY = "independent"


def passes(pair):
    a, cash = pair
    e = equity(a, cash)
    return e["npv"] > 0 and e["min_dscr"] >= P["coverage"] and e["later_calls"] < 1e-6


def options(r, tender):
    weight = tender["bid_weight"] if tender else 0
    matched = priced(r, weight)
    high = P["rates"][-1]

    def run(label, load, fee=0, rate=high):
        return evaluate(
            matched,
            case="bid",
            rents=False,
            scenario=label,
            rate=rate,
            load=load,
            availability=fee,
        )

    demand = 0.75
    fee = 0
    first = run(PRIMARY, demand)
    if not passes(first):
        strong = P.get("strong_demand")
        if passes(run(PRIMARY, strong)):
            demand = strong
        else:
            # Price a constant service payment from opening, conditional on performance.
            a, cash = first
            e = equity(a, cash)
            pv = sum((1 + P["hurdle"]) ** -t for t in range(a["build"] + 1, YEARS + 1))
            gap = max(
                P["coverage"] * x["debt_service"] - x["available"]
                for x in cash
                if x["debt_service"]
            )
            fee = ceil(max(gap, -e["npv"] / pv))  # round up to whole USD millions
    primary = run(PRIMARY, demand, fee)
    if not passes(primary):
        raise ValueError(r["name"] + " requires a revised concession")
    a, cash = primary
    # With a fixed fare and timetable, fare income scales linearly with paid journeys.
    revenue_pv = sum(row["fares"] / (1 + P["hurdle"]) ** row["year"] for row in cash)
    fraction = max(
        1 - equity(a, cash)["npv"] / revenue_pv,
        max(
            1 + (P["coverage"] * row["debt_service"] - row["available"]) / row["fares"]
            for row in cash
            if row["debt_service"]
        ),
    )
    a["investor_minimum_daily"] = ceil(
        max(0, fraction) * a["annual_paid_m"] * 1e6 / 365
    )
    yield primary
    # Other construction works overrun. Keep the export contract and debt unchanged.
    overrun = dict(matched["bid"])
    overrun["capital"] += 0.10 * a["installed"]
    yield evaluate(
        dict(matched, bid=overrun),
        case="bid",
        rents=False,
        scenario="matched overrun",
        rate=high,
        load=demand,
        availability=fee,
    )
    for label, load in [("lower", 0.5), ("standard", 0.75), ("full", 1)]:
        yield run("matched " + label, load, fee)
    yield run("fares alone", demand)
    for rate in P["rates"][:-1]:
        yield run("matched " + str(rate), demand, fee, rate)


def summary(a, e, baseline, unassisted):
    return dict(
        network=a["name"],
        basis=(
            "service contract required"
            if a["availability"]
            else "strong demand required" if a["load"] > 0.75 else "fare funded"
        ),
        minimum_paid_daily=a["investor_minimum_daily"],
        demand_fraction=a["load"],
        paid_daily=a["annual_paid_m"] * 1e6 / 365,
        installed_usd_m=a["installed"],
        price_reduction=1 - a["installed"] / baseline["installed"],
        annual_fares_usd_m=a["fares"],
        annual_service_fee_usd_m=a["availability"],
        fee_years=YEARS - a["build"],
        annual_surplus_usd_m=a["steady_cash_per_trip"] * a["annual_paid_m"],
        fares_only_npv_usd_m=unassisted["npv"],
        **{k: v for k, v in e.items() if k not in ("network", "flows")}
    )
