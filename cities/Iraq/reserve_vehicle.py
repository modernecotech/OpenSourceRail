"""Coupled enquiries for the powered Iraq train. The passive reference is unchanged."""

from bisect import bisect_right
from functools import lru_cache
from math import ceil, floor, fsum, isclose

from cities.Baghdad.engineering.simulation import passengers, vehicle_audit
from engineering import operating_reserves as r
from engineering.station_rail.common import identity
from . import cost_check, delivery, energy, factory, girder_delivery as gd, local_cost
from .energy import CAR, BAT, SYSTEM, DRIVE, V
from .inputs import study

COUNT = CAR["cars_per_train"]
AXLES = CAR["axles_per_train"]
BASE_COOLING = delivery.SOURCES["vehicle"]["catalogue_kw_thermal"]
ETA = DRIVE["battery_discharge_efficiency"]


@lru_cache(maxsize=8)
def installed(per_car, emergency, extra_kg):
    if per_car <= 0 or emergency <= 0 or extra_kg < 0:
        raise ValueError("Check fitted mass enquiry")
    protected = SYSTEM["service_power"]
    traction = per_car * COUNT
    fitted = (
        traction * (BAT["mass_kg_per_kwh"] + BAT["cooling_kg_per_kwh"])
        + BAT["train_housing_connections_kg"]
        + max(
            0,
            emergency * BAT["mass_kg_per_kwh"]
            - 1000 * protected["battery_mass_allowance_t"],
        )
        + extra_kg * COUNT
    )
    source = energy.train()
    change = fitted - source["installed_increment_kg"]
    aged = traction * BAT["age_fraction"]
    usable = aged * BAT["depth"] * (1 - BAT["reserve_fraction"])
    useful = emergency * BAT["service_depth"] * BAT["service_age_fraction"]
    direct = (
        (traction - energy.PACK)
        * (BAT["pack_per_kwh"] + BAT["thermal_fire_enclosure_per_kwh"])
        + (emergency - BAT["service_kwh"]) * BAT["emergency_per_kwh"]
    ) * (1 + V["spares_share"])
    return dict(
        per_car_kwh=per_car,
        emergency_kwh=emergency,
        extra_hvac_kg_car=extra_kg,
        fitted_increment_kg=fitted,
        mass_change_kg=change,
        high_kg=BAT["high_kg"] + change,
        central_kg=BAT["central_kg"] + change,
        traction_kwh=traction,
        aged_kwh=aged,
        usable_kwh=usable,
        emergency_usable_kwh=useful,
        protected_margin_kwh=useful - source["emergency_required"],
        battery_increment_usd_set=direct,
        installed_hvac_mass_known=False,
        fits_existing_mass_allowance=(
            BAT["central_kg"] >= 198636 + fitted and BAT["high_kg"] >= 246036 + fitted
        ),
    )


def packs():
    yield installed(BAT["per_car_kwh"], BAT["service_kwh"], 0)
    for size in r.TRIALS["traction_kwh_per_car"]:
        for kg in r.TRIALS["hvac_extra_kg_car"]:
            yield installed(size, r.TRIALS["emergency_kwh"], kg)


@lru_cache(maxsize=320)
def cooling(dwell, ambient, humidity, rated):
    cfg, trial, *_ = passengers.source_data()
    x = passengers.cooling(
        COUNT,
        CAR["normal_places_per_train"],
        ambient,
        dwell,
        cfg,
        trial,
        dict(
            assumed_cooling_kw_per_car=2 * rated,
            outdoor_relative_humidity=humidity / 100,
        ),
    )
    want = x["required_cooling_kw_thermal"]
    output = x["trial_derated_cooling_kw_thermal"]
    unit = output / (2 * COUNT)
    electric = x["non_hvac_kw"] + x["fan_kw"] + output / x["cop"]
    return dict(
        ambient_c=ambient,
        relative_humidity_pct=humidity,
        dwell_s=dwell,
        rated_kw_thermal_per_unit=rated,
        required_kw=want,
        available_kw=output,
        normal_margin_kw=output - want,
        one_out_kw=output - unit - want,
        failed_car_margin_kw=unit - want / COUNT,
        minimum_unit_kw=want * rated / output,
        electrical_at_limit_kw=electric,
        required_aux_kw=x["thermal_target_auxiliary_kw"],
        fitted_price_verified=False,
        coupled_cooling_verified=False,
    )


def civil_and_drive(train):
    """Recompute the actual family. Hold stock, including any changed prestress."""
    high = train["high_kg"]
    case = gd.family.evaluate_high_load(
        route_km=gd.SPAN / 1000,
        selected_family="U",
        selected_span_m=gd.SPAN,
        high_train_mass_kg=high,
    )
    (stock,) = (
        x for x in case["rows"] if x["shared_pier"] and x["section"]["depth_m"] == 1.55
    )
    axles = case["load_cases"]["high"]["axle_kg_per_car"]
    if not isclose(COUNT * fsum(axles), high):
        raise ValueError("Axles and body do not match")
    cap = stock["support"]
    base = gd.handling_stock(1)
    b = base["support"]
    width, depth = b["footing_width_m"], b["footing_depth_m"]
    pitch = SYSTEM["station_geometry"]["straight_track_centre_spacing_m"]
    strength = local_cost.CONCEPT["pier"]["soil_pressures_kpa"][1]
    column = (
        (
            b["concrete_m3"]
            - width**2 * depth
            - b["cap_cross_track_m"] * b["cap_along_track_m"] * b["cap_depth_m"]
        )
        / local_cost.CONCEPT["pier"]["column_height_m"]
    ) ** 0.5
    station = cost_check.pressure(stock, pitch, width, depth, column)
    material = (
        local_cost.concrete(local_cost.MIX)
        + local_cost.STEEL * local_cost.MIX["rebar_t_per_m3"][0]
    )
    trial = cost_check.foundation_trial(stock, pitch, strength, column, 1, material)
    actions = stock["actions"]
    v = CAR["speed_cap_kmh"] / 3.6
    grade = DRIVE["adverse_grade"]
    gravity = grade * 9.81
    force = high * (BAT["acceleration_m_s2"] + gravity + BAT["rolling_m_s2"]) / 1000
    required = force * v * DRIVE["traction_rating_margin"]
    electrical = required / DRIVE["traction_efficiency"]
    channels = AXLES - 1
    discharge = (electrical + BAT["hot_auxiliary_kw"]) / ETA
    brake = high * (BAT["acceleration_m_s2"] + gravity) / 1000
    coast = vehicle_audit.stop(v, r.TRIALS["brake_delay_s"], gravity, high, 0, brake)
    available = 2 * COUNT - 1
    if abs(coast["work_energy_residual_kwh"]) > 1e-6:
        raise ValueError("Braking energy residual")
    lowered = high - max(axles)
    return dict(
        train,
        civil_id=stock["physical_id"],
        max_axle_t=max(axles) / 1000,
        grade=grade,
        speed_kmh=CAR["speed_cap_kmh"],
        motor_kw_axle=V["motor_kw_per_axle"],
        motor_margin_one_out_kw=channels * V["motor_kw_per_axle"] - required,
        converter_derating_one_out=1
        - electrical / (channels * V["converter_kva_per_axle"] * 0.90),
        conversion_heat_kw_axle=(electrical - required) / AXLES,
        battery_draw_kw=discharge,
        discharge_c=discharge / train["aged_kwh"],
        drive_lost_margin_kn=lowered * vehicle_audit.G * DRIVE["low_adhesion_mu"] / 1000
        - (BAT["acceleration_m_s2"] + vehicle_audit.G * grade + BAT["rolling_m_s2"])
        * high
        / 1000
        * DRIVE["adhesion_force_margin"],
        brake_kn_each=brake / available,
        comparator_kn=vehicle_audit.MODULE_COMPARATOR_KN,
        stop_m=coast["stop_distance_m"],
        rail_energy_kwh_each=coast["rail_dissipation_kwh"] / available,
        rail_peak_kw_each=brake * coast["build_up_entry_speed_m_s"] / available,
        bearing_kn=actions["peak_bearing_kn"],
        bottom_mpa=actions["service_top_bottom_compression_mpa"][-1],
        strands=actions["strand_count"],
        route_footing_width_m=cap["footing_width_m"],
        route_kpa=cap["peak_soil_kpa"],
        control_station_min=station["minimum_kpa"],
        control_station_peak=station["peak_kpa"],
        station_footing_trial_m=trial["width_m"],
        ground_trial_kpa=strength,
        pressure_screen_only=True,
        physical_acceptance=False,
    )


def movements(name, power, opening=None):
    """Read the ordered physical stops. Confirm every selected dwell and rise."""
    if opening:
        from .first_routes import load_survey

        case = load_survey()["cases"][name]
        service = opening["service"]
    else:
        data = study(power["name"])
        case = data["geography"]["cases"]["extended"]
        service = data["systems"]["service"]
    profiles = {}
    for key, duty in power["lines"].items():
        line = case["net"]["lines"][key]
        speed = service["rolling_stock_lines"][key]["speed_screen"]
        turn = service["terminal_turnback_s"]
        loop = line["loop"]
        ids = line["station_ids"]
        stops = [line["station_chainage_km"][k] * 1000 for k in ids]
        transitions = [0] * (len(ids) - int(not loop))
        for run in case["profile"][key]["runs"]:
            if run["kind"] == "ramp":
                leg = bisect_right(stops, run["start_m"]) - 1
                if not 0 <= leg < len(transitions):
                    raise ValueError("Ramp outside stop sequence")
                transitions[leg] += 1
        rises = [max(1, ceil(n / 2)) for n in transitions]
        if not isclose(
            sum(transitions) * energy.climb(BAT["central_kg"]), duty["rise_kwh_pair"]
        ) or set(duty["stations"]) - set(ids):
            raise ValueError("Different rises or charger positions")
        profiles[key] = dict(
            line=line,
            speed=speed,
            turn=turn,
            rises=rises,
            ramps=sum(transitions),
            charger_positions={ids.index(s) for s in duty["stations"]},
            duty=duty,
            frequency=power["frequencies"][key],
        )
        trial = circuit(profiles[key], next(packs()))
        for k, measured in (
            ("circulation_s", trial["seconds"]),
            ("slower_margin_kwh", trial["design_margin_kwh"]),
            ("pack_kwh_pair", trial["normal_kwh_pair"]),
            ("gross_discharge_kwh_pair", trial["gross_kwh_pair"]),
            ("reduced_missed_bound_kwh", trial["design_lost_kwh"]),
        ):
            if not isclose(duty[k], measured, abs_tol=1e-6):
                raise ValueError((name, key, k, duty[k], measured))
    return profiles


def circuit(profile, train, *, dwell=None, lost=0, extra_s=0, regen=True):
    """Compute both directions leg by leg. Hot screen retains the climb bound.

    Rounding allowance on the published headway and actual service rounding
    are reported separately. A failed steady-state cycle has no valid bound
    for missing another charge.
    """
    line, speed, duty = (profile[k] for k in ("line", "speed", "duty"))
    ids = line["station_ids"]
    loop, turn = line["loop"], profile["turn"]
    dwell = duty["dwell_s"] if dwell is None else dwell
    seconds = fsum(speed["leg_seconds"]) + dwell * (len(ids) - (0 if loop else 2))
    total = seconds if loop else 2 * (seconds + turn)
    headroom = max(energy.recovery_s(total, t) for t in profile["frequency"])
    hold = headroom if dwell != duty["dwell_s"] else duty["max_rounding_s"]
    if hold < headroom - 1e-6:
        raise ValueError("Unpriced timetable rounding")
    kw = duty["kw_per_face"]
    if not 0 <= lost < duty["modules"] or extra_s < 0:
        raise ValueError("Invalid equipment outage")
    paths = []
    lift = energy.climb(train["central_kg"]) * profile["ramps"]
    normal = gross = lift
    for reverse in (False, True):
        series = []
        for j, (km, t, kinetic) in enumerate(
            zip(
                speed["rolling_km"],
                speed["leg_seconds"],
                speed["kinetic_j_per_kg"],
                strict=True,
            )
        ):
            end = j if reverse else (j + 1) % len(ids)
            terminal = not loop and end in (0, len(ids) - 1)
            stop = turn if terminal else dwell
            window = (
                stop
                - BAT["terminal_margin_seconds" if terminal else "connection_seconds"]
            )
            hot, no_regen = energy.draw(
                train["high_kg"], km, t, kinetic, stop, BAT["hot_auxiliary_kw"]
            )
            demand = (hot if regen else no_regen) + profile["rises"][j] * energy.climb(
                train["high_kg"]
            )
            use, full = energy.draw(
                train["central_kg"], km, t, kinetic, stop, BAT["auxiliary_kw"]
            )
            normal += use if regen else full
            gross += full
            pulse = (
                max(0, window - BAT["unplanned_isolation_s"] - extra_s)
                * kw
                * BAT["reduced_power_fraction"]
                / 3600
                if end in profile["charger_positions"]
                else 0
            )
            series.append((demand, pulse))
        paths.append(series[::-1] if reverse else series)
    if not loop:
        paths = [paths[0] + paths[1]]

    def check(idle):
        reserve = idle * BAT["hot_auxiliary_kw"] / 3600 / ETA
        margins = []
        bounds = []
        for path in paths:
            need, supply = zip(*path)
            if lost:
                # Lose one module on the largest pulse on this circuit.
                index = supply.index(max(supply))
                supply = list(supply)
                supply[index] *= 1 - lost / duty["modules"]
            margin = fsum(supply) - fsum(need) - reserve
            margins.append(margin)
            deficit = energy.maximum_excursion(need, supply)
            if deficit is not None and margin >= 0:
                bounds.append(deficit + max(supply) + reserve)
        return min(margins), max(bounds) if len(bounds) == len(paths) else None

    margin, lost_charge = check(headroom)
    design, miss = check(hold)
    return dict(
        seconds=total,
        dwell_s=dwell,
        operating_modules=kw / BAT["module_kw"] - lost,
        active_sets=len(paths) * ceil(total / (3600 / profile["frequency"][0])),
        normal_kwh_pair=normal,
        gross_kwh_pair=gross,
        charge_c=kw / train["aged_kwh"],
        design_margin_kwh=design,
        design_lost_kwh=miss,
        rounding_s=headroom,
        margin_kwh=margin,
        missed_charge_bound_kwh=lost_charge,
        repeatable=(
            lost_charge is not None
            and lost_charge <= train["usable_kwh"]
            and kw <= train["aged_kwh"] * BAT["maximum_charge_c"]
        ),
    )


def hot_day(power, sites, depots, *, frequency=None, train=None):
    """Sustained hot-day load. Retain actual grades and all recovery time.

    Separate the time-based auxiliaries from pack energy. Remaining motion,
    rise and recovery terms are all linear in mass in the original evaluator.
    """
    frequency = frequency or power["frequencies"]
    high = (train or next(packs()))["high_kg"]
    seconds_per_kwh = 3600 * ETA
    demand = [0.0] * 3
    for k, x in power["lines"].items():
        seconds = x["circulation_s"] * x["circuits"]
        movement = x["pack_kwh_pair"] - seconds * BAT["auxiliary_kw"] / seconds_per_kwh
        if movement <= 0:
            raise ValueError("Empty motion duty")
        for j, tph in enumerate(frequency[k]):
            time = seconds + x["circuits"] * energy.recovery_s(x["circulation_s"], tph)
            hot = (
                movement * high / BAT["central_kg"]
                + time * BAT["hot_auxiliary_kw"] / seconds_per_kwh
            )
            demand[j] += hot * tph / BAT["charger_efficiency"]
    station = sites * energy.OPEX["station_aux_kw"]
    supply = depots * energy.SUN["depot_aux_kw"]
    return tuple(
        supply
        + (
            station
            + demand[
                (
                    0
                    if i in energy.SUN["peak_hours"]
                    else 1 if i in energy.SUN["shoulder_hours"] else 2
                )
            ]
            if i in energy.DAY
            else station * BAT["standby_fraction"]
        )
        for i in range(24)
    )
