"""Compare one commercial service at a time, including its renewals and funding."""

from collections import defaultdict
from copy import deepcopy
from math import fsum, isclose

from engineering import operating_reserves as reserve
from engineering.station_rail.common import identity
from . import (
    capital,
    factory,
    feeder_finance,
    feeders,
    first_cash,
    independent,
    installation,
    mobility,
    raises,
    reserve_orders as orders,
    reserve_screen,
    reserve_system as rs,
    reserve_vehicle as vehicle,
)
from .feeder_inputs import OPENINGS, ORDERS, TRIALS
from .finance import P, PROFILE
from .inputs import study

EARLY = TRIALS["opening_headways_s"][0]
M = 1e6


def renewals(annual, start):
    return [
        (t["year"] - start, t["renewal_or_exit"] / t["cost_index"])
        for t in annual
        if t["year"] > start
    ]


def record_field(tables, name, mode, invoice, series):
    key = dict(network=name, configuration=mode)
    campus = series["works"]
    tables["plant-order"].extend(dict(**key, **r) for r in campus["bill"]["items"])
    tables["factory-lanes"].extend(dict(**key, **r) for r in campus["plan"]["lanes"])
    tables["plant-area"].extend(
        dict(**key, block=k, area_m2=v) for k, v in campus["site"]["areas"].items()
    )
    tables["train-works"].append(
        dict(
            **key,
            **{
                k: v
                for bunch in campus.values()
                if isinstance(bunch, dict)
                for k, v in bunch.items()
                if not isinstance(v, (dict, list))
            },
        )
    )

    tables["installation"].extend(
        dict(network=name, configuration=mode, **x) for x in invoice["jobs"]
    )
    return installation.summary(invoice)


def commercial(row, term, tables):
    name = row["name"]
    candidate = study(name)["systems"]["candidate_id"]
    reference = mobility.plan(row)
    profiles = vehicle.movements(name, reference["supply"])

    def compare(mode, config):
        plan = reference if mode == rs.PREFERRED else mobility.plan(row, provision=mode)
        # Identical fares, demand, management and any stated service payment.
        a, cash = independent.commercial(
            plan, "reserve", term["km_rate"], fee=term["availability"]
        )
        e = capital.equity(a, cash)
        if not isclose(a["annual_paid_m"], term["annual_paid_m"]) or (
            mode == rs.PREFERRED
            and not all(
                isclose(a[k], term[k])
                for k in ("installed", "opex", "min_dscr", "ticket")
            )
        ):
            raise ValueError("Reserve screen differs from commercial bid for " + name)
        metrics = dict(
            **record_field(tables, name, mode, plan["installation"], plan["series"]),
            market="concession",
            installed_m=a["installed"],
            operating_m=a["opex"],
            paid=a["annual_paid_m"] * M / 365,
            price=a["ticket"],
            bus_m=a["minibus_m"],
            through_opening_m=e["through_opening"],
            buyer_m=a["buyer_loan"],
            bank_m=a["partner"],
            funding_m=e["through_opening"] + a["loan"],
            cover=a["min_dscr"],
            irr=e["irr"],
            support_m=a["availability"],
            financial_screen=independent.passes((a, cash)),
        )
        lines = {
            x["line"]: dict(
                peak=x["peak"], usable=x["usable"], weight=x["daily"] * m["km"]
            )
            for x, m in zip(plan["service"], plan["markets"], strict=True)
        }
        series, power = plan["series"], plan["supply"]
        key = orders.revision(row["evaluation"], series, power, mode)
        return reserve_screen.screen(
            name,
            mode,
            candidate,
            key,
            series,
            power,
            profiles,
            lines,
            row["sites"],
            metrics,
            renewals(cash, a["build"]),
            a["trip_km"] * a["annual_paid_m"] * M,
            P["years"] - a["build"],
            tables,
        )

    return reserve.evaluate(candidate, compare)


def short(name, case, layout, tables):
    base = first_cash.sized_account(case, EARLY)["supply"]
    profiles = vehicle.movements(name, base, case)
    parent = layout["revision"]["candidate"]
    o = first_cash.O

    def compare(mode, config):
        new = orders.opening(case, EARLY, mode)
        for fare in TRIALS["opening_fares"]:
            sample = feeders.plan(layout, "Single", "Return", fare=fare)
            offer, cash = feeder_finance.opening(
                layout, case, sample, EARLY, revised=new
            )
            tables["opening-fares"].append(dict(configuration=mode, **offer))
            if fare == raises.TICKET:
                chosen = offer, sample
        d, (service, _, loads) = chosen
        a = new["terms"]
        metrics = dict(
            **record_field(tables, name, mode, new["installation"], new["series"]),
            market="opening",
            installed_m=a["installed"],
            operating_m=a["opex"] + d["bus_cost_m"],
            paid=d["paid_total"],
            price=d["rail_fare"],
            bus_m=d["bus_cost_m"],
            through_opening_m=d["through_opening_m"],
            buyer_m=d["buyer_m"],
            bank_m=d["bank_m"],
            funding_m=d["all_in_m"],
            cover=d["cover"],
            irr=d["irr"],
            support_m=0.0,
            financial_screen=d["finance_screen"],
        )
        mix = case["itinerary"]
        changes = mix["change"]
        lines = {}
        for k, share in mix["shares"].items():
            boarding = (
                d["walk_paid"] * share
                + (1 - changes) * loads.get(k, 0)
                + changes * service["new_paid"]
            )
            lines[k] = dict(
                peak=boarding * max(o["peak_fractions"]) / feeders.COLLECT,
                usable=o["places"] * o["usage"] * o["availability"] * 3600 / EARLY,
                weight=boarding
                * case["service"]["rolling_stock_lines"][k]["route_km"]
                * o["boarding_fraction"],
            )
        if not isclose(
            max(x["peak"] / x["usable"] for x in lines.values()), d["peak_ratio"]
        ):
            raise ValueError("Opening transfer mix")
        return reserve_screen.screen(
            name,
            mode,
            parent,
            new["reserve_id"],
            new["series"],
            new["power"],
            profiles,
            lines,
            d["sites"],
            metrics,
            renewals(new["annual"], a["build"]),
            fsum(x["weight"] for x in lines.values()) * feeders.DAYS,
            P["years"] - a["build"],
            tables,
        )

    return reserve.evaluate(parent, compare)


def staged(name, i, available, profiles, additions, tables):
    parent = available[rs.BASE][0][i]["candidate"]

    def compare(mode, config):
        pair, ledger = available[mode]
        order = pair[i]
        sets = order["delivery"]["vehicle"]
        power = order["delivery"]["supply"]
        rates = order["rates"][factory.BASIS]
        profile = order["boarding"]
        d, p = ledger[i]
        t = p["terms"]
        bus = d["bus_cost_m"]
        metrics = dict(
            **record_field(tables, name, mode, order["delivery"]["installation"], sets),
            market="stage",
            installed_m=rates["installed"],
            operating_m=rates["opex"] + bus,
            paid=t["daily"],
            price=t["ticket"],
            bus_m=bus,
            through_opening_m=t["equity"],
            buyer_m=t["buyer"],
            bank_m=t["bank"],
            funding_m=t["all_in"],
            cover=t["coverage"],
            irr=t["irr"],
            support_m=0.0,
            financial_screen=t["screen"],
        )
        # Matched lifetime price at the cumulative opening, distinct from
        # dated financing of incremental orders. Use the remaining term.
        years = P["years"] - p["facilities"][-1]["opening"] // raises.Q
        renewal = [
            (age, q["amount"])
            for q in rates["renewals"].values()
            for age in range(q["age"], years + 1, q["age"])
        ]
        renewal.append((years, P["handback_share"] * rates["installed"]))
        lines = {}
        for x in profile["lines"]:
            paid = x["paid"] + additions.get(x["line"], 0)
            lines[x["line"]] = dict(
                peak=x["peak"] * paid / x["paid"],
                usable=x["usable"],
                weight=paid * x["boarding_km"] * PROFILE["boardings_per_linked_trip"],
            )
        if not isclose(max(x["peak"] / x["usable"] for x in lines.values()), d["peak"]):
            raise ValueError("Stage load")
        return reserve_screen.screen(
            name,
            mode,
            parent,
            order["reserve_id"],
            sets,
            power,
            profiles,
            lines,
            order["sites"],
            metrics,
            renewal,
            fsum(x["weight"] for x in lines.values()) * raises.DAYS,
            years,
            tables,
            access=order["programme_bid"]["depot_access"],
        )

    return reserve.evaluate(parent, compare)


def stage_money(pair, layouts, tables, mode):
    samples = [feeders.plan(layouts[n], "Single", "Return") for n in ORDERS]
    ledgers = list(feeder_finance.phased(pair, layouts, samples))
    first = pair[0]["rates"][factory.BASIS]
    before = {}
    for d, p in ledgers:
        name = d["network"]
        t = p["terms"]
        key = dict(network=name, configuration=mode)
        f = p["facilities"][-1]
        if not isclose(t["all_in"], t["equity"] + t["buyer"] + t["bank"]):
            raise ValueError("Reconcile stage sources and uses")
        plan = pair[len(before)]["programme_bid"]
        before[name] = plan
        for group, prop in (
            ("concurrent", "routes"),
            ("crews", "fronts_detail"),
            ("handover", "lots"),
            ("rotation", "battery_rotation"),
            ("acceleration", "items"),
        ):
            tables[group].extend(dict(**key, **x) for x in plan[prop])
        tables["production"].extend(dict(**key, **x) for x in plan["strip_bookings"])
        tables["funding"].append(
            dict(
                **key,
                anchor_m=f["anchor"],
                other_equity_m=f["equity"] - f["anchor"],
                buyer_m=f["buyer"],
                iraqi_bank_m=f["bank"],
                uk_m=f["uk"],
                export_contract_m=f["contract"],
                installed_m=f["installed"],
                through_opening_m=f["total"],
                limit_m=raises.TARGET,
                gap_m=f["total"] - raises.TARGET,
                cash_at_close_m=f["cash_at_close"],
                annual_minibus_increment_m=d["annual_bus_increment_m"],
                cumulative_passengers=t["daily"],
                first_physical_month=plan["fare_month"],
                final_physical_month=plan["latest_month"],
                original_target_month=plan["target_month"],
                conditional_first_month=plan["first_service_month"],
                construction_months=plan["completion"] - plan["start"],
                dispatch_peak=plan["max_dispatch"],
                early_stabling=plan["stabled_before_workshop"],
                stabling_ready_month=plan["stabling_ready"],
                extra_parallel_m=plan["installed_addition_m"],
                production_fits=plan["window_clear"],
                cover=t["coverage"],
                irr=t["irr"],
                lead_irr=t["lead_irr"],
                npv_m=t["npv"],
                cushion=t["stress_ok"],
                envelopes=t["within_envelopes"],
                screen=t["screen"],
            )
        )
        tables["order-calls"].extend(dict(**key, **v) for v in p["accounts"][-1])
        tables["stage-cash"].extend(dict(**key, **v) for v in p["annual"])
    for j, bill in enumerate(orders.stage_orders.works(series=pair)):
        for group in ("build", "upkeep", "components"):
            for k, v in bill[group].items():
                tables["stage-bill"].append(
                    dict(
                        configuration=mode,
                        order=j + 1,
                        scope=group,
                        item=k,
                        increment_m=v,
                    )
                )
        for k, v in bill["renewals"].items():
            tables["renewals"].append(
                dict(
                    configuration=mode,
                    order=j + 1,
                    scope=k,
                    age=v["age"],
                    increment_m=v["amount"],
                )
            )
    return ledgers


def calculate(rows, first, stages, results, layouts):
    tables = defaultdict(list)
    cases = {}
    for row in rows:
        name = row["name"]
        cases[name] = commercial(row, results[name, "independent"], tables)
    for name in OPENINGS:
        cases[name] = short(name, first["candidate"][name], layouts[name], tables)
    available = {}
    for mode, _ in reserve.options():
        pair = orders.concurrent(stages["order"][:2], mode)
        available[mode] = pair, stage_money(pair, layouts, tables, mode)
    for i, name in enumerate(ORDERS):
        profiles = vehicle.movements(
            name, available[rs.BASE][0][i]["delivery"]["supply"]
        )
        additions = feeders.plan(layouts[name], "Single", "Return")[2]
        cases[name] = staged(name, i, available, profiles, additions, tables)
    if set(cases) != set(layouts):
        raise ValueError("Different feeder and reserve portfolios")
    for name, options in cases.items():
        before = options[rs.BASE]["installed_m"]
        for mode, x in options.items():
            x["increment_m"] = x["installed_m"] - before
            x["sponsor_preference"] = mode == rs.PREFERRED
            x["highest_conditional_value"] = x["passenger_km_per_usd"] == max(
                v["passenger_km_per_usd"] for v in options.values()
            )
            tables["configurations"].append(x)
    return tables, cases, available
