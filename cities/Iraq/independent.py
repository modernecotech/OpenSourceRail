"""Independent project companies. Cash flows in flat USD millions."""

from math import ceil
from .capital import equity, REQUEST, present
from .finance import evaluate, priced, P, YEARS, fare
from .estate import C

PRIMARY = "independent"
DEBT_SHARE = C["debt_share"]
PRICES = C["km_prices"]


def passes(pair):
    a, cash = pair
    e = equity(a, cash)
    return e["npv"] > 0 and e["min_dscr"] >= P["coverage"] and e["later_calls"] < 1e-6


def commercial(
    r,
    label,
    km_rate,
    load=0.75,
    rate=None,
    fee=0,
    leases=True,
    partner=True,
    overrun=0,
    elasticity=None,
    blocks=None,
):
    """Keep buyer debt confined to its eligible package. Size the private loan separately."""
    if rate is None:
        rate = P["rates"][-1]
    if elasticity is None:
        elasticity = C["elasticity"]
    if blocks is None:
        blocks = r["blocks"]
    area = blocks * C["depth_m"] * C["frontage_m"]
    works = area * C["owner_works_m2"] / 1e6
    a, cash = evaluate(
        r,
        case="bid",
        scenario=label,
        rate=rate,
        load=load,
        rents=leases,
        availability=fee,
    )
    base = a["installed"] + works
    installed = base * (1 + overrun)
    buyer = a["loan"]
    extra = base * DEBT_SHARE - buyer if partner else 0
    if extra < 0 or not 0 <= blocks <= r["blocks"]:
        raise ValueError("Funding or land outside proposal")
    debt = buyer + extra
    build = a["build"]
    years = REQUEST["partner_years"]
    cost = REQUEST["partner_rate"]
    weights = C["partner_ramp"] + [1] * (years - len(C["partner_ramp"]))
    opening = extra * sum((1 + cost) ** i for i in range(build)) / build
    level = opening / present([0] + weights, cost)
    # Apply demand response within each service before summing. Long airport
    # journeys can react differently from short local trips at the same km price.
    retained = revenue = distance = stops = 0
    for market in r["markets"]:
        old = fare(market["stops"])
        new = old + km_rate * market["km"]
        passengers = market["trips"] * (new / old) ** elasticity
        retained += passengers
        revenue += passengers * new
        distance += passengers * market["km"]
        stops += passengers * market["stops"]
    retention = retained / sum(m["trips"] for m in r["markets"]) if km_rate else 1
    ticket = revenue / retained
    trips = a["annual_paid_m"] * retention
    if retention > 1 or years > YEARS - build:
        raise ValueError("Check capacity or debt term")
    occupied = area * P["occupancy"] * leases
    retail = occupied * C["retail_share"] * C["retail_net_m2"] / 1e6
    services = occupied * (1 - C["retail_share"]) * C["services_net_m2"] / 1e6
    income = a["ads"] + a["shops"] + a["other"] + retail + services
    upkeep = area * C["owner_upkeep_m2"] / 1e6
    opex = a["opex"] + upkeep
    balance = 0
    for x in cash:
        t = x["year"] - build
        draw = extra / build if t <= 0 else 0
        interest = balance * cost
        service = weights[t - 1] * level if 0 < t <= years else 0
        balance += interest + draw - service
        if balance < -1e-6 or t >= years and abs(balance) > 1e-6:
            raise ValueError("Partner balance")
        x.update(
            partner_draw=draw,
            partner_balance=balance,
            partner_interest=interest,
            partner_service=service,
            buyer_service=x["debt_service"],
            buyer_balance=x["debt_balance"],
            buyer_draw=x["draw"],
        )
        x["draw"] += draw
        x["debt_balance"] += balance
        x["interest"] += interest
        x["debt_service"] += service
        x["capital"] = installed / build if t <= 0 else 0
        x["fees"] = debt * P["fee"] if x["year"] == 1 else 0
        x["paid_m"] *= retention
        x["fares"] = ticket * x["paid_m"]
        x["commercial"] = income * x["paid_m"] / trips
        x["opex"] = opex if t > 0 else 0
        x["available"] = (
            x["fares"] + x["commercial"] + x["service_fee"] - x["reserve"] - x["opex"]
        )
        x["equity_cash"] = (
            x["available"]
            + x["release"]
            + x["draw"]
            - x["fees"]
            - x["debt_service"]
            - x["capital"]
        )
    cover = min(x["available"] / x["debt_service"] for x in cash if x["debt_service"])
    peak = max(x["debt_service"] for x in cash)
    npv = present([0] + [x["equity_cash"] for x in cash], P["hurdle"])
    hurdle = ticket - npv / present([0] + [x["paid_m"] for x in cash], P["hurdle"])
    needed = max(
        hurdle,
        max(
            ticket + (P["coverage"] * x["debt_service"] - x["available"]) / x["paid_m"]
            for x in cash
            if x["debt_service"]
        ),
    )
    a.update(
        loan=debt,
        buyer_loan=buyer,
        partner=extra,
        opening_debt=a["opening_debt"] + opening,
        partner_opening=opening,
        installed=installed,
        construction_equity=installed - debt + debt * P["fee"],
        annual_payment=peak,
        retention=retention,
        trip_km=distance / retained,
        stops=stops / retained,
        km_rate=km_rate,
        elasticity=elasticity,
        ticket=ticket,
        annual_paid_m=trips,
        fares=trips * ticket,
        blocks=blocks,
        area=area,
        works=works,
        upkeep=upkeep,
        retail=retail,
        services=services,
        commercial=income,
        opex=opex,
        steady_cash_per_trip=(
            trips * ticket + income + fee - opex - a["reserve"] - peak
        )
        / trips,
        min_dscr=cover,
        equity_npv=npv,
        hurdle_fare=hurdle,
        required_paid_daily=trips * 1e6 / 365 * needed / ticket,
        required_profile=load * needed / ticket,
        screen=npv >= 0 and cover >= P["coverage"],
    )
    e = equity(a, cash)
    a["investor_minimum_daily"] = ceil(
        max(
            0,
            a["required_paid_daily"],
            trips
            * 1e6
            / 365
            * (1 - e["npv"] / present([0] + [x["fares"] for x in cash], P["hurdle"])),
        )
    )
    return a, cash


def options(r, tender):
    matched = priced(r, tender["bid_weight"] if tender else 0)
    grid = [commercial(matched, "matched km " + str(rate), rate) for rate in PRICES]

    def returns(pair):
        return equity(*pair)["irr"] or 0

    acceptable = [p for p in grid if passes(p)]
    target = [p for p in acceptable if returns(p) >= C["return_target"]]
    selected = (target or acceptable or grid[-1:])[0]
    rate = selected[0]["km_rate"]
    fee = 0
    if not acceptable:
        a, cash = selected
        pv = sum((1 + P["hurdle"]) ** -t for t in range(a["build"] + 1, YEARS + 1))
        gap = max(
            P["coverage"] * x["debt_service"] - x["available"]
            for x in cash
            if x["debt_service"]
        )
        fee = ceil(max(gap, -equity(a, cash)["npv"] / pv))

    def run(label, **kw):
        return commercial(matched, label, rate, fee=fee, **kw)

    primary = run(PRIMARY)
    if not passes(primary):
        raise ValueError(r["name"])
    yield primary
    yield from grid
    yield commercial(matched, "matched private", rate)
    yield commercial(matched, "fares alone", rate, leases=False)
    yield commercial(matched, "matched base", 0)
    yield commercial(priced(r, 1), "matched central", rate)
    yield run("matched lower", load=0.5)
    yield run("matched strong", load=P.get("strong_demand"))
    yield run("matched response", elasticity=-1)
    yield run("matched overrun", overrun=0.10)
    yield run("matched no rent", leases=False)
    yield run("matched station", blocks=0)
    yield run("matched half sites", blocks=matched["blocks"] // 2)
    yield run("matched buyer", partner=False)
    for interest in P["rates"][:-1]:
        yield run("matched " + str(interest), rate=interest)


def summary(a, e, baseline, unassisted):
    return dict(
        network=a["name"],
        basis="service contract required" if a["availability"] else "private bid",
        km_rate=a["km_rate"],
        average_km=a["trip_km"],
        mean_fare=a["ticket"],
        retention=a["retention"],
        commercial_m2=a["area"],
        annual_commercial_usd_m=a["commercial"],
        owner_works_usd_m=a["works"],
        minimum_paid_daily=a["investor_minimum_daily"],
        demand_fraction=a["load"] * a["retention"],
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
