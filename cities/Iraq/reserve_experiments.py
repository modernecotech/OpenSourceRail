"""Bounded coupled comparisons. The alternative sets have no purchase authority."""

from collections import defaultdict
from math import ceil, floor, fsum, isclose

from engineering import operating_reserves as reserve
from engineering.station_rail.common import identity
from . import (
    energy,
    factory,
    first_cash,
    installation,
    local_cost,
    mobility,
    reserve_system as rs,
    reserve_vehicle as rv,
)
from .energy import BAT, SUN
from .finance import P
from .feeder_inputs import OPENINGS, ORDERS

M = 1e6


def vehicle_series(tables, order, trials):
    """Keep the installed generator, converter and station hardware fixed.

    Carry new battery mass through the actual leg energy. Occupy extra time
    for a longer stop. Allow full idle duty in the timetable. This is an
    incremental supply estimate. HVAC, running gear, new structural details,
    control changes and an awkward depot expansion remain open.
    """
    base = order["delivery"]["supply"]
    profiles = rv.movements("Order1", base)
    terms = order["rates"][factory.BASIS]
    discount = local_cost.SYSTEM["discount_rate_real"]
    for x in trials:
        for state in ("fixed", "longer stops"):
            challenge = state == "longer stops"
            lines = {}
            active = gross = 0
            worst = []
            no_regen = []
            for code, p in profiles.items():
                duty = p["duty"]
                dwell = (
                    reserve.TRIALS["baghdad_dwell_s"][code]
                    if challenge
                    else duty["dwell_s"]
                )
                kw = dict(
                    dwell=dwell,
                    extra_s=reserve.TRIALS["isolation_extra_s"] if challenge else 0,
                )
                trial = rv.circuit(p, x, **kw)
                stopped = rv.circuit(p, x, regen=False, **kw)
                worst.append(trial["margin_kwh"])
                no_regen.append(stopped["margin_kwh"])
                lines[code] = trial
                active += trial["active_sets"]
                for f, hours in zip(p["frequency"], (4, 8, 6), strict=True):
                    idle = energy.recovery_s(trial["seconds"], f) * duty["circuits"]
                    gross += (
                        hours
                        * f
                        * (
                            trial["gross_kwh_pair"]
                            + idle * BAT["auxiliary_kw"] / 3600 / rv.ETA
                        )
                    )
                tables["retiming"].append(
                    dict(
                        timetable=state,
                        line=code,
                        per_car_kwh=x["per_car_kwh"],
                        extra_hvac_kg_car=x["extra_hvac_kg_car"],
                        zero_regen_margin_kwh=stopped["margin_kwh"],
                        **trial,
                    )
                )
            fleet = active + ceil(
                active * rs.reserve_target("Baghdad", rs.PREFERRED) - 1e-9
            )
            extra = fleet - order["fleet"]
            series = rs.stock(fleet, len(lines), rs.PREFERRED)
            km_year = order["delivery"]["train_km_year"]
            use = gross * 365 / (active * x["traction_kwh"])
            interval = min(BAT["calendar_years"], floor(BAT["cycles"] / use))
            depots = series["depots"]
            loads = []
            for hour in range(24):
                q = depots * SUN["depot_aux_kw"]
                station = order["sites"] * energy.OPEX["station_aux_kw"]
                q += station * (1 if hour in energy.DAY else BAT["standby_fraction"])
                if hour in energy.DAY:
                    band = (
                        0
                        if hour in SUN["peak_hours"]
                        else 1 if hour in SUN["shoulder_hours"] else 2
                    )
                    for code, p in profiles.items():
                        f = p["frequency"][band]
                        trial = lines[code]
                        idle = (
                            energy.recovery_s(trial["seconds"], f)
                            * p["duty"]["circuits"]
                        )
                        q += (
                            (
                                trial["normal_kwh_pair"]
                                + idle * BAT["auxiliary_kw"] / 3600 / rv.ETA
                            )
                            * f
                            / BAT["charger_efficiency"]
                        )
                loads.append(q)
            power = rs.dispatch(
                "Baghdad",
                tuple(loads),
                base["pv_mwp"] * 1000,
                base["stationary_mwh"] * 1000,
            )
            modified = dict(base, **power)
            modified["traction_years"] = interval
            current = rs.operations(
                0, modified, series, order["km"], order["sites"], km_year
            )
            parts = current["scope"]
            direct = {k: v - terms["build"][k] for k, v in parts.items()}
            direct["vehicles"] += fleet * x["battery_increment_usd_set"] / M
            labour = installation.allowance(
                order["delivery"]["quantities"],
                series,
                modified,
                order["delivery"]["workforce"],
            )
            direct[installation.BILL] = (
                labour["direct_m"] - terms["build"][installation.BILL]
            )

            def price_scope(change):
                from .inputs import export_lines

                scope = dict(
                    signalling_comms=0.0, brake_protection_recovery=0.0, **change
                )
                raw = local_cost.upfront(scope, 0)
                package = fsum(i["included"] for i in export_lines(raw))
                return (
                    raw["installed_planning_usd_m"]
                    + package * P["uk_share"] * P["uk_uplift"]
                )

            added = price_scope(direct)
            annual = fsum(v - terms["upkeep"][k] for k, v in current["annual"].items())
            # Separate pack renewal cross-over. Other changed commercial
            # and civil duties have no verified prices.
            from .raises import YEARS_BUILD

            life = P["years"] - (
                order["programme_bid"]["completion"] // 12
                if "programme_bid" in order
                else YEARS_BUILD
            )

            def packs(n, per_car, backup, step):
                return (
                    n
                    / M
                    * fsum(
                        (
                            rv.COUNT
                            * per_car
                            * (
                                BAT["pack_per_kwh"]
                                + BAT["thermal_fire_enclosure_per_kwh"]
                            )
                            * int(age % step == 0)
                            + backup
                            * BAT["emergency_per_kwh"]
                            * int(age % BAT["emergency_years"] == 0)
                        )
                        / (1 + discount) ** age
                        for age in range(1, life + 1)
                    )
                )

            old = packs(
                order["fleet"],
                BAT["per_car_kwh"],
                BAT["service_kwh"],
                base["traction_years"],
            )
            estimate = added * (
                1 + P["handback_share"] / (1 + discount) ** life
            ) + annual * fsum((1 + discount) ** -y for y in range(1, life + 1))

            def cost(age):
                return (
                    estimate
                    + packs(fleet, x["per_car_kwh"], x["emergency_kwh"], age)
                    - old
                )

            if (
                x["per_car_kwh"] == BAT["per_car_kwh"]
                and not challenge
                and not (
                    isclose(base["annual_load_gwh"], power["annual_load_gwh"])
                    and isclose(cost(interval), 0, abs_tol=1e-6)
                    and isclose(use, base["annual_pack_cycles"])
                )
            ):
                raise ValueError("Revised fleet changed its own reference")
            tables["battery-service"].append(
                dict(
                    configuration=identity(
                        [order["reserve_id"], x, lines, series["configuration"]]
                    ),
                    timetable=state,
                    per_car_kwh=x["per_car_kwh"],
                    emergency_kwh=x["emergency_kwh"],
                    extra_hvac_kg_car=x["extra_hvac_kg_car"],
                    minimum_margin_kwh=min(worst),
                    lost_regen_margin_kwh=min(no_regen),
                    active=active,
                    fleet=fleet,
                    extra=extra,
                    charge_clear=all(v["repeatable"] for v in lines.values()),
                    annual_gwh=power["annual_load_gwh"],
                    grid_gwh=power["annual_grid_gwh"],
                    solar_share=power["solar_fraction"],
                    cycles=use,
                    lifetime_years=interval,
                    installed_increment_m=added,
                    operations_increment_m=annual,
                    partial_life_delta_m=cost(interval),
                    partial_same_age_delta_m=cost(base["traction_years"]),
                    physical_acceptance=False,
                    full_installed_cost_m=None,
                )
            )


def enquiries(tables, first, cases, available):
    trains = list(rv.packs())
    for train in trains:
        tables["mechanical"].append(rv.civil_and_drive(train))
    first_order = available[rs.PREFERRED][0][0]
    vehicle_series(tables, first_order, trains)
    for name, group in cases.items():
        x = group[rs.PREFERRED]
        if name in ORDERS:
            supply = available[rs.PREFERRED][0][ORDERS.index(name)]["delivery"][
                "supply"
            ]
        elif name in OPENINGS:
            from .reserve_cases import EARLY

            opening = first["candidate"][name]
            supply = first_cash.sized_account(opening, EARLY)["supply"]
        else:
            supply = rv.study(name)["systems"]["power"]
        profiles = rv.movements(name, supply, opening if name in OPENINGS else None)
        if name not in (*ORDERS, *OPENINGS):
            active = {
                v["line"]: v["tph"]
                for v in tables["lines"]
                if v["configuration"] == rs.PREFERRED and v["network"] == name
            }
            for k, v in profiles.items():
                v["frequency"] = [active[k]] * 3
        for k, p in profiles.items():
            for train in trains:
                trial = rv.circuit(p, train)
                tables["battery-lines"].append(
                    dict(
                        network=name,
                        line=k,
                        base_id=x["physical_order"],
                        per_car_kwh=train["per_car_kwh"],
                        extra_hvac_kg_car=train["extra_hvac_kg_car"],
                        **trial,
                    )
                )
        dwell = max(p["duty"]["dwell_s"] for p in profiles.values())
        temperature = max(
            row[1] for row in energy.climate()["areas"][supply["name"]]["hourly"]
        )
        for label, c in (
            ("design", reserve.STRESS["ambient_c"]),
            ("weather maximum", temperature),
        ):
            for humidity in reserve.TRIALS["humidity_pct"]:
                for rated in (rv.BASE_COOLING, *reserve.TRIALS["hvac_kw_per_unit"]):
                    tables["cooling"].append(
                        dict(
                            network=name,
                            weather=label,
                            **rv.cooling(dwell, c, humidity, rated),
                        )
                    )
