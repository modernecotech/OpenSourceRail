"""Compare whole-railway provisions without promoting an unproven design.

Shared by service and investment planning. The physical adapter supplies the
candidate, measured or bounded quantities, costs, and the stress screen. The
financial evidence does not authorise a vehicle, civil design or timetable.
"""

from math import ceil, fsum, isfinite, isclose
from pathlib import Path
import tomllib

SPEC = Path(__file__).with_name("operating-reserves.toml")
POLICY = tomllib.loads(SPEC.read_text())
NAMES = ("minimum", "resilient", "expansion")
PREFERRED = POLICY["preferred"]
STRESS = POLICY["stress"]
TRIALS = POLICY["trials"]
PRIORITIES = tuple(POLICY["priorities"]["surplus"])


def options():
    prior = None
    if PREFERRED not in NAMES:
        raise ValueError("Unknown reserve policy")
    for key in NAMES:
        spec = POLICY[key]
        if not all(isfinite(x) and x >= 0 for x in spec.values()) or not (
            spec["pv_factor"] >= 1
            and spec["storage_hours"] > 0
            and 0 <= spec["critical_spares"] <= 1
            and type(spec["spare_modules_per_face"]) is int
            and spec["depot_land_multiple"] >= 1
        ):
            raise ValueError("Invalid installed provision for " + key)
        if prior is not None and (
            prior.keys() != spec.keys() or any(prior[k] > v for k, v in spec.items())
        ):
            raise ValueError("A reserve comparison lost scope")
        yield key, spec
        prior = spec


def evaluate(candidate, adapter):
    """Invoke all three digital screens for one service. Keep every failed limit."""
    if not candidate:
        raise ValueError("Missing physical network")
    out = {}
    for name, spec in options():
        x = adapter(name, spec)
        if (
            x["candidate"] != candidate
            or x["configuration"] != name
            or x.get("physical_acceptance") is not False
        ):
            raise ValueError("Different candidate or unauthorised acceptance")
        if name != NAMES[0] and x["service"] != out[NAMES[0]]["service"]:
            raise ValueError("Changed service in a reserve comparison")
        out[name] = x
    return out


def distribute(
    surplus_kwh,
    requests,
    *,
    allow_export=False,
    rail_shortfall_kwh=0,
    reserve_due_kwh=0
):
    """Allocate an interval of metered residual energy. No implied grid sales.

    Only callable on surplus after primary railway demand. Withhold energy until
    both essential load and reserve requirements are met. All loads are optional,
    interruptible and bounded by the local connection and separately metered.
    """
    if requests.keys() - set(PRIORITIES) or any(
        not isfinite(v) or v < 0
        for v in [surplus_kwh, rail_shortfall_kwh, reserve_due_kwh, *requests.values()]
    ):
        raise ValueError("Check secondary dispatch quantities")
    left = surplus_kwh
    allocation = {}
    for name in PRIORITIES:
        available = (
            not rail_shortfall_kwh
            and not reserve_due_kwh
            and (name != "authorised_export" or allow_export is True)
        )
        used = min(requests.get(name, 0), left) if available else 0.0
        allocation[name] = used
        left -= used
    if not isclose(fsum(allocation.values()) + left, surplus_kwh, abs_tol=1e-8):
        raise ValueError("Energy allocation does not balance")
    return dict(supplied_kwh=allocation, unallocated_kwh=left)


def simultaneous(
    load, production, storage_kwh, converter_kw, roundtrip, usable_fraction
):
    """Test a grid failure beginning in each hour with the same degraded year.

    Simulate heat and fouling outside this function. Start empty. Charge only
    from PV. For each possible outage, use the actual preceding charge, a failed
    storage block, and an emergency floor unavailable to flexible loads. Single
    events are alternatives and their energy losses must never be added.
    """
    hours = STRESS["outage_hours"]
    if (
        len(load) != len(production)
        or len(load) < hours
        or not 0 < roundtrip <= 1
        or not 0 < usable_fraction <= 1
        or min(storage_kwh, converter_kw) <= 0
        or not 0 <= STRESS["emergency_share"] < 1
        or not 0 <= STRESS["stationary_unavailable"] < 1
        or not all(
            isfinite(v) and v >= 0 for array in (load, production) for v in array
        )
    ):
        raise ValueError("Invalid hourly reserve screen")
    factor = 1 - STRESS["stationary_unavailable"]
    room = storage_kwh * usable_fraction * factor
    limit = converter_kw * factor
    floor = room * STRESS["emergency_share"]
    eta = roundtrip**0.5

    def interval(residual, opening, outage):
        if residual >= 0:
            charge = min(residual, limit, max(0, (room - opening) / eta))
            ending = opening + charge * eta
            return ending, 0.0, max(0, residual - charge) if ending >= floor else 0
        energy = min(-residual, limit, max(0, opening - (0 if outage else floor)) * eta)
        return max(0, opening - energy / eta), max(0, -residual - energy), 0

    residuals = [float(p) - float(q) for p, q in zip(production, load, strict=True)]
    start = []
    storage = grid = flexible = 0.0
    below = 0
    for residual in residuals:
        start.append(storage)
        storage, need, spill = interval(residual, storage, False)
        if storage < floor:
            below += 1
        grid += need
        flexible += spill
    worst = -1
    complete = 0
    for i in range(len(start) - hours + 1):
        energy = start[i]
        missing = 0.0
        for j in range(i, i + hours):
            energy, lost, _ = interval(residuals[j], energy, True)
            missing += lost
        if missing < 1e-6:
            complete += 1
        if missing > worst:
            worst = missing
            index = i
    return dict(
        trials=len(start) - hours + 1,
        covered=complete,
        worst_start=index,
        worst_shortfall_mwh=worst / 1000,
        emergency_target_mwh=floor / 1000,
        hours_below_target=below,
        grid_with_floor_gwh=grid / 1e6,
        unassigned_gwh=flexible / 1e6,
        worst_start_mwh=start[index] / 1000,
        worst_load_mwh=fsum(load[index : index + hours]) / 1000,
    )


def value(installed, annual, renewals, discount, years, passenger_km, served_fraction):
    """Constant-dollar service measure. Repeat one declared stress pattern.

    The denominator includes the investment, indexed-price-free operating cost
    and dated renewals. The numerator counts discounted passenger-km over the
    same period. This is a conditional comparison, not a failure probability.
    """
    if not (
        installed > 0
        and annual >= 0
        and type(years) is int
        and years > 0
        and discount >= 0
        and passenger_km > 0
        and 0 <= served_fraction <= 1
    ):
        raise ValueError("Invalid service or cost")
    weights = fsum((1 + discount) ** -t for t in range(1, years + 1))
    series = 0.0
    for age, amount in renewals:
        if amount < 0 or not 0 < age <= years:
            raise ValueError("Renewal beyond concession")
        series += amount / (1 + discount) ** age
    cost = installed + weights * annual + series
    return dict(
        discounted_cost_m=cost,
        annual_due_m=annual,
        renewal_pv_m=series,
        passenger_km_per_usd=passenger_km * served_fraction * weights / (cost * 1e6),
    )


def protected_dispatch(
    load, production, storage_kwh, converter_kw, roundtrip, usable_fraction
):
    """Quote a standing energy reserve for one outage with no PV credit.

    Precharge the protected band from the grid before opening. Operate the
    rest on solar. Report both power and energy limitations after losing the
    same fraction of modules as in the simultaneous screen. The paid first
    fill stays in the battery at year-end. No islanding or black-start credit.
    """
    hours = STRESS["outage_hours"]
    if (
        len(load) != len(production)
        or len(load) < hours
        or min(storage_kwh, converter_kw) <= 0
        or not (0 < roundtrip <= 1 and 0 < usable_fraction <= 1)
        or any(not isfinite(v) or v < 0 for seq in (load, production) for v in seq)
    ):
        raise ValueError("Invalid emergency dispatch trial")
    share = 1 - STRESS["stationary_unavailable"]
    eta = roundtrip**0.5
    target = max(fsum(load[i : i + hours]) for i in range(len(load) - hours + 1))
    requested = target / eta
    limit = converter_kw * share
    usable = storage_kwh * usable_fraction * share
    protected = min(usable, requested)
    flexible = usable - protected
    value = grid = spill = sent = taken = 0.0
    for demand, pv in zip(load, production, strict=True):
        excess = pv - demand
        if excess > 0:
            received = min(excess, limit, max(0, (flexible - value) / eta))
            value += received * eta
            spill += excess - received
            taken += received
        else:
            supplied = min(-excess, limit, value * eta)
            value = max(0, value - supplied / eta)
            grid -= excess + supplied
            sent += supplied
    if not isclose(
        fsum(load) + spill + taken, fsum(production) + grid + sent, abs_tol=1e-4
    ):
        raise ValueError("Unbalanced protected dispatch")
    if not isclose(value, taken * eta - sent / eta, abs_tol=1e-5):
        raise ValueError("Unbalanced flexible storage")
    return dict(
        full_outage_delivered_mwh=target / 1000,
        required_nameplate_mwh=requested / usable_fraction / share / 1000,
        required_converter_mw=max(load) / share / 1000,
        protected_mwh=protected / 1000,
        initial_grid_fill_mwh=protected / eta / 1000,
        flexible_mwh=flexible / 1000,
        power_margin_mw=(limit - max(load)) / 1000,
        energy_margin_mwh=(usable * eta - target) / 1000,
        standing_reserve_clear=limit >= max(load) and usable >= requested,
        grid_gwh=grid / 1e6,
        spill_gwh=spill / 1e6,
        solar_share=1 - grid / fsum(load),
        electrical_acceptance=False,
    )
