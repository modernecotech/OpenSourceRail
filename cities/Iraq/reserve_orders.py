"""Reprice physical additions before financing. Keep the priced route as parent."""

from collections import defaultdict
from copy import deepcopy
from math import ceil, fsum, isclose

from engineering.station_rail.common import identity
from . import (
    energy,
    factory,
    first_cash,
    installation,
    local_cost,
    reserve_system as rs,
    stage_orders,
)
from .inputs import export_lines
from .finance import P


def revision(base, series, power, mode):
    if series["fleet"] < power["active_fleet"] or series["physical_acceptance"]:
        raise ValueError("Invalid reserve fleet")
    return identity(
        [
            base,
            series["configuration"],
            power["pv_mwp"],
            power["stationary_mwh"],
            power["departure_kw"],
            {
                k: (v["stations"], v["faces"], v["modules"])
                for k, v in power["lines"].items()
            },
        ]
    )


def equipment(
    base,
    fleet,
    sites,
    km,
    service_km,
    mode,
    *,
    pv=None,
    historical=False,
    factory_for=None
):
    """Use the same departure frequency, geometry, dwell and traction duty."""
    if pv is not None and mode != rs.BASE:
        raise ValueError("Isolate generation before adding other reserves")
    if factory_for is not None and (historical or pv):
        raise ValueError("Compare factory sizes on the priced service only")
    active = base["active_fleet"]
    target = rs.reserve_target(base["name"], mode)
    sets = max(fleet, active + ceil(active * target - 1e-10))
    lines = len(base["lines"])
    series = (
        factory.order(sets, lines)
        if historical or pv
        else rs.stock(sets, lines, mode, factory_for=factory_for)
    )
    if series["fleet"] != sets:
        raise ValueError("Different reserve fleet")
    supply = energy.profile(
        base["name"], base["lines"], base["frequencies"], sites, sets, series["depots"]
    )
    power = rs.power_order(dict(base, **supply), sites, series["depots"], mode)
    if pv:
        power.update(rs.solar(power, sites, series["depots"], *pv))
        power["annual_mean_grid_mw"] = power["annual_grid_gwh"] * 1000 / 8760
    power.update(energy.per_km(power, service_km))
    variable = rs.operations(0, power, series, km, sites, service_km)
    return series, power, variable


def stage(order, mode, *, pv=None, duration=1.0, factory_for=None):
    """Rebuild a cumulative order. Stage 2 purchases only the positive difference."""
    detail = order["delivery"]
    level = factory.BASIS
    old = order["rates"][level]
    power = detail["supply"]
    km = detail["train_km_year"]
    if (
        order["assembly"] != detail["assembly"]
        or order["fleet"] != detail["vehicle"]["fleet"]
    ):
        raise ValueError("Mixed original stage")
    series, supply, variable = equipment(
        power,
        order["fleet"],
        order["sites"],
        order["km"],
        km,
        mode,
        pv=pv,
        factory_for=factory_for,
    )
    direct = old["build"].copy()
    for key in (
        "extra_yard",
        "design",
        "testing",
        "risk_and_freight",
        "additional_service",
        "automation",
        "uk_premium",
    ):
        direct.pop(key)
    direct.update(variable["scope"])
    field = None
    if pv is None:
        field = installation.allowance(
            detail["quantities"], series, supply, detail["workforce"], duration=duration
        )
        direct[installation.BILL] = field["direct_m"]
    annual = dict(old["upkeep"], **variable["annual"])
    annual.pop("additional_service")
    annual.pop("automation_staff")
    events = variable["events"] + (field["events"] if field else [])
    replaced = {x["scope"] for x in events} | {"automation", "additional service"}
    unchanged = [
        dict(year=x["age"], usd_m=x["amount"], scope=k)
        for k, x in old["renewals"].items()
        if k not in replaced
    ]
    row = dict(
        **local_cost.upfront(direct, 0),
        annual_operations_usd_m=annual,
        annual_operations_total_usd_m=fsum(annual.values()),
        renewals=events + unchanged
    )
    rebuilt = dict(
        quantities=detail["quantities"],
        service=dict(
            rolling_stock_lines=power["lines"], directional_headway_s=order["interval"]
        ),
        cost_cases={level: row},
    )
    costs = stage_orders.costs(rebuilt, level, order["ring"])
    if mode == rs.BASE and field:
        if not isclose(
            costs["installed"] - old["installed"],
            installation.with_works(field, series)["installed_m"],
        ):
            raise ValueError("Different site and factory allowance")
    if mode == rs.BASE and pv == (1.0, 2):
        for section in ("build", "upkeep", "components"):
            if set(old[section]) != set(costs[section]) or any(
                not isclose(v, costs[section][k], abs_tol=1e-8)
                for k, v in old[section].items()
            ):
                raise ValueError("Different original " + section)
        if costs["renewals"] != old["renewals"]:
            raise ValueError("Changed renewal scope")
    order_id = revision(order["assembly"], series, supply, mode)
    # The stage cash engine verifies the original geographic parent. Only
    # pass the revised order as a complete physical and price bundle.
    corrected = dict(
        detail,
        vehicle=series,
        installation=field,
        supply=supply,
        energy_usd_m=variable["plant_usd_m"],
        stationary_mwh=supply["stationary_mwh"],
        grid_gwh=supply["annual_grid_gwh"],
        duties=row["included_logistics_tax_usd_m"],
        reserve_id=order_id,
    )
    return dict(
        order,
        delivery=corrected,
        rates={level: costs},
        fleet=series["fleet"],
        cars=series["cars"],
        depots=series["depots"],
        bays=series["assembly_bays"],
        solar_mwp=supply["pv_mwp"],
        solar_gwh=supply["solar_used_gwh"],
        load_gwh=supply["annual_load_gwh"],
        reserve_id=order_id,
        provision=mode,
        reserve_evaluation=identity([order_id, order["evaluation"], costs]),
    )


def opening(candidate, seconds, mode):
    """Build the new enquiry and cash inputs for the four-minute proposal.

    Preserve all other works, commercial assumptions, handback and the original
    passenger ramp. Recalculate the actual funding account after this step.
    """
    c = next(x for x in candidate["costs"] if x["headway_s"] == seconds)
    original = first_cash.sized_account(candidate, seconds)
    base = original["supply"]
    inputs = (base, c["trains"], c["sites"], c["km"], c["train_km"])
    _, _, control = equipment(*inputs, rs.BASE, historical=True)
    series, power, revised = equipment(*inputs, mode)
    direct = {
        k: c[k] for k in candidate["components"][factory.BASIS]["direct_scope_usd_m"]
    }
    if any(not isclose(direct[k], v) for k, v in control["scope"].items()):
        raise ValueError("Different opening equipment")
    direct.update(revised["scope"])
    field = installation.allowance(
        candidate["quantities"], series, power, candidate["workforce"]
    )
    direct[installation.BILL] = field["direct_m"]
    revised["events"] += field["events"]
    price = local_cost.upfront(direct, 0)
    package = fsum(v["included"] for v in export_lines(price))
    uplift = package * P["uk_share"] * P["uk_uplift"]
    installed = (
        price["installed_planning_usd_m"] + c["frequency"] + c["automation"] + uplift
    )
    terms = original["terms"]
    delta = installed - c["installed"]
    op = (
        terms["opex"]
        + fsum(revised["annual"].values())
        - fsum(control["annual"].values())
    )
    contract = package + uplift
    if mode == rs.BASE:
        extra = installation.with_works(field, series)
        if not (
            isclose(installed - terms["installed"], extra["installed_m"])
            and isclose(contract - terms["contract"], extra["contract_m"])
            and isclose(
                op - terms["opex"],
                series["works"]["bill"]["fixed_add_m"]
                * factory.LOCAL["operation"]["fixed_upkeep"],
            )
        ):
            raise ValueError("Different opening price")
    events = defaultdict(float)
    life = P["years"] - terms["build"]
    for sign, bill in ((-1, control), (1, revised)):
        for v in first_cash.opening_renewals(dict(renewals=bill["events"]), life):
            events[v["year"]] += sign * v["usd_m"]
    events[life] += delta * P["handback_share"]
    annual = deepcopy(original["annual"])
    for r in annual:
        t = r["year"] - terms["build"]
        r["renewal_or_exit"] += events[t] * r["cost_index"]
        if r["renewal_or_exit"] < -1e-7:
            raise ValueError("Removed a renewal twice")
    key = revision(original["assembly"], series, power, mode)
    return dict(
        power=power,
        series=series,
        installation=field,
        works=dict(
            **direct,
            design=price["design_usd_m"],
            testing=price["testing_usd_m"],
            risk_and_freight=price["allowance_usd_m"],
            uk_premium=uplift,
            automation=c["automation"],
            additional_service=c["frequency"]
        ),
        label=c,
        reserve_id=key,
        annual=annual,
        terms=dict(
            terms,
            installed=installed,
            contract=contract,
            opex=op,
            fleet=series["fleet"],
            uk_target=contract * P["uk_share"],
        ),
    )


def concurrent(orders, mode, *, duration=1.0, comparison=None, factory_for=None):
    from . import parallel

    if factory_for is not None and comparison != "TwoLines":
        raise ValueError("Apply the larger workshop trial only to the connected pair")
    if comparison:
        if (
            len(orders) != 1
            or orders[0]["codes"] != parallel.stage_access.smaller_scopes()[comparison]
        ):
            raise ValueError("Supply one complete comparison order")
    elif len(orders) != 2:
        raise ValueError("Give both orders for the calendar")
    pair = []
    for x in orders:
        delivery = x["delivery"]
        changed = dict(
            x, delivery=dict(delivery, workforce=parallel.workforce(delivery))
        )
        pair.append(stage(changed, mode, duration=duration, factory_for=factory_for))
    return parallel.install(pair, duration=duration, comparison=comparison)
