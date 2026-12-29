"""Hourly energy and stop-by-stop charging tests for the Iraqi battery train."""

from functools import lru_cache
import gzip
import json
from math import ceil, isclose, floor
import numpy as np

from .factory import SYSTEM, CAR, BAT, V, ENERGY, LOCAL, CASES
from .weather import SAMPLE, url
from .profile import P
from .survey import NAMES

SUN = ENERGY["solar"]
DRIVE = SYSTEM["power_assumptions"]
PACK = CAR["cars_per_train"] * BAT["per_car_kwh"]
AGED = PACK * BAT["age_fraction"]
USABLE = AGED * BAT["depth"] * (1 - BAT["reserve_fraction"])
SHIFTS = 18
DAY = tuple(range(24 - SHIFTS, 24))


def train():
    """Separate emergency supply. Do not credit removed collector mass."""
    aux = SYSTEM["service_power"]
    outage = (
        (aux["control_continuous_kw"] + aux["other_essential_continuous_kw"])
        * aux["protected_outage_hours"]
        + aux["brake_event_kwh"]
        + aux["door_egress_event_kwh"]
    ) * (1 + aux["energy_reserve_fraction"])
    emergency = BAT["service_kwh"] * BAT["service_depth"] * BAT["service_age_fraction"]
    increase = (
        PACK * (BAT["mass_kg_per_kwh"] + BAT["cooling_kg_per_kwh"])
        + BAT["train_housing_connections_kg"]
    )
    increase += max(
        0,
        BAT["service_kwh"] * BAT["mass_kg_per_kwh"]
        - aux["battery_mass_allowance_t"] * 1000,
    )
    high = BAT["high_kg"]
    v = CAR["speed_cap_kmh"] / 3.6
    a = BAT["acceleration_m_s2"]
    gravity = 9.81 * DRIVE["adverse_grade"]
    force = high * (a + gravity + BAT["rolling_m_s2"]) / 1000
    required = force * v * DRIVE["traction_rating_margin"]
    available = V["motor_kw_per_axle"] * CAR["axles_per_train"]
    converter = V["converter_kva_per_axle"] * CAR["axles_per_train"] * 0.90
    elec = required / DRIVE["traction_efficiency"]
    discharge = (elec + BAT["hot_auxiliary_kw"]) / DRIVE["battery_discharge_efficiency"]
    grip = (
        high * 9.81 / 1000 * DRIVE["low_adhesion_mu"] / DRIVE["adhesion_force_margin"]
    )
    # Two independent modules per car, unavailable regeneration, one lost unit.
    rail_brake = high * (a + gravity) / 1000 / (2 * CAR["cars_per_train"] - 1)
    if (
        BAT["central_kg"] < 198636 + increase
        or high < 246036 + increase
        or emergency < outage
        or min(
            available - required,
            converter - elec,
            AGED * BAT["maximum_discharge_c"] - discharge,
            grip - force,
        )
        < 0
    ):
        raise ValueError(
            "Check installation mass, grade power, adhesion or emergency reserve"
        )
    return dict(
        revision=ENERGY["revision"],
        pack_kwh=PACK,
        installed_increment_kg=increase,
        aged_kwh=AGED,
        working_kwh=USABLE,
        emergency_required=outage,
        emergency_aged=emergency,
        loaded_kg=BAT["central_kg"],
        civil_kg=high,
        force_kn=force,
        adhesion_limit_kn=grip,
        shaft_kw=required,
        shaft_allowance_kw=available,
        converter_kw=elec,
        discharge_kw=discharge,
        discharge_at_eol_c=discharge / AGED,
        rail_brake_kn_each=rail_brake,
        stop_m=2 * v + v**2 / (2 * a),
        battery_qualified=False,
    )


def draw(mass, km, seconds, kinetic, stop, aux):
    eta = DRIVE["traction_efficiency"]
    rolling = BAT["rolling_m_s2"] * km * 1000
    work = mass * (rolling + kinetic) / eta / 3.6e6
    hotel = (seconds + stop) * aux / 3600
    gross = (work + hotel) / DRIVE["battery_discharge_efficiency"]
    # Credit net pack recovery from kinetic energy only, no descent credit.
    regen = mass * kinetic * BAT["regen_fraction"] / 3.6e6
    return gross - regen, gross


def maximum_excursion(need, supply):
    """Largest deficit just before a successful coupling, over a repeating duty."""
    if len(need) != len(supply) or min(need) <= 0 or min(supply) < 0:
        raise ValueError("Charge ledger")
    if sum(need) > sum(supply) + 1e-6:
        return None
    # Offsets repeat after at most one full reset. Sum of net consumption is
    # non-positive. One missed opportunity can add no more than its full pulse.
    before = peak = 0.0
    for _ in range(2):
        for use, energy in zip(need, supply, strict=True):
            peak = max(peak, before + use)
            before = max(0.0, before + use - energy)
    return peak


def cycle(line, leg, dwell, turn, loop, rises=None):
    ids = line["station_ids"]
    n = len(ids)
    x = [line["station_chainage_km"][j] for j in ids]
    km = [b - a for a, b in zip(x, x[1:])]
    if loop:
        km.append(line["one_way_km"] - x[-1])
    if not isclose(sum(km), line["one_way_km"], abs_tol=1e-4):
        raise ValueError("Check cyclic stopping pattern")
    # Equal opportunity charging on either face, with both directions and
    # reversal berths covered. The line energy is evaluated per round trip.
    # Keep the centreline service distance. Bound resistance by the longer
    # physical track for each leg, with the same limit on both tracks.
    strokes = list(
        zip(leg["rolling_km"], leg["leg_seconds"], leg["kinetic_j_per_kg"], strict=True)
    )
    if len(strokes) != len(km) or any(d <= 0 for d, _, _ in strokes):
        raise ValueError("Traction plan does not cover the measured stops")
    paths = []
    for reverse in [False, True]:
        seq = []
        for j, (dist, sec, ke) in enumerate(strokes):
            dest = j if reverse else (j + 1) % n
            terminal = not loop and dest in (0, n - 1)
            duration = turn if terminal else dwell
            window = duration - (
                BAT["terminal_margin_seconds"]
                if terminal
                else BAT["connection_seconds"]
            )
            if window <= 0:
                raise ValueError("No contact time")
            normal, gross = draw(
                BAT["central_kg"], dist, sec, ke, duration, BAT["auxiliary_kw"]
            )
            hot, _ = draw(
                BAT["high_kg"], dist, sec, ke, duration, BAT["hot_auxiliary_kw"]
            )
            # Preserve identical chargers in the elevated comparison. Bound
            # one additional climb per segment here, then meter actual rises.
            allowance = climb(BAT["high_kg"]) * (rises[j] if rises else 1)
            seq.append((dest, window, normal, hot + allowance, gross))
        paths.append(list(reversed(seq)) if reverse else seq)
    return paths if loop else [paths[0] + paths[1]]


def climb(kg):
    return (
        kg
        * 9.81
        * P["rise_m"]
        / 3.6e6
        / DRIVE["traction_efficiency"]
        / DRIVE["battery_discharge_efficiency"]
    )


def recovery_s(cycle, tph):
    interval = 3600 / tph
    return ceil(cycle / interval) * interval - cycle


class ChargeShortfall(ValueError):
    """No qualifying pattern for a given dwell and timetable margin."""


def choose(line, plan, ramps, dwell, turn, rises, hold_s, short=False):
    ids = line["station_ids"]
    n = len(ids)
    loop = line["loop"]
    cycles = cycle(line, plan["speed_screen"], dwell, turn, loop, rises)
    best = robust = None
    tried = 0
    timetable_hold = hold_s
    reserve_heat = (
        timetable_hold
        * BAT["hot_auxiliary_kw"]
        / 3600
        / DRIVE["battery_discharge_efficiency"]
    )
    patterns = set()
    for stride in BAT["charge_intervals"]:
        trial = set(range(0, n, stride))
        if not loop:
            trial.add(n - 1)
        patterns.add(tuple(sorted(trial)))
    if short and not loop:
        # At most 12 stops in a first line. Compare intermediate numbers
        # of chargers, keeping both terminal turnbacks on each trial.
        for count in range(2, n + 1):
            patterns.add(tuple(round(j * (n - 1) / (count - 1)) for j in range(count)))
    for layout in sorted(patterns):
        stations = set(layout)
        for modules in BAT["modules"]:
            kw = BAT["module_kw"] * modules
            if kw > AGED * BAT["maximum_charge_c"]:
                continue
            # Double-sided charging. Reserve two turnback positions at each end.
            faces = 2 * len(stations)
            target = (
                faces * (kw * BAT["charger_per_kw"] + BAT["station_coupling_per_face"])
                + len(stations) * BAT["grid_protection_per_site"]
            )
            tried += 1
            deficits = []
            degraded = []
            extra = []
            price = (
                2
                * kw
                * len(stations)
                * BAT["network_feed_per_kw"]
                / BAT["charger_efficiency"]
            )
            target += price
            for seq in cycles:
                demand = [p[3] for p in seq]
                incoming = [
                    (
                        p[1] * kw * BAT["hot_power_fraction"] / 3600
                        if p[0] in stations
                        else 0
                    )
                    for p in seq
                ]
                frequent = maximum_excursion(demand, incoming)
                # Recovery time consumes hot-weather energy even if there
                # is no extra connection. Put that load at the worst point.
                headroom = sum(incoming) - sum(demand) - reserve_heat
                if (
                    frequent is None
                    or headroom < 0
                    or frequent + reserve_heat + max(incoming) > USABLE
                ):
                    break
                deficits.append(
                    (
                        frequent + reserve_heat,
                        frequent + reserve_heat + max(incoming),
                        headroom,
                    )
                )
                lower = [
                    (
                        max(0, p[1] - BAT["unplanned_isolation_s"])
                        * kw
                        * BAT["reduced_power_fraction"]
                        / 3600
                        if p[0] in stations
                        else 0
                    )
                    for p in seq
                ]
                slower = maximum_excursion(demand, lower)
                margin = sum(lower) - sum(demand)
                lost = (
                    slower + max(lower) + reserve_heat if slower is not None else None
                )
                degraded.append(
                    (
                        margin - reserve_heat,
                        lost is not None and lost <= USABLE and margin >= reserve_heat,
                        lost,
                    )
                )
                gain = (
                    kw * BAT["reduced_power_fraction"]
                    - BAT["hot_auxiliary_kw"] / DRIVE["battery_discharge_efficiency"]
                ) / 3600
                extra.append(
                    ceil(
                        max(0, reserve_heat - margin)
                        / (gain * sum(x > 0 for x in lower))
                    )
                )
            else:
                option = (
                    target,
                    dict(
                        stations=[s for j, s in enumerate(ids) if j in stations],
                        faces=faces,
                        modules=modules,
                        kw_per_face=kw,
                        kw_per_car=kw / CAR["cars_per_train"],
                        peak_amps_each=1000
                        * kw
                        / CAR["cars_per_train"]
                        / BAT["dc_bus_v"],
                        charge_c=kw / AGED,
                        excursion_kwh=max(a[0] for a in deficits),
                        one_missed_bound_kwh=max(a[1] for a in deficits),
                        hot_cycle_margin_kwh=min(a[2] for a in deficits),
                        slower_margin_kwh=min(a[0] for a in degraded),
                        reduced_missed_bound_kwh=(
                            max(x[2] for x in degraded)
                            if all(x[1] for x in degraded)
                            else None
                        ),
                        reduced_power_clear=all(a[1] for a in degraded),
                        slower_dwell_lower_bound_s=max(extra),
                    ),
                )
                if not best or target < best[0]:
                    best = option
                if option[1]["reduced_power_clear"] and (
                    not robust or target < robust[0]
                ):
                    robust = option
    if not best:
        raise ChargeShortfall(
            (
                "Rework dwell, energy or charge layout",
                line["station_ids"][0],
                len(ids),
                round(sum(x[3] for c in cycles for x in c), 1),
                round(sum(x[1] for c in cycles for x in c), 1),
            )
        )
    selected = (robust or best)[1]
    lift = ramps * climb(BAT["central_kg"])
    net = lift + sum(x[2] for c in cycles for x in c)
    gross = lift + sum(x[4] for c in cycles for x in c)
    return dict(
        **selected,
        circulation_s=plan["circulation_s"],
        circuits=len(cycles),
        max_rounding_s=timetable_hold,
        hot_idle_kwh=reserve_heat,
        layouts_checked=tried,
        standard_cost_usd=best[0],
        standard_slow_margin_kwh=best[1]["slower_margin_kwh"],
        standard_stations=best[1]["stations"],
        standard_modules=best[1]["modules"],
        resilient_cost_usd=robust[0] if robust else None,
        selected_extra_usd=(robust[0] - best[0]) if robust else 0,
        dwell_s=dwell,
        pack_heat_kw=selected["kw_per_face"] * BAT["pack_heat_fraction"],
        conversion_and_heat_kw=selected["kw_per_face"]
        * (1 / BAT["charger_efficiency"] - 1),
        rise_kwh_pair=lift,
        pack_kwh_pair=net,
        gross_discharge_kwh_pair=gross,
        input_kwh_pair=net / BAT["charger_efficiency"],
        recovered_kwh_pair=gross - net
    )


@lru_cache(maxsize=1)
def climate():
    data = json.loads(gzip.decompress(SAMPLE.read_bytes()))
    if data["time_zone"] != "UTC+3" or set(data["areas"]) != set(NAMES):
        raise ValueError("Weather scope")
    return data


@lru_cache(maxsize=19)
def sun(name):
    area = climate()["areas"][name]
    if area["source"] != url(name):
        raise ValueError("Weather location changed " + name)
    values = np.array(area["hourly"])
    if (
        values.shape != (8760, 2)
        or not np.isfinite(values).all()
        or values[:, 0].min() < 0
        or values[:, 1].min() < -55
    ):
        raise ValueError("Weather series")
    radiation = values[:, 0] / 1000
    module_c = values[:, 1] + (SUN["noct_c"] - 20) * radiation / 0.8
    power = (
        radiation
        * SUN["system_efficiency"]
        * (1 - SUN["thermal_coefficient"] * (module_c - 25))
    )
    return np.minimum(power, 1)


def shift(load, production, kwh, kw):
    """No night-time export credit or opening state-of-charge injection."""
    eta = SUN["roundtrip"] ** 0.5
    store = charge = release = peak = 0.0
    for delta in (production - load).tolist():
        if delta > 0:
            add = min(delta, kw, max(0, (kwh - store) / eta))
            store += add * eta
            charge += add
        else:
            delivered = min(-delta, kw, store * eta)
            store = max(0.0, store - delivered / eta)
            release += delivered
            peak = max(peak, -delta - delivered)
    direct = float(np.minimum(production, load).sum())
    used = direct + release
    need = float(load.sum())
    produced = float(production.sum())
    spill = produced - direct - charge
    if (
        not isclose(charge * eta - release / eta, store, abs_tol=1e-4)
        or min(need - used, spill, store) < -1e-5
    ):
        raise ValueError("Energy conservation")
    return dict(
        solar_fraction=used / need,
        direct_fraction=direct / need,
        solar_generated_gwh=produced / 1e6,
        solar_used_gwh=used / 1e6,
        spill_gwh=spill / 1e6,
        buffer_in_gwh=charge / 1e6,
        buffer_out_gwh=release / 1e6,
        closing_mwh=store / 1000,
        annual_grid_gwh=(need - used) / 1e6,
        annual_load_gwh=need / 1e6,
        peak_hour_grid_mw=peak / 1000,
    )


@lru_cache(maxsize=512)
def dispatch(name, peak, shoulder, quiet, aux_kw, night_kw):
    demand = np.array(
        [
            (
                aux_kw
                + (
                    peak
                    if h in SUN["peak_hours"]
                    else shoulder if h in SUN["shoulder_hours"] else quiet
                )
                if h in DAY
                else night_kw
            )
            for h in range(24)
        ]
    )
    if (
        len(SUN["peak_hours"]) != 4
        or len(SUN["shoulder_hours"]) != 8
        or np.any(demand < 0)
    ):
        raise ValueError("Service hours")
    demand = np.tile(demand, 365)
    average = float(demand.mean())
    capacity_kw = ceil(average * SUN["array_multiple"])
    storage_kwh = ceil(average * SUN["buffer_h"])
    output_kw = storage_kwh * SUN["storage_power_share"]
    production = sun(name) * capacity_kw
    usable = storage_kwh * BAT["stationary_usable_share"]
    small = shift(demand, production * SUN["yield_stress"], usable, output_kw)
    typical = shift(demand, production, usable, output_kw)
    shifts = typical["buffer_out_gwh"] * 1e6 / storage_kwh
    return dict(
        name=name,
        pv_mwp=capacity_kw / 1000,
        stationary_mwh=storage_kwh / 1000,
        storage_kw=output_kw,
        annual_cycles=shifts,
        stationary_years=min(
            BAT["station_storage_years"], floor(BAT["cycles"] / max(1, shifts))
        ),
        area_m2=capacity_kw * SUN["area_m2_kw"],
        annual_output_kwh_kw=float(sun(name).sum()),
        low_sun_fraction=small["solar_fraction"],
        low_sun_grid_gwh=small["annual_grid_gwh"],
        **typical
    )


def profile(name, lines, frequencies, sites, sets, depots):
    """Meter paired outward and return departures, then reprice the entire plant."""
    delays = {
        k: [recovery_s(line["circulation_s"], t) for t in frequencies[k]]
        for k, line in lines.items()
    }
    for k, waiting in delays.items():
        if (
            max(waiting) > lines[k]["max_rounding_s"] + 1e-6
            or not lines[k]["reduced_power_clear"]
        ):
            raise ValueError("Recheck charging for longer recovery or reduced power")
    idle = {
        k: [
            s
            * lines[k]["circuits"]
            * BAT["auxiliary_kw"]
            / 3600
            / DRIVE["battery_discharge_efficiency"]
            for s in seconds
        ]
        for k, seconds in delays.items()
    }
    trains = [
        sum(
            (a["input_kwh_pair"] + idle[k][t] / BAT["charger_efficiency"])
            * frequencies[k][t]
            for k, a in lines.items()
        )
        for t in range(3)
    ]
    pressure = sites * OPEX["station_aux_kw"] + depots * SITE["depot_aux_kw"]
    standby = (
        depots * SITE["depot_aux_kw"]
        + sites * OPEX["station_aux_kw"] * BAT["standby_fraction"]
    )
    auxiliary = pressure * SHIFTS + standby * (24 - SHIFTS)
    supply = dispatch(name, *trains, pressure, standby)
    if supply["stationary_years"] < 1:
        raise ValueError("Station storage duty")
    counts = [4, 8, 6]
    daily = [
        sum(n * v for n, v in zip(counts, frequencies[k], strict=True)) for k in lines
    ]
    idle_kwh = sum(
        sum(n * t * e for n, t, e in zip(counts, frequencies[k], cost, strict=True))
        for k, cost in idle.items()
    )
    gross = idle_kwh + sum(
        l["gross_discharge_kwh_pair"] * n
        for n, l in zip(daily, lines.values(), strict=True)
    )
    net = idle_kwh / BAT["charger_efficiency"] + sum(
        l["input_kwh_pair"] * n for n, l in zip(daily, lines.values(), strict=True)
    )
    if not isclose((net + auxiliary) * 365 / 1e6, supply["annual_load_gwh"]):
        raise ValueError("Mismatched traction and solar duty")
    # Size the renewal reserve on active sets alone. Rotating spares is upside.
    active = sum(
        l["circuits"] * ceil(l["circulation_s"] / (3600 / frequencies[k][0]))
        for k, l in lines.items()
    )
    if not 0 < active <= sets:
        raise ValueError("Peak rotations and fleet do not agree")
    cycles = gross * 365 / (active * PACK)
    interval = min(BAT["calendar_years"], floor(BAT["cycles"] / cycles))
    if interval < 1:
        raise ValueError("Traction duty exceeds cycle provision")
    return dict(
        **supply,
        traction_gwh=net * 365 / 1e6,
        auxiliary_gwh=auxiliary * 365 / 1e6,
        standby_kw=standby,
        active_fleet=active,
        recovery_gwh=idle_kwh * 365 / 1e6 / BAT["charger_efficiency"],
        idle_seconds=delays,
        rotated_pack_cycles=gross * 365 / (sets * PACK),
        annual_pack_cycles=cycles,
        traction_years=interval,
        annual_mean_grid_mw=supply["annual_grid_gwh"] * 1000 / 24 / 365,
        ramp_grid_gwh=sum(
            l["rise_kwh_pair"] * n for n, l in zip(daily, lines.values(), strict=True)
        )
        * 365
        / 1e6
        / BAT["charger_efficiency"]
    )


OPEX = LOCAL["operation"]
SITE = ENERGY["solar"]


def timetable(
    line, speed, actual, matched, base_dwell, turn, bands, recovery_limit_s=None
):
    """Size stationary equipment at the shortest workable stop in a bounded search.

    For city plans allow the entire base headway for timetable rounding so
    that any faster service can reuse this layout. For a standalone opening
    use the actual rounding at each of the three modelled frequencies.
    """
    from bisect import bisect_right

    ramps = sum(r["kind"] == "ramp" for r in actual)
    stops = [line["station_chainage_km"][s] * 1000 for s in line["station_ids"]]
    loop = line["loop"]
    changes = [0] * (len(stops) - int(not loop))
    for run in matched:
        if run["kind"] == "ramp":
            leg = bisect_right(stops, run["start_m"]) - 1
            if (
                leg < 0
                or leg >= len(changes)
                or leg + 1 < len(stops)
                and stops[leg + 1] < run["end_m"] - 0.01
            ):
                raise ValueError("Platform on a transition")
            changes[leg] += 1
    rises = [max(1, ceil(x / 2)) for x in changes]
    tries = []
    for extra in BAT["dwell_extensions_s"]:
        dwell = base_dwell + extra
        seconds = sum(speed["leg_seconds"]) + dwell * (len(stops) - (0 if loop else 2))
        cycle = seconds if loop else 2 * (seconds + turn)
        timing = dict(
            circulation_s=cycle,
            speed_screen=speed,
            one_direction_running_and_dwell_s=seconds,
            dwell_s=dwell,
        )
        headroom = max(recovery_s(cycle, t) for t in bands)
        if recovery_limit_s is not None:
            if headroom > recovery_limit_s + 1e-6:
                raise ValueError("Timetable recovery beyond design interval")
            headroom = recovery_limit_s
        try:
            choice = choose(
                line,
                timing,
                ramps,
                dwell,
                turn,
                rises,
                headroom,
                short=recovery_limit_s is None,
            )
        except ChargeShortfall:
            tries.append(dict(dwell_s=dwell, clear=False, reason="Normal hot duty"))
            continue
        clear = choice["reduced_power_clear"]
        tries.append(
            dict(
                dwell_s=dwell,
                clear=clear,
                cycle_s=cycle,
                standard_margin_kwh=choice["standard_slow_margin_kwh"],
                hottest_margin_kwh=choice["slower_margin_kwh"],
                standard_usd=choice["standard_cost_usd"],
                resilient_usd=choice["resilient_cost_usd"],
                reason=(
                    "Proceed to trials" if clear else "Reduced output or lost charge"
                ),
            )
        )
        if clear:
            return timing, dict(choice, dwell_trials=tries)
    raise ChargeShortfall(("No screened charge layout", line["station_ids"][0], tries))


def network(name, net, service, lines, periods):
    n = service["fleet_trainsets"]
    supply = profile(
        name, lines, periods, len(net["stations"]), n, service["depot_allowances"]
    )
    faces = sum(x["faces"] for x in lines.values())
    kw = sum(x["faces"] * x["kw_per_face"] for x in lines.values())
    base_sites = len(set(s for x in lines.values() for s in x["standard_stations"]))
    duplicates = sum(len(x["stations"]) for x in lines.values()) - len(
        set(s for x in lines.values() for s in x["stations"])
    )
    prior_duplicates = (
        sum(len(x["standard_stations"]) for x in lines.values()) - base_sites
    )
    extra = (
        sum(x["selected_extra_usd"] for x in lines.values())
        - (duplicates - prior_duplicates) * BAT["grid_protection_per_site"]
    )
    return dict(
        **supply,
        incremental_charging_usd=extra,
        train=train(),
        lines=lines,
        frequencies=periods,
        nominal_supply_sites=len(set(s for x in lines.values() for s in x["stations"])),
        nominal_protection_sections=faces,
        departure_kw=kw,
        max_face_kw=max(x["kw_per_face"] for x in lines.values()),
        measured_safety=False,
        continuous_contact_supply_m=0,
        pantographs=0
    )


def per_km(power, train_km):
    """Attribute purchased electricity separately from train charging before solar."""
    if train_km <= 0 or not isclose(
        power["annual_grid_gwh"] + power["solar_used_gwh"], power["annual_load_gwh"]
    ):
        raise ValueError("Check annual import, solar and service quantities")
    return dict(
        grid_kwh_per_train_km_allowance=power["annual_grid_gwh"] * 1e6 / train_km,
        traction_kwh_per_train_km=power["traction_gwh"] * 1e6 / train_km,
    )


def plant(power, i):
    solar = power["pv_mwp"] * SUN["pv_per_kw"] / 1000
    storage = power["stationary_mwh"] * SUN["storage_per_kwh"] / 1000
    return solar, storage


def charger(power, sites, km, i):
    stations = power["nominal_supply_sites"]
    kw = power["departure_kw"] + sites * BAT["isolated_depot_charger_kw"]
    control = (
        stations * BAT["grid_protection_per_site"]
        + kw * BAT["network_feed_per_kw"] / BAT["charger_efficiency"]
        + km * 1000 * BAT["distribution_per_m"]
    )
    hardware = (
        kw * BAT["charger_per_kw"]
        + power["nominal_protection_sections"] * BAT["station_coupling_per_face"]
    )
    return control / 1e6, hardware / 1e6
