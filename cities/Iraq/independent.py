"""Independent project companies. Cash flows in nominal USD millions."""

from math import ceil
from .capital import equity, REQUEST, present
from .finance import lender_charges, evaluate, priced, P, YEARS, fare
from .inputs import BAGHDAD_PEAK, PROFILE, market
from .estate import C
from .feeder_inputs import station_budget
from .automation import roster
from .mobility import D, plan as service_plan, scale_for

INDEX = P["inflation"]
B = P["baghdad"]
M = P["mid_euphrates"]
PRIORITIES = ("Baghdad", "Mid-Euphrates")
R = P["retail"]
PRIMARY = "independent"
DEBT_SHARE = C["debt_share"]
PRICES = C["km_prices"]


def passes(pair):
    a, cash = pair
    e = equity(a, cash)
    return (
        not a.get("frequency_hold")
        and e["npv"] > 0
        and e["min_dscr"] >= P["coverage"]
        and e["later_calls"] < 1e-6
    )


def commercial(
    r,
    label,
    km_rate,
    load=1.0,
    rate=None,
    fee=0,
    leases=True,
    partner=True,
    overrun=0,
    elasticity=None,
    blocks=None,
    operate=True,
    takeup=1,
    mode="lean",
    inflation=INDEX,
    freeze=False,
    debt_share=DEBT_SHARE,
    fixed_ticket=None,
    pay_interest=False,
    minibus_m=None,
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
    counts = (r["sites"], blocks) if operate else (0, 0)
    fitout = sum(n * v for n, v in zip(counts, R["fitout"])) / 1e6
    plan, shop_staff = roster(r, counts, mode)
    a.update(plan)
    a.update(r.get("mobility", {}))
    base = a["installed"] + works + fitout + plan["automation_capex"]
    installed = base * (1 + overrun)
    buyer = a["loan"]
    if not 0 < debt_share <= 1:
        raise ValueError("Invalid private loan share")
    extra = base * debt_share - buyer if partner else 0
    if extra < 0 or not 0 <= blocks <= r["blocks"]:
        raise ValueError("Funding or land outside proposal")
    debt = buyer + extra
    build = a["build"]
    years = REQUEST["partner_years"]
    cost = REQUEST["partner_rate"]
    weights = C["partner_ramp"] + [1] * (years - len(C["partner_ramp"]))
    opening = extra * sum((1 + cost) ** i for i in range(build)) / build
    level = opening / present([0] + weights, cost)
    if pay_interest:
        # A lender that accepts interest-only service during ramp-up but no
        # additional capitalisation must be repaid over the remaining years.
        ramp_years = len(C["partner_ramp"])
        level = opening / present([0] + [1] * (years - ramp_years), cost)
        weights = [opening * cost / level] * ramp_years + [1] * (years - ramp_years)
    # Apply demand response within each service before summing. Long airport
    # journeys can react differently from short local trips at the same km price.
    retained = revenue = distance = stops = 0
    groups = {}
    for market in r["markets"]:
        old = fare(market["stops"])
        new = old + km_rate * market["km"]
        if fixed_ticket is not None:
            if fixed_ticket <= 0 or elasticity != 0 or km_rate:
                raise ValueError("A collected fare test fixes paid traffic and price")
            new = fixed_ticket
        passengers = market["trips"] * (new / old) ** elasticity
        if "group" in market:
            group = market["group"]
            groups[group] = groups.get(group, 0) + passengers
        retained += passengers
        revenue += passengers * new
        distance += passengers * market["km"]
        stops += passengers * market["stops"]
    retention = retained / sum(m["trips"] for m in r["markets"]) if km_rate else 1
    ticket = revenue / retained
    trips = a["annual_paid_m"] * retention
    for group, passengers in groups.items():
        a[group.lower() + "_paid_daily"] = passengers / retained * trips * 1e6 / 365
    if retention > 1 or years > YEARS - build:
        raise ValueError("Check capacity or debt term")
    # One opportunity per paid journey. Street customers exclude rail purchases.
    if operate:
        a["shops"] = a["other"] = 0
    owned = area * R["own_share"] * operate
    orders = [
        trips * R["capture"] * operate,
        counts[1] * R["local_orders_daily"] * 365 / 1e6,
    ]
    units = {}
    for i, kind in enumerate(("station", "street")):
        volume = orders[i] * takeup * leases
        sales = volume * R["basket"][i]
        goods = sales * R["goods_fraction"][i]
        variable = goods + sales * R["waste_and_payments"]
        staff = shop_staff[i]
        payroll = staff * R["loaded_pay"] / 1e6
        equipment = counts[i] * R["equipment_lease"][i] / 1e6
        overhead = counts[i] * R["other_overhead"][i] / 1e6
        fixed = payroll + equipment + overhead
        # Keep opening inventory funded even in a failed sales trial.
        stock = (
            orders[i] * R["basket"][i] * R["goods_fraction"][i] * R["stock_days"] / 365
        )
        units[kind] = dict(
            orders_m=volume,
            sales=sales,
            goods=goods,
            variable=variable,
            staff=staff,
            payroll=payroll,
            equipment=equipment,
            overhead=overhead,
            fixed=fixed,
            net=sales - variable - fixed,
            stock=stock,
        )
        a.update({kind + "_" + k: v for k, v in units[kind].items()})

    def total(k):
        return sum(u[k] for u in units.values())

    margin = total("sales") - total("variable")
    occupied = (area - owned) * P["occupancy"] * leases
    retail = occupied * C["retail_share"] * C["retail_net_m2"] / 1e6
    services = occupied * (1 - C["retail_share"]) * C["services_net_m2"] / 1e6
    income = a["ads"] + a["shops"] + a["other"] + retail + services + margin
    upkeep = area * C["owner_upkeep_m2"] / 1e6
    # Broader access is already assumed in the metropolitan investment cases.
    # Budget an operator at every station without selling the same tickets twice.
    # Walk and first-line controls opt in explicitly for each service tested.
    if minibus_m is None:
        minibus_m = station_budget(r["sites"]) if "mobility" in r else 0
    if not 0 <= minibus_m < float("inf"):
        raise ValueError("Invalid minibus operating budget")
    opex = a["opex"] + upkeep + total("fixed") + plan["rail_change"] + minibus_m
    # The base works and sourcing already provide for expiry. Include
    # automation, shop installations, other site works and any uplift once.
    cash[-1]["renewal_or_exit"] += P["handback_share"] * (installed - a["installed"])
    charges = lender_charges(buyer, extra, build)
    deposit = a["contract"] - buyer
    # The full-debt trial can only reimburse the buyer at later draws.
    # Keep the arithmetic for review and hold the unfunded deposit.
    deposit_shortfall = max(0, deposit - (installed - debt))
    # Fund every indexed replacement by its due date without assuming
    # interest on the sinking fund. Contributions rise with costs.
    spent = weights_sum = reserve = 0
    for x in cash:
        t = x["year"] - build
        index = (1 + inflation) ** max(0, t - 1)
        x.update(cost_index=index, fare_index=1 if freeze else index)
        automation = P["automation"]
        if 0 < t < YEARS - build and t % automation["renewal_years"] == 0:
            x["renewal_or_exit"] += (
                plan["automation_capex"] * automation["renewal_share"]
            )
        x["renewal_or_exit"] *= index
        if t > 0:
            spent += x["renewal_or_exit"]
            weights_sum += index
            reserve = max(reserve, spent / weights_sum)
    balance = fund = 0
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
        # The annual invoice ledger includes signing charges within year 1.
        # The dated shareholder schedule prepays them in full at closing.
        x["fees"] = (charges["arrangement"] + charges["premium"]) * (x["year"] == 1)
        if t <= 0:
            x["fees"] += charges["standby"][x["year"] - 1]
        x["paid_m"] *= retention
        index = x["cost_index"]
        x["reserve"] = reserve * index if t > 0 else 0
        fund += x["reserve"] - x["renewal_or_exit"]
        if fund < -1e-6:
            raise ValueError("Unfunded renewal")
        x["release"] = fund if x["year"] == YEARS else 0
        x["fund"] = fund - x["release"]
        x["fares"] = ticket * x["paid_m"] * x["fare_index"]
        ramp = x["paid_m"] / trips
        x.update(
            shop_sales=total("sales") * ramp * index,
            shop_variable=total("variable") * ramp * index,
            shop_fixed=total("fixed") * index if t > 0 else 0,
            property_income=(income - margin) * ramp * index,
        )
        x["commercial"] = income * ramp * index
        x["opex"] = opex * index if t > 0 else 0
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
    hurdle = ticket - npv / present(
        [0] + [x["paid_m"] * x["fare_index"] for x in cash], P["hurdle"]
    )
    # A lost passenger removes an indexed fare and expected shop margin.
    margin_per_trip = (a["station_sales"] - a["station_variable"]) / trips
    linked = [
        x["fares"] + x["paid_m"] * margin_per_trip * x["cost_index"] for x in cash
    ]
    pv_linked = present([0] + linked, P["hurdle"])
    coverage_ratio = max(
        1 + (P["coverage"] * x["debt_service"] - x["available"]) / amount
        for x, amount in zip(cash, linked)
        if x["debt_service"]
    )
    needed = max(0, 1 - npv / pv_linked, coverage_ratio)
    a.update(
        cost_inflation=inflation,
        fare_inflation=0 if freeze else inflation,
        reserve=reserve,
        loan=debt,
        buyer_loan=buyer,
        partner=extra,
        opening_debt=a["opening_debt"] + opening,
        partner_opening=opening,
        installed=installed,
        construction_equity=installed - debt + charges["total"],
        buyer_deposit=deposit,
        deposit_shortfall=deposit_shortfall,
        signing_charges=charges["arrangement"] + charges["premium"],
        credit_premium=charges["premium"],
        standby_fees=sum(charges["standby"]),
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
        fitout=fitout,
        owned_m2=owned,
        station_m2=counts[0] * R["station_m2"],
        shop_stock=total("stock"),
        shop_fixed=total("fixed"),
        shop_net=total("net"),
        upkeep=upkeep,
        retail=retail,
        services=services,
        commercial=income,
        opex=opex,
        minibus_m=minibus_m,
        steady_cash_per_trip=(trips * ticket + income + fee - opex - reserve - peak)
        / trips,
        min_dscr=cover,
        equity_npv=npv,
        hurdle_fare=hurdle,
        required_paid_daily=trips * 1e6 / r.get("sales_days", 365) * needed,
        required_profile=load * needed,
        screen=npv >= 0
        and cover >= P["coverage"]
        and deposit_shortfall <= 1e-7
        and not a.get("frequency_hold"),
    )
    e = equity(a, cash)
    a["investor_minimum_daily"] = ceil(
        trips * 1e6 / r.get("sales_days", 365) * max(needed, 1 - e["npv"] / pv_linked)
    )
    return a, cash


def utilisation(spec):
    factors = (1, spec["shoulder"], spec["quiet"])
    if not all(0 < x <= 1 for x in (*factors, spec["reverse"], spec["section"])):
        raise ValueError("Utilisation outside service envelope")
    return dict(
        PROFILE,
        time_profile=[
            dict(row, peak_flow_fraction=f)
            for row, f in zip(PROFILE["time_profile"], factors, strict=True)
        ],
        reverse_direction_peak_fraction=spec["reverse"],
        mean_section_to_peak_section_load_ratio=spec["section"],
    )


def baghdad_market(r, fraction=B["trip_fraction"]):
    """Change turnover, recomputing both stop and distance revenue per journey."""
    if not 0 < fraction <= 1:
        raise ValueError("Invalid trip length")
    profile = dict(utilisation(B), average_trip_fraction_of_line_length=fraction)
    lines = r["service_limits"]
    if len(lines) != r["lines"] or any(line[0] != BAGHDAD_PEAK for line in lines):
        raise ValueError("Review Baghdad service assumptions")
    trial = market([(B["peak"], *line[1:]) for line in lines], profile)
    markets = []
    for line, old in zip(lines, r["markets"], strict=True):
        sample = market([(B["peak"], *line[1:])], profile)
        stops = sample["intervals"] / sample["trips"]
        markets.append(
            dict(
                trips=sample["trips"], stops=stops, km=old["km"] * stops / old["stops"]
            )
        )
    return dict(r, **trial, markets=markets)


def regional_market(r):
    """Use the same utilisation test across the single city and village system."""
    unit = [(1, 1, 18, 365, 1)]
    ratio = market(unit, utilisation(M))["trips"] / market(unit)["trips"]
    if len(r["markets"]) != r["lines"]:
        raise ValueError("Missing through service")
    samples = [dict(m, trips=m["trips"] * ratio) for m in r["markets"]]
    return dict(
        r,
        markets=samples,
        trips=sum(m["trips"] for m in samples),
        intervals=sum(m["trips"] * m["stops"] for m in samples),
    )


def options(r):
    previous = r
    if r["name"] == "Baghdad":
        previous = baghdad_market(r)
    elif r["name"] == "Mid-Euphrates":
        previous = regional_market(r)
    matched = service_plan(r)
    if matched["mobility"]["frequency_hold"]:
        raise ValueError("Redesign required for " + r["name"])
    grid = [commercial(matched, "matched km " + str(rate), rate) for rate in PRICES]

    def returns(pair):
        return equity(*pair)["irr"] or 0

    acceptable = [p for p in grid if passes(p)]
    target = [p for p in acceptable if returns(p) >= C["return_target"]]
    robust = [
        p
        for p in acceptable
        if passes(commercial(matched, "flat check", p[0]["km_rate"], inflation=0))
    ]
    selected = (target or robust or acceptable or grid[-1:])[0]
    rate = selected[0]["km_rate"]
    if r["name"] == "Baghdad" and rate != PRICES[0]:
        raise ValueError("Recalibrate the Baghdad target at the proposed fare")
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
    yield commercial(service_plan(r, concentrated=True), "matched concentrated", rate)
    yield run("matched flat", inflation=0)
    yield run("matched frozen fares", freeze=True)
    yield commercial(
        priced(previous),
        "matched prior bid",
        0.15 if r["name"] == "Baghdad" else 0.05,
        load=0.75,
    )
    yield run("matched ten percent fewer", load=0.90)
    yield run("matched lower leverage", load=0.90, debt_share=C["fallback_debt_share"])
    yield run("matched resilient", load=0.90, debt_share=C["resilience_debt_share"])
    (group,) = r["travel"]
    walk = min(1, group["walk_population"] / (group["population"] * D["reach"]))
    yield commercial(matched, "matched walk", rate, load=walk, minibus_m=0)
    yield run("same demand without minibus cost", minibus_m=0)
    for label, target in zip(
        ("range low", "range high"), D["targets"].get(r["name"], [])
    ):
        scale = matched["mobility"]["market_scale"] * scale_for(matched, rate, target)
        yield commercial(service_plan(r, scale), "matched " + label, rate)
    yield from grid
    yield commercial(matched, "matched private", rate)
    yield commercial(matched, "fares alone", rate, leases=False)
    yield commercial(matched, "matched base", 0)
    yield run("matched lower", load=0.5)
    yield commercial(
        service_plan(r, matched["mobility"]["market_scale"] * D["upside"]),
        "matched strong",
        rate,
    )
    yield run("matched response", elasticity=-1)
    yield run("matched overrun", overrun=0.10)
    yield run("matched no rent", leases=False)
    yield run("matched more staff", mode="more staff")
    yield run("matched previous", mode="previous")
    yield run("matched leases", operate=False)
    yield run("matched half orders", takeup=0.5)
    yield run("matched station", blocks=0)
    yield run("matched half sites", blocks=matched["blocks"] // 2)
    yield run("matched buyer", partner=False)
    if r["name"] == "Baghdad":
        yield run("matched buyer downside", partner=False, load=0.75)
    for interest in P["rates"][:-1]:
        yield run("matched " + str(interest), rate=interest)


def summary(a, e, unassisted, private, walk, alternative, resilient):
    return dict(
        network=a["name"],
        cost_basis=a["cost_basis"],
        opening_population=a["opening_population"],
        buyer_deposit=a["buyer_deposit"],
        signing_charges=a["signing_charges"],
        credit_premium=a["credit_premium"],
        standby_fees=a["standby_fees"],
        rail_share=a["rail_share"],
        fleet=a["fleet"],
        original_fleet=a["original_fleet"],
        max_tph=a["max_tph"],
        extra_stock=a["extra_stock"],
        extra_infrastructure=a["extra_infrastructure"],
        extra_operations=a["extra_operations"],
        annual_train_km=a["annual_train_km"],
        inflation=a["cost_inflation"],
        real_irr=(1 + e["irr"]) / (1 + a["cost_inflation"]) - 1,
        first_service_year=a["first_service_year"],
        automation_usd_m=a["automation_capex"],
        basis="service contract required" if a["availability"] else "private bid",
        km_rate=a["km_rate"],
        average_km=a["trip_km"],
        mean_fare=a["ticket"],
        retention=a["retention"],
        commercial_m2=a["area"],
        annual_commercial_usd_m=a["commercial"] - a["shop_fixed"] - a["upkeep"],
        station_net_usd_m=a["station_net"],
        street_net_usd_m=a["street_net"],
        shop_fitout_usd_m=a["fitout"],
        inventory_usd_m=a["shop_stock"],
        owner_works_usd_m=a["works"],
        minimum_paid_daily=a["investor_minimum_daily"],
        demand_fraction=a["load"] * a["retention"],
        paid_daily=a["annual_paid_m"] * 1e6 / 365,
        installed_usd_m=a["installed"],
        annual_fares_usd_m=a["fares"],
        annual_minibus_usd_m=a["minibus_m"],
        annual_service_fee_usd_m=a["availability"],
        fee_years=YEARS - a["build"],
        annual_surplus_usd_m=a["steady_cash_per_trip"] * a["annual_paid_m"],
        fares_only_npv_usd_m=unassisted["npv"],
        unsupported_irr=private["irr"],
        unsupported_dscr=private["min_dscr"],
        unsupported_npv_usd_m=private["npv"],
        walking_only_dscr=walk["min_dscr"],
        walking_only_irr=walk["irr"],
        lower_leverage_downside_equity_usd_m=alternative["total_equity_calls"],
        lower_leverage_downside_dscr=alternative["min_dscr"],
        resilient_equity_usd_m=resilient["total_equity_calls"],
        resilient_dscr=resilient["min_dscr"],
        resilient_irr=resilient["irr"],
        **{k: v for k, v in e.items() if k not in ("network", "flows")},
    )
