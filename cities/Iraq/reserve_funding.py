"""Financing boundaries and site operations for the reserve cases."""

from copy import deepcopy
from math import floor, fsum, isclose

from engineering import operating_reserves as reserve
from . import (
    energy,
    factory,
    feeder_finance,
    feeders,
    installation,
    local_cost,
    raises,
    reserve_orders as orders,
)
from . import reserve_system as rs
from .feeder_inputs import ORDERS
from .finance import P
from .funding import ASSUMPTIONS
from .inputs import export_lines
from .capital import irr, present

TARIFF = local_cost.TARIFF[factory.SHARED_RATE]["delivered_usd_per_kwh"]
M = 1e6
LOCAL_COST_CEILING = ASSUMPTIONS["ukef"]["local_cost_ceiling"]


def export_request(order, case, downside):
    """Reconcile the Stage 1 export enquiry and compare debt service on unchanged works.

    The whole-railway calculation replaces both lenders. It only checks the first
    repayment year. It supplies no proceeds, cheaper terms or eligibility to the bid.
    """
    (f,) = case["facilities"]
    bill = order["rates"][factory.BASIS]["build"]
    items = list(
        export_lines(dict(direct_scope_usd_m=bill, design_usd_m=bill["design"]))
    )
    content = fsum(x["included"] for x in items)
    uplift = bill["uk_premium"]
    if not (
        isclose(fsum(bill.values()), f["installed"])
        and isclose(content * P["uk_share"] * P["uk_uplift"], uplift)
        and isclose(content + uplift, f["contract"])
        and isclose(f["contract"] + f["local"], f["installed"])
        and isclose(f["contract"] * P["loan_share"], f["buyer"])
        and isclose(f["buyer"] + f["deposit"], f["contract"])
        and isclose(f["uk"], f["contract"] * P["uk_share"])
    ):
        raise ValueError("Stage 1 purchase schedule and proposed export loan differ")
    first = f["opening"] // raises.Q
    actual = case["annual"][first]
    if not (
        f["opening"] == first * raises.Q == int(downside["opening_quarter"])
        and isclose(actual["service"], float(downside["first_year_service_m"]))
    ):
        raise ValueError("Compare the same first year and repayment schedule")
    local_cap = LOCAL_COST_CEILING
    if not 0 <= local_cap <= 0.50:
        raise ValueError("Local cost support exceeds the Category II limit")
    principal = P["loan_share"] * f["installed"]
    payments = raises.service(dict(f, buyer=principal), 0, f["bank_rate"])
    service = raises.annual(payments, "service")[first]
    return dict(
        items=items,
        uplift=uplift,
        local_cap=local_cap,
        local_limit=min(f["local"], local_cap * f["contract"]),
        principal=principal,
        service=service,
        required=raises.MIN_COVER * service,
        available=actual["cfads"],
        downside=float(downside["first_year_cfads_m"]),
    )


def fixed(ledger):
    return [x["bank"] for x, _ in ledger]


def fit_loans(pair, layouts, samples, ledgers):
    """Largest local loan to a whole USD million inside each low-sun opening cap.

    Keep the export enquiry, fares, protections, timetable and anchor intact.
    Reducing bank debt lowers interest but increases other equity needed.
    Check the next integer above the boundary to confirm the result.
    """
    upper = [q["bank"] for q in ledgers[-1][1]["facilities"]]

    def run(values, priced=pair):
        return list(
            feeder_finance.phased(priced, layouts, samples, [values[:1], values])
        )

    worst = weak_sun(pair)
    answer = []
    for i, limit in enumerate(upper):

        def test(loan):
            trial = answer + [loan] + upper[i + 1 :]
            q = run(trial, worst)[i][1]["facilities"][-1]
            return q["total"] <= raises.TARGET

        start = 0
        high = floor(limit)
        if not test(start):
            return None
        while start < high:
            middle = (start + high + 1) // 2
            if test(middle):
                start = middle
            else:
                high = middle - 1
        if not test(start) or start + 1 <= limit and test(start + 1):
            raise ValueError("Check the funding boundary")
        answer.append(start)
    return run(answer)


def independent_loans(pair, layouts, samples, ledger):
    """Loan boundary if each increment must service its own debt in the joint stress.

    Same concession and construction programme. Use incremental cash only as a
    restrictive lending test, with no pooling of stage-one receipts. This does
    not give the extension an entitlement to the shared depot or factory.
    """
    limits = fixed(ledger)[-1]
    cost = weak_sun(pair)
    selected = []
    for i, limit in enumerate(limits):

        def covered(amount):
            trial = selected + [amount] + limits[i + 1 :]
            _, cash = list(
                feeder_finance.phased(
                    cost, layouts, samples, [trial[:1], trial], volume=raises.STRESS
                )
            )[i]
            return cash["facilities"][i]["incremental_cover"] >= raises.MIN_COVER

        left, right = 0, floor(limit)
        if not covered(0):
            return None
        while left < right:
            mid = (left + right + 1) // 2
            if covered(mid):
                left = mid
            else:
                right = mid - 1
        if not covered(left) or left + 1 <= limit and covered(left + 1):
            raise ValueError("Incremental coverage boundary")
        selected.append(left)
    return list(feeder_finance.phased(pair, layouts, samples, [selected[:1], selected]))


def solar_premium(order):
    power = order["delivery"]["supply"]
    return TARIFF * (power["low_sun_grid_gwh"] - power["annual_grid_gwh"])


def weak_sun(pair):
    revised = deepcopy(pair)
    for order in revised:
        rates = order["rates"][factory.BASIS]
        if order.get("sun_loss_priced"):
            raise ValueError("Solar shortfall already charged")
        order["sun_loss_priced"] = True
        extra = solar_premium(order)
        rates["upkeep"]["electricity"] += extra
        rates["opex"] += extra
    return revised


def solar_only(tables, stage):
    """Use the original timetable. No other upgrade, minibus or scope change."""
    original = stage["order"][:2]
    one = original[0]
    old = one["rates"][factory.BASIS]
    power = one["delivery"]["supply"]
    for x in rs.solar_cases(power, one["sites"], one["depots"]):
        pair = [
            orders.stage(z, rs.BASE, pv=(x["pv_factor"], x["hours"])) for z in original
        ]
        terms = raises.programme("energy", count=1, service_orders=pair)
        accounts = pair[0]["rates"][factory.BASIS]
        increment = accounts["installed"] - old["installed"]
        premium = accounts["build"]["uk_premium"] - old["build"]["uk_premium"]
        if not isclose(increment, x["installed_increment_m"] + premium, abs_tol=1e-7):
            raise ValueError("Different generation price scopes")
        financing = terms["terms"]
        stress = raises.programme(
            "weaker demand and sun",
            count=1,
            service_orders=weak_sun(pair),
            volume=raises.STRESS,
            locked=[financing["bank"]],
        )["terms"]
        years = P["years"] - raises.YEARS_BUILD
        rate = local_cost.SYSTEM["discount_rate_real"]
        weights = [(1 + rate) ** -t for t in range(1, years + 1)]
        annuity = fsum(weights)

        def present(cost):
            return (
                fsum(
                    w
                    * fsum(
                        v["amount"]
                        for v in cost["renewals"].values()
                        if not age % v["age"]
                    )
                    for age, w in enumerate(weights, 1)
                )
                + P["handback_share"] * cost["installed"] * weights[-1]
            )

        diff = present(accounts) - present(old)
        gross = increment + diff + annuity * x["upkeep_increment_m"]
        saved = power["annual_grid_gwh"] - x["annual_grid_gwh"]
        degraded = power["low_sun_grid_gwh"] - x["low_sun_grid_gwh"]
        tables["solar"].append(
            dict(
                x,
                sourcing_increment_m=premium,
                installed_with_sourcing_m=increment,
                saving_after_upkeep_m=x["energy_saving_m"] - x["upkeep_increment_m"],
                additional_renewals_pv_m=diff,
                whole_life_increment_m=gross - saved * TARIFF * annuity,
                poor_sun_life_increment_m=gross - degraded * TARIFF * annuity,
                grid_value_break_even_mwh=(
                    1000 * gross / saved / annuity if saved > 1e-6 else None
                ),
                through_opening_m=financing["all_in"],
                cover=financing["coverage"],
                combined_stress_cover=stress["coverage"],
                original_service_clear=financing["screen"],
            )
        )


def test_funding(tables, available, layouts):
    profiles = [feeders.plan(layouts[n], "Single", "Return") for n in ORDERS]
    pair, ledger = available[rs.PREFERRED]
    reduced = fit_loans(pair, layouts, profiles, ledger)
    separate = independent_loans(pair, layouts, profiles, ledger)
    from .parallel import T

    reduced_locks = [
        [floor(v * (1 - T["bank_buffer"])) for v in amount] for amount in fixed(ledger)
    ]
    buffered = list(feeder_finance.phased(pair, layouts, profiles, reduced_locks))
    floor_case = list(feeder_finance.phased(pair, layouts, profiles, [[0], [0, 0]]))
    slow = orders.concurrent(
        raises.orders()[raises.PEAK][:2],
        rs.PREFERRED,
        duration=installation.TERMS["duration_stress"],
    )
    for name, ledgers in (
        ("proposed", ledger),
        ("bank buffer", buffered),
        ("without local debt", floor_case),
        ("within limit", reduced),
        ("incremental cover", separate),
    ):
        if ledgers is None:
            continue
        locks = fixed(ledgers)
        if name == "proposed":
            for trial, case, programme, escalation in (
                (
                    "joint cost delay",
                    weak_sun(slow),
                    "after batch proof",
                    raises.TEST["escalation"],
                ),
                ("no interim fares", pair, "at completion", 0),
                ("after last train", pair, "after batch proof", 0),
                ("previous timing", pair, "former dates", 0),
                ("crew delay", slow, "concurrent", 0),
                ("build inflation", pair, "concurrent", raises.TEST["escalation"]),
            ):
                cash = list(
                    feeder_finance.phased(
                        case,
                        layouts,
                        profiles,
                        locks,
                        programme=programme,
                        escalation=escalation,
                        volume=raises.STRESS if trial == "joint cost delay" else 1.0,
                    )
                )
                for i, (_, p) in enumerate(cash):
                    record_case(
                        tables,
                        p,
                        ORDERS[i],
                        name,
                        trial,
                        original=(
                            ledger[0][1]
                            if not i and trial == "joint cost delay"
                            else None
                        ),
                    )
        for trial, changed, volume in (
            ("central", pair, 1.0),
            ("weak sun", weak_sun(pair), 1.0),
            ("lower demand", pair, raises.STRESS),
            ("both", weak_sun(pair), raises.STRESS),
        ):
            rows = (
                ledgers
                if trial == "central"
                else list(
                    feeder_finance.phased(
                        changed, layouts, profiles, locks, volume=volume
                    )
                )
            )
            for i, (d, p) in enumerate(rows):
                record_case(tables, p, ORDERS[i], name, trial)


def paid_before_delay(original, revised):
    """Isolate timing. Respect amounts already paid at close and month 12.

    Use the same revised annual invoice requirements, amended credit, opening,
    renewals and dividends as the pre-close delay. Carry idle equity forward
    at zero yield. Never refund a payment or call a second time for it.
    """
    if any(
        p["terms"]["stages"] != 1 or p["terms"]["rescue"] > 1e-7
        for p in (original, revised)
    ):
        raise ValueError("Compare one construction order without rescue equity")
    rows = revised["annual"]
    cash = [0.0] * (len(rows) + 1)
    past = original["annual"][:2]
    if len(past) != 2 or any(x["paid_out"] for x in past):
        raise ValueError("Two actual construction calls required")
    balance = 0.0
    calls = []
    for i, x in enumerate(rows):
        need = x["equity"]
        payment = past[i]["equity"] if i < len(past) else max(0, need - balance)
        balance += payment - need
        if balance < -1e-7:
            raise ValueError("The earlier calls would have missed an invoice")
        calls.append(payment)
        cash[i] -= payment
        cash[i + 1] += x["paid_out"]
    if not isclose(fsum(calls), revised["terms"]["equity"]) or abs(balance) > 1e-7:
        raise ValueError("Unreconciled construction equity after a late change")
    return dict(irr=irr(cash), npv=present(cash, raises.HURDLE), calls=calls)


def opening_coverage(rows, opening):
    """Six calendar months after the first opening, even with semiannual debt."""
    half_year = rows[opening : opening + 2]
    if [x["q"] for x in half_year] != [opening + 1, opening + 2]:
        raise ValueError("Need two consecutive quarters after opening")
    debt = raises.total(half_year, "service")
    dates = [x for x in rows[opening:] if x["service"] > 0][:2]
    return dict(
        first_six_months_service_m=debt,
        first_six_months_cover=(
            raises.total(half_year, "cfads") / debt if debt else None
        ),
        # Separate the actual payment events from the calendar period.
        first_payment_quarter=dates[0]["q"] if dates else None,
        second_payment_quarter=dates[1]["q"] if len(dates) == 2 else None,
        second_payment_gap_m=(
            dates[1]["service"] - dates[1]["cfads"] if len(dates) == 2 else None
        ),
        first_payment_surplus_m=(
            dates[0]["cfads"] - dates[0]["service"] if dates else None
        ),
    )


def record_case(tables, p, network, name, trial, *, original=None):
    t = p["terms"]
    f = p["facilities"][-1]
    start = next(x["q"] for x in p["quarterly"] if x["receipts"] > 0)
    early = [x for x in p["quarterly"] if x["q"] <= p["facilities"][0]["opening"]]
    after = paid_before_delay(original, p) if original is not None else {}
    opening = p["facilities"][0]["opening"]
    year = p["annual"][opening // raises.Q]
    tables["finance-tests"].append(
        dict(
            structure=name,
            test=trial,
            network=network,
            paid=t["daily"],
            cover=t["coverage"],
            incremental_cover=f["incremental_cover"],
            irr=t["irr"],
            lead_irr=t["lead_irr"],
            npv_m=t["npv"],
            funding_m=f["total"],
            buyer_m=f["buyer"],
            local_m=f["bank"],
            equity_m=f["equity"],
            partner_m=f["equity"] - f["anchor"],
            first_cash_quarter=start,
            early_gross_m=fsum(x["receipts"] for x in early),
            early_net_m=fsum(x["cfads"] for x in early),
            headroom_m=raises.TARGET - f["total"],
            temporary_cash_m=t["temporary_shortfall"],
            opening_quarter=f["opening"],
            anchor_spent_q=f["first_unfunded"],
            screen=t["screen"],
            incremental_npv_m=t["increment_npv"],
            holders_clear=t["shareholder_hurdle"],
            operating_clear=t["cash_test"],
            annual_downside_cover=f["stress_cover"],
            working_m=f["working"],
            first_year_cfads_m=year["cfads"],
            first_year_service_m=year["service"],
            **opening_coverage(p["quarterly"], opening),
            after_two_calls_irr=after.get("irr"),
            after_two_calls_npv_m=after.get("npv"),
            after_two_calls_m="|".join(
                f"{v:.9f}" for v in after.get("calls", [])[: f["opening"] // 4]
            ),
        )
    )
    if trial == "central":
        tables["quarterly"].extend(
            dict(structure=name, network=network, **v) for v in p["quarterly"]
        )


def trace(power, sites, depots, *, degraded=False):
    """Independent 8,760-hour metered trace for the recommended generation."""
    demand = rs.demand(power, sites, depots)
    production = (
        energy.sun(power["name"])
        * power["pv_mwp"]
        * 1000
        * (energy.SUN["yield_stress"] if degraded else 1)
    )
    usable = power["stationary_mwh"] * 1000 * energy.BAT["stationary_usable_share"]
    ceiling = power["storage_kw"]
    eta = energy.SUN["roundtrip"] ** 0.5
    value = grid = spill = 0.0
    for t, pv in enumerate(production):
        pv = float(pv)
        load = demand[t % 24]
        direct = min(pv, load)
        incoming = min(pv - direct, ceiling, max(0, (usable - value) / eta))
        out = min(load - direct, ceiling, value * eta)
        value = max(0, value + incoming * eta - out / eta)
        unused = max(0, pv - direct - incoming)
        short = max(0, load - direct - out)
        if not isclose(load + incoming + unused, short + pv + out, abs_tol=1e-6):
            raise ValueError("Unbalanced meter")
        grid += short
        spill += unused
        yield dict(
            hour=t,
            day=1 + t // 24,
            local_hour=t % 24,
            load_kwh=load,
            pv_kwh=pv,
            railway_direct_kwh=direct,
            charge_kwh=incoming,
            discharge_kwh=out,
            closing_kwh=value,
            grid_kwh=short,
            residual_kwh=unused,
        )
    expected = power["low_sun_grid_gwh" if degraded else "annual_grid_gwh"]
    if not isclose(grid / M, expected) or (
        not degraded and not isclose(spill / M, power["spill_gwh"])
    ):
        raise ValueError("Annual dispatch differs from the priced energy")


def hourly(tables, order):
    power = order["delivery"]["supply"]
    inputs = (power, order["sites"], order["depots"])
    needs = dict(zip(reserve.PRIORITIES, reserve.TRIALS["secondary_kwh"], strict=True))
    totals = {k: 0.0 for k in needs}
    remaining = gross = 0.0
    for x, y in zip(trace(*inputs), trace(*inputs, degraded=True), strict=True):
        target = (
            power["stationary_mwh"]
            * 1000
            * energy.BAT["stationary_usable_share"]
            * reserve.STRESS["emergency_share"]
        )
        dispatch = reserve.distribute(
            x["residual_kwh"],
            needs,
            rail_shortfall_kwh=x["grid_kwh"],
            reserve_due_kwh=max(0, target - x["closing_kwh"]),
        )
        used = dispatch["supplied_kwh"]
        for k, z in used.items():
            totals[k] += z
        gross += x["residual_kwh"]
        remaining += dispatch["unallocated_kwh"]
        tables["hourly"].append(
            dict(
                **x,
                degraded_pv_kwh=y["pv_kwh"],
                degraded_grid_kwh=y["grid_kwh"],
                degraded_closing_kwh=y["closing_kwh"],
                **{k + "_kwh": z for k, z in used.items()},
                unallocated_kwh=dispatch["unallocated_kwh"],
            )
        )
    if (
        not isclose(gross, fsum(totals.values()) + remaining)
        or totals["authorised_export"]
    ):
        raise ValueError("Secondary users cannot create electricity")
    for k in needs:
        tables["secondary"].append(
            dict(
                use=k,
                request_kw=needs[k],
                delivered_gwh=totals[k] / M,
                share=totals[k] / gross,
                revenue_credited_m=0,
            )
        )
