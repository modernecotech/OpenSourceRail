"""Compare independently financed first contracts on the Baghdad concession.

FAY's December opinion refers to the earlier three-line release. Keep its
historical sensitivity separate from all new prices, walks and timetables.
Amounts in USD millions at the dates of payment unless otherwise labelled.
"""

from math import ceil, fsum, isclose, isfinite

from engineering.station_rail.common import identity
from . import (
    depot_window,
    factory,
    factory_comparison,
    feeder_finance,
    feeder_inputs,
    feeders,
    journeys,
    parallel,
    raises,
    reserve_funding,
    reserve_orders,
    reserve_system as rs,
    stage_access,
    stage_orders,
)
from .first_cash import F, OPEN

POLICY = raises.RULES["founders"]
LISTING = raises.RULES["listing"]
JOURNEY = raises.RULES["journey"]
DEFER = raises.RULES["vision"]["defer"]
OFFER = "Order1"
PAIR = "TwoLines"
TRIO = "ThreeLines"
EQUIPPED = "Ready"


def smaller(layouts, key, *, factory_for=None):
    """Price a complete concession, including its own depot moves and bus duties."""
    g = layouts[key]
    parent = stage_orders.smaller_order(key)
    if (
        g["name"] != key
        or g["revision"]["candidate"] != parent["candidate"]
        or g["sites"].keys()
        != stage_access.layout(parent["codes"])["net"]["stations"].keys()
    ):
        raise ValueError("Wrong feeder layout for the comparison")
    (order,) = reserve_orders.concurrent(
        [parent], rs.PREFERRED, comparison=key, factory_for=factory_for
    )
    service = dict(g, revision=dict(g["revision"], assembly=order["assembly"]))
    sample = feeders.plan(service, "Single", "Return")

    def run(priced, **terms):
        (total,) = feeder_finance.phased(
            priced, {key: service}, [sample], comparison=key, **terms
        )
        return total

    row, cash = run([order])
    _, down = run(
        reserve_funding.weak_sun([order]), locked=[row["bank"]], volume=raises.STRESS
    )
    stress = {"finance-tests": []}
    reserve_funding.record_case(stress, down, key, "standalone", "both")
    return order, row, cash, stress["finance-tests"][0]


def share_sale(plan):
    """Seller's cash thresholds, with no assumed price, resale or dilution.

    Calls at the start of the year. Dividends and any sale at the end.
    The buyer would receive subsequent payments on the shares transferred.
    Do not put a shareholder transfer into the company's receipts.
    """
    year, share, part = (LISTING[k] for k in ("example_year", "stake", "partial"))
    (loan,) = plan["facilities"]
    annual = plan["annual"]
    if not (
        type(year) is int
        and loan["opening"] / raises.Q < year < len(annual)
        and 0 < share <= 1
        and 0 < part < 1
        and all(
            row["year"] == i
            and min(row["equity"], row["paid_out"]) >= 0
            and isfinite(row["equity"] + row["paid_out"])
            for i, row in enumerate(annual, 1)
        )
        and all(row["equity"] == 0 for row in annual[year:])
        and isclose(fsum(x["equity"] for x in annual[:year]), loan["equity"])
    ):
        raise ValueError(
            "Set the sale illustration after opening and all calls, before handback"
        )
    paid = dividends = balance = 0.0
    for row in annual[:year]:
        called, received = row["equity"] * share, row["paid_out"] * share
        paid += called
        dividends += received
        balance = (balance + called) * (1 + raises.HURDLE) - received

    def terms(sold):
        return dict(
            sold=share * sold,
            retained=share * (1 - sold),
            recovery_m=max(0.0, (paid - dividends) * sold),
            hurdle_m=max(0.0, balance * sold),
        )

    return dict(
        year=year,
        initial_stake=share,
        paid_m=paid,
        dividends_m=dividends,
        hurdle=raises.HURDLE,
        partial=terms(part),
        full=terms(1),
        price_assumed=False,
        sale_in_cashflow=False,
        admission_confirmed=False,
    )


def tolerance(fares, journeys_m, opex_m, renewal_m, service_m):
    """Change net fare only. The inverse test is required trips at fixed costs."""
    if not (
        fares
        and all(
            isfinite(x) and x > 0
            for x in (*fares, journeys_m, opex_m, renewal_m, service_m)
        )
    ):
        raise ValueError(
            "Need positive receipts, costs and payments in the same passenger year"
        )
    fixed = opex_m + renewal_m
    target = fixed + raises.MIN_COVER * service_m
    required = target / journeys_m
    values = []
    for fare in fares:
        revenue = fare * journeys_m
        cover = (revenue - fixed) / service_m
        values.append(
            dict(
                net_usd=fare,
                revenue_m=revenue,
                cfads_m=revenue - fixed,
                cover=cover,
                meets=cover >= raises.MIN_COVER,
                required_trips_m=target / fare,
                change_needed=target / revenue - 1,
                revenue_gap_m=target - revenue,
            )
        )
    return dict(
        journeys_m=journeys_m,
        opex_m=opex_m,
        renewals_m=renewal_m,
        debt_service_m=service_m,
        target_cover=raises.MIN_COVER,
        target_revenue_m=target,
        required_fare=required,
        minimum_cent_fare=ceil(required * 100) / 100,
        fares=values,
    )


def sensitivity(plan):
    t = plan["terms"]
    (f,) = plan["facilities"]
    y = plan["annual"][f["opening"] // raises.Q]
    ticket = t["ticket"]
    fares = POLICY["fares"]
    spending = OPEN["benefits"]
    if not (
        y["year"] == 5
        and fares[0] == ticket
        and isclose(y["trips_m"] * ticket, y["receipts"])
        and isclose(y["cfads"], y["receipts"] - y["operating"] - y["provision"])
    ):
        raise ValueError("Use the first full passenger year and the collected fare")

    def test(prices):
        return tolerance(
            prices, y["trips_m"], y["operating"], y["provision"], y["service"]
        )

    case = test(fares)
    converted = ticket * F["conversion_stress"]
    fx = test([converted])["fares"][0]
    commute = ticket * 2 * spending["commute_days"]
    if not isclose(case["fares"][0]["cover"], y["cover"]):
        raise ValueError("Year-five cover mismatch")
    return dict(
        year=y["year"],
        fixed=case,
        settlement=dict(**fx, share=F["conversion_stress"], fixed_iqd=True),
        example=dict(
            iqd_per_usd=factory.FX,
            one_trip_iqd=ticket * factory.FX,
            workdays=spending["commute_days"],
            monthly_usd=commute,
            monthly_iqd=commute * factory.FX,
            pair_iqd=commute * 2 * factory.FX,
            share_person=commute * factory.FX / spending["spending_person_month_iqd"],
            share_household=commute
            * 2
            * factory.FX
            / spending["spending_household_month_iqd"],
        ),
        historical=tolerance(
            fares,
            POLICY["reference_fares_m"] / ticket,
            POLICY["reference_opex_m"],
            POLICY["reference_renewal_m"],
            POLICY["reference_debt_service_m"],
        ),
    )


def describe(order, sample, cash, both):
    """Tie each route, industrial configuration and subscription to the same bill."""
    (f,) = cash["facilities"]
    p = order["programme_bid"]
    a = p["depot_access"]
    t = cash["terms"]
    rates = order["rates"][factory.BASIS]
    paid = t["daily"]
    calls = [x["equity"] for x in cash["annual"] if x["equity"] > 1e-8]
    years = f["opening"] // raises.Q
    if not (
        f["parent_assembly"] == order["assembly"]
        and f["order"] == order["reserve_id"]
        and f["reserve_evaluation"] == order["reserve_evaluation"]
        and f["sites"] == sample["sites"] == order["sites"]
        and t["interval"] == order["interval"] == raises.PEAK
        and p["completion"] == 3 * f["opening"]
        and {x["line"] for x in p["routes"]} == set(order["codes"])
        and isclose(f["installed"], rates["installed"])
        and isclose(t["equity"], fsum(calls))
        and isclose(t["equity"] + f["bank"] + f["buyer"], f["total"])
        and isclose(order["boarding"]["paid"] + sample["new_paid"], paid)
        and isclose(
            cash["annual"][years]["operating"], rates["opex"] + sample["bus_cost_m"]
        )
        and isclose(f["stress_cover"], both["cover"])
        and isclose(f["buyer"], both["buyer_m"])
        and f["bank"] == both["local_m"]
    ):
        raise ValueError("Unmatched scope, duties or loan sizing")
    key = dict(
        candidate=order["candidate"],
        assembly=order["assembly"],
        physical=order["reserve_id"],
        delivery=order["reserve_evaluation"],
        finance=f["finance_evaluation"],
    )
    equity = t["equity"]
    return dict(
        ids=key,
        codes=order["codes"],
        km=order["km"],
        sites=order["sites"],
        crossings=order["transfers"],
        places=order["places"],
        near=order["near"],
        walk=order["reached"],
        depots=order["depots"],
        yards=[r["id"] for r in a["sites"]],
        depot_m2=a["land_m2"],
        fleet=order["fleet"],
        cars=order["cars"],
        active=order["delivery"]["supply"]["active_fleet"],
        bays=order["bays"],
        first_month=p["fare_month"],
        last_month=p["latest_month"],
        months={x["line"]: x["earn_month"] for x in p["routes"]},
        survey_bays=p["held"],
        paid_daily=paid,
        paid_walking=order["boarding"]["paid"],
        paid_feeders=sample["new_paid"],
        bus_sites=sample["active_sites"],
        feeder_annual_m=sample["bus_cost_m"],
        installed_m=f["installed"],
        export_m=f["contract"],
        loan_m=f["buyer"],
        bank_m=f["bank"],
        first_call_m=f["first_year_cash"],
        equity_m=equity,
        funding_m=f["total"],
        calls_m=calls,
        first_service_year=years + 1,
        early_net_m=fsum(x["cfads"] for x in cash["annual"][:years]),
        coverage=t["coverage"],
        annual_joint=both["cover"],
        first_half_joint=both["first_six_months_cover"],
        quarter_gap_m=both["second_payment_gap_m"],
        equity_irr=t["irr"],
        equity_npv_m=t["npv"],
        downside_irr=both["irr"],
        paid_per_million=paid / f["total"],
        paid_per_equity_million=paid / equity,
        temporary_cash_m=t["temporary_shortfall"],
        debt_reserve_m=f["debt_reserve"],
        finance_screen=t["screen"],
        train_paths_proved=a["train_path_proved"],
        land_secured=a["land_secured"],
        physical_acceptance=a["physical_acceptance"],
    )


def service_access(orders, comparison):
    """A common peak and street network for all four geographic scopes."""
    policy = JOURNEY
    settings = {k: policy[k] for k in ("station_access_s", "transfer_walk_s")}
    walks = journeys.load()
    checked = journeys.stage_walks()

    def assess(speed):
        return journeys.assess(
            stage_access.study("Baghdad"),
            orders,
            walks,
            reviews=checked,
            walk_m_s=speed,
            **settings
        )

    base = assess(policy["walk_m_s"])
    slow = assess(policy["slow_m_s"])
    for key, (service, *_) in comparison.items():
        check = base["cases"]["three" if key == TRIO else "two"]
        delivery = service["delivery"]["supply"]
        if service["candidate"] != check["candidate"] or any(
            base["sources"]["dwells_s"][line] != delivery["lines"][line]["dwell_s"]
            or delivery["frequencies"][line][0] * service["interval"] != 3600
            for line in check["codes"]
        ):
            raise ValueError("Recalculate the journey times on the smaller timetable")
    return dict(
        peak=base,
        slower=dict(
            walk_m_s=policy["slow_m_s"],
            evaluation_id=slow["evaluation_id"],
            from_markers={
                k: v["within"] for k, v in slow["cases"]["phase1"]["origins"].items()
            },
            trips_min={k: v["minutes"] for k, v in slow["examples"].items()},
        ),
        road_comparator_min=policy["comparison_minutes"],
        road_observed=False,
    )


def review(primary, lead):
    """Compare independent commitments. No income or cost transfers between bids."""
    layouts = {x["name"]: x for x in feeder_inputs.load_smaller()}
    triple = smaller(layouts, TRIO)
    pair = smaller(layouts, PAIR)
    ready = smaller(layouts, PAIR, factory_for=triple[0]["fleet"])
    comparison = {PAIR: pair, EQUIPPED: ready, TRIO: triple}
    order = primary["pair"][0]
    (downside,) = [
        x
        for x in primary["tables"]["finance-tests"]
        if x["structure"] == "proposed"
        and x["network"] == OFFER
        and x["test"] == "both"
    ]
    cash = primary["alone"]
    all_cases = {**comparison, OFFER: (order, lead, cash, downside)}
    options = {label: describe(*args) for label, args in all_cases.items()}
    two, fast, three, four = (options[k] for k in (PAIR, EQUIPPED, TRIO, OFFER))
    if not (
        two["codes"] == fast["codes"]
        and set(three["codes"]) - {DEFER} == set(fast["codes"])
        and fast["fleet"] == two["fleet"]
        and fast["bays"] == three["bays"]
        and fast["paid_daily"] == two["paid_daily"]
        and fast["ids"]["physical"] != two["ids"]["physical"]
        and fast["yards"] == three["yards"]
        and set(fast["codes"]) < set(four["codes"])
    ):
        raise ValueError(
            "Hold the two lines fixed and test the cost of retaining the larger factory"
        )
    records = {}
    for key, (physical, row, account, joint) in comparison.items():
        # Retain independent subscriptions and payments without duplicating the
        # national book's full account or its corridor geometry.
        records[key] = dict(
            cash=[
                {
                    k: x[k]
                    for k in (
                        "year",
                        "equity",
                        "receipts",
                        "operating",
                        "provision",
                        "cfads",
                        "service",
                        "paid_out",
                        "cover",
                        "net",
                    )
                }
                for x in account["annual"]
            ],
            opening=[
                {
                    k: x[k]
                    for k in (
                        "q",
                        "equity",
                        "works",
                        "buyer_draw",
                        "bank_draw",
                        "cfads",
                        "service",
                        "paid_out",
                        "end_cash",
                    )
                }
                for x in account["quarterly"][
                    : account["facilities"][0]["opening"] + raises.Q
                ]
            ],
            loans=account["facilities"][0],
            joint=joint,
            build=physical["rates"][factory.BASIS]["build"],
            yard_access=physical["programme_bid"]["depot_access"],
            peak_line=row["busiest"],
            peak_load=row["peak"],
            unserved_sites=row["sites"] - row["active_sites"],
        )
    result = dict(
        proposal=OFFER,
        manufacturing=factory_comparison.account(
            {k: q[0] for k, q in all_cases.items()}
        ),
        journeys=service_access(primary["pair"], comparison),
        land=parallel.site_review(order),
        overnight=dict(
            assumptions=depot_window.NIGHT,
            bids={
                key: depot_window.check(physical)
                for key, physical in {
                    **{k: case[0] for k, case in all_cases.items()},
                    "Order2": primary["pair"][1],
                }.items()
            },
        ),
        deferred_ring=DEFER,
        alternatives=options,
        evidence=records,
        defer=dict(
            paid_lost=three["paid_daily"] - fast["paid_daily"],
            funding_saved_m=three["funding_m"] - fast["funding_m"],
            equity_saved_m=three["equity_m"] - fast["equity_m"],
            installed_saved_m=three["installed_m"] - fast["installed_m"],
            factory_increment_m=fast["installed_m"] - two["installed_m"],
            months_saved=two["first_month"] - fast["first_month"],
        ),
        share_sale=share_sale(cash),
        fare_review=sensitivity(cash),
        delayed_draw=delayed_draw(cash),
        response=demand_response(primary),
        financing_committed=False,
        award_authorised=False,
    )
    result["comparison_id"] = identity(result)
    return result


def delayed_draw(plan):
    """Lag every reimbursement one full quarter, after the next payment.

    Keep the underlying debt schedule fixed. Costs below are a separate
    short-term facility on the same illustrative local bank terms. Ring-fence
    operating cash, debt reserves and renewed equity for the following year.
    """
    (f,) = plan["facilities"]
    series = plan["quarterly"]
    if f["start"] or f["bridge_limit"] or len(series) != raises.END:
        raise ValueError("Use the original unbridged first facility")
    paid = 0.0
    previous = 0.0
    gaps = []
    for row in series[: f["opening"] + 1]:
        claim = row["buyer_draw"] + row["bank_draw"]
        closing = max(0.0, claim - row["end_cash"])
        if not isclose(closing, row["before_reimbursement"], abs_tol=1e-7):
            raise ValueError("Do not use operating cash against supplier invoices")
        high = max(0.0, claim + previous - row["end_cash"])
        gaps.append(
            dict(
                q=row["q"],
                claim_m=claim,
                late_m=previous,
                net_peak_m=high,
                opening_debt_m=paid,
                carry_m=closing,
            )
        )
        previous, paid = claim, closing
    if (
        previous
        or paid
        or not isclose(
            max(x["carry_m"] for x in gaps), plan["terms"]["temporary_shortfall"]
        )
    ):
        raise ValueError("Missing or double-counted quarterly reimbursement")
    worst = max(gaps, key=lambda x: x["net_peak_m"])
    limit = worst["net_peak_m"]
    # Same-day overlap consumes capacity but no full quarter of interest.
    rate, standby = f["bank_rate"], raises.M["standby_rate"]
    fee = limit * raises.P["fee"]
    costs = [0.0] * raises.YEARS
    costs[0] = fee
    for x in gaps:
        x["interest_m"] = x["opening_debt_m"] * rate / raises.Q
        x["undrawn_m"] = (limit - x["opening_debt_m"]) * standby / raises.Q
        costs[(x["q"] - 1) // raises.Q] += x["interest_m"] + x["undrawn_m"]
    # Add these charges to subscriptions at the start of the relevant year.
    # Returns use the same dated distributions. No new operating revenue.
    flow = [dict(x) for x in series]
    for i, cost in enumerate(costs):
        flow[raises.Q * i]["start_investor"] += cost
    shareholders = raises.investors(flow, pooled=True)["all"]
    if not isclose(shareholders["paid"], plan["terms"]["equity"] + fsum(costs)):
        raise ValueError("Delayed draws changed the investment principal")
    return dict(
        peak_q=worst["q"],
        limit_m=limit,
        first_year_m=costs[0],
        cost_m=fsum(costs),
        extra_equity_calls_m=costs[: ceil(len(gaps) / raises.Q)],
        equity_m=shareholders["paid"],
        equity_irr=shareholders["irr"],
        fee_m=fee,
        annual_rate=rate,
        standby_rate=standby,
        quarters=gaps,
        committed=False,
    )


def demand_response(primary):
    """A fare response trial under the existing uncalibrated Iraq elasticity.

    Only walking demand reacts. Hold feeder additions and vehicle duties
    fixed until street catchments and per-duty capacity have been checked.
    """
    order = primary["pair"][0]
    y = primary["alone"]["annual"][4]
    lines = {
        x["line"]: x
        for x in primary["tables"]["lines"]
        if x["network"] == OFFER and x["configuration"] == rs.PREFERRED
    }
    if set(lines) != set(order["codes"]):
        raise ValueError("Rebuild paid line loads before testing response")
    walks = order["boarding"]["paid"]
    added = primary["alone"]["terms"]["daily"] - walks
    elasticity = raises.P["commercial"]["elasticity"]
    results = []
    for price in POLICY["fares"]:
        factor = (price / raises.TICKET) ** elasticity
        total = walks * factor + added
        trips_m = y["trips_m"] * total / (walks + added)
        cover = (trips_m * price - y["operating"] - y["provision"]) / y["service"]
        loads = {
            r["line"]: (r["peak"] * (factor - 1) + lines[r["line"]]["initial_peak"])
            / r["usable"]
            for r in order["boarding"]["lines"]
        }
        busiest = max(loads, key=loads.get)
        results.append(
            dict(
                ticket=price,
                walk_factor=factor,
                annual_trips_m=trips_m,
                demand_daily=total,
                cover=cover,
                peak_line=busiest,
                mature_load=loads[busiest],
                fits_peak=loads[busiest] <= 1,
            )
        )
    if not isclose(y["cover"], results[0]["cover"]):
        raise ValueError("Starting demand differs from the subscription plan")
    return dict(elasticity=elasticity, calibrated=False, trials=results)
