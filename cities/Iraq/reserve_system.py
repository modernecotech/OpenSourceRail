"""Iraq adapter for the common reserve policy. Original studies stay reproducible."""

from copy import deepcopy
from functools import lru_cache
from math import ceil, floor, fsum, isclose

import numpy as np

from engineering import operating_reserves as reserve
from engineering.station_rail.common import identity
from . import energy, factory, industrial, local_cost
from .energy import BAT, SUN
from .finance import P

CONFIG = dict(reserve.options())
PREFERRED = reserve.PREFERRED
BASE = "minimum"
M = 1e6
# Catalogue line items subject to an explicit replacement-stock trial.
CRITICAL = (
    "brake_per_bogie",
    "door",
    "hvac",
    "control",
    "drive_module",
    "motor_gear",
    "sockets",
    "wheelset",
)


def demand(power, sites, depots):
    """Reconstruct each timetable band on the same incoming meter as energy.profile."""
    train = []
    for i in range(3):
        train.append(
            sum(
                (
                    v["input_kwh_pair"]
                    + power["idle_seconds"][k][i]
                    * v["circuits"]
                    * BAT["auxiliary_kw"]
                    / 3600
                    / energy.DRIVE["battery_discharge_efficiency"]
                    / BAT["charger_efficiency"]
                )
                * power["frequencies"][k][i]
                for k, v in power["lines"].items()
            )
        )
    depots_kw = depots * SUN["depot_aux_kw"]
    stations = sites * energy.OPEX["station_aux_kw"]
    loads = tuple(
        float(
            depots_kw
            + (
                stations
                + train[
                    (
                        0
                        if hour in SUN["peak_hours"]
                        else 1 if hour in SUN["shoulder_hours"] else 2
                    )
                ]
                if hour in energy.DAY
                else stations * BAT["standby_fraction"]
            )
        )
        for hour in range(24)
    )
    if not isclose(fsum(loads) * 365 / M, power["annual_load_gwh"]):
        raise ValueError("Hourly demand does not agree with the paid service")
    return loads


@lru_cache(maxsize=256)
def dispatch(name, day, pv_kw, kwh):
    load = np.tile(day, 365)
    sun = energy.sun(name) * pv_kw
    usable = kwh * BAT["stationary_usable_share"]
    rating = kwh * SUN["storage_power_share"]
    normal = energy.shift(load, sun, usable, rating)
    poor = energy.shift(load, sun * SUN["yield_stress"], usable, rating)
    cycles = normal["buffer_out_gwh"] * M / kwh
    years = min(BAT["station_storage_years"], floor(BAT["cycles"] / max(1, cycles)))
    if years < 1:
        raise ValueError("Buffer service life below one year")
    return dict(
        **normal,
        pv_mwp=pv_kw / 1000,
        stationary_mwh=kwh / 1000,
        area_m2=pv_kw * SUN["area_m2_kw"],
        storage_kw=rating,
        annual_cycles=cycles,
        stationary_years=years,
        low_sun_fraction=poor["solar_fraction"],
        low_sun_grid_gwh=poor["annual_grid_gwh"]
    )


def solar(power, sites, depots, factor, hours):
    if not (factor >= 1 and hours >= SUN["buffer_h"]):
        raise ValueError("Reserve below installed control")
    day = demand(power, sites, depots)
    average = fsum(day) / 24
    pv = ceil(average * SUN["array_multiple"] * factor)
    storage = ceil(average * hours)
    return dispatch(power["name"], day, pv, storage)


def solar_cases(power, sites, depots):
    """Isolate energy hardware at one demand and price scope."""
    mid = CONFIG[PREFERRED]
    controls = [
        (name, x["pv_factor"], x["storage_hours"]) for name, x in CONFIG.items()
    ]
    controls[1:1] = [
        ("Storage only", 1, mid["storage_hours"]),
        (
            "Extra 10% PV",
            reserve.TRIALS["intermediate_pv_factor"],
            mid["storage_hours"],
        ),
    ]

    def installed(value):
        x = {
            k: 0.0
            for k in (
                "signalling_comms",
                "vehicles",
                "line_traction_supply",
                "brake_protection_recovery",
                "tooling_recovery",
            )
        }
        return local_cost.upfront(dict(x, grid_charging_buffers=value), 0)[
            "installed_planning_usd_m"
        ]

    start = fsum(energy.plant(power, 0))
    for label, ratio, hours in controls:
        d = solar(power, sites, depots, ratio, hours)
        pv, storage = energy.plant(d, 0)
        if label == BASE and any(not isclose(power[k], d[k], abs_tol=1e-6) for k in d):
            raise ValueError("Dispatch or energy sizing does not match the control")
        yield dict(
            configuration=label,
            pv_factor=ratio,
            hours=hours,
            **d,
            direct_increment_m=pv + storage - start,
            installed_increment_m=installed(pv + storage - start),
            energy_saving_m=(power["annual_grid_gwh"] - d["annual_grid_gwh"])
            * local_cost.TARIFF[factory.SHARED_RATE]["delivered_usd_per_kwh"],
            upkeep_increment_m=(pv + storage - start) * SUN["solar_upkeep"]
        )


def reserve_target(name, mode):
    # A spare ratio is measured against trains required at the same time.
    d = P["mobility"]
    return d["baghdad_spares"] if name == "Baghdad" and mode != BASE else d["spares"]


@lru_cache(maxsize=1024)
def former_production(sets, lines, mode):
    """Install reserve capacity for complete sets. Do not order hypothetical cars.

    Use the original 14 shop loads and queue complete cars through both checks.
    Lose a bay and a car end-test lane together in enhanced cases. Extra hired
    set-test lanes need a contract before use. Charge for equipment purchased
    now, with hire for actual work in the fleet bill.
    """
    from .delivery import inspection_queue

    trial = CONFIG[mode]
    target = ceil(sets * (1 + trial["factory_margin"]) - 1e-8)
    shop = factory.order(target, lines)
    bays_down = reserve.TRIALS["bay_down"] if mode != BASE else 0
    lanes_down = reserve.TRIALS["end_test_lane_down"] if mode != BASE else 0
    plant = {x["id"]: x for x in factory.article()[0]["resources"]}
    lanes = dict(shop["fitout_lanes"])
    window = shop["production_years"] * factory.LAND["workdays"]
    complete = floor(
        window * factory.LAND["utilisation"] / factory.LAND["assembly_days_per_car"]
    )
    n = shop["cars"]
    count = shop["assembly_bays"]
    if mode != BASE:
        count = max(count, ceil(n / complete) + bays_down)
    checks = []
    for resource, booking in shop["fitout_bookings"].items():
        hours = plant[resource]["usable_hours_per_day"]
        total = lanes[resource]
        setup = booking["setup"] / total
        if booking["hours"] > total * (window * hours - setup) + 1e-6:
            raise ValueError("Insufficient shifts at " + resource)
        checks.append(
            dict(
                resource=resource,
                setup_h=setup,
                required=total,
                per_shift=hours,
                hours=booking["hours"],
            )
        )
    (end,) = [x for x in checks if x["resource"] == "vehicle-end-test"]
    (final,) = [x for x in checks if x["resource"] == "vehicle-set-test"]

    # Even infinite car inspection lanes cannot clear a saturated set road.
    # Bound both queues and binary-search the count of car inspection lanes.
    # A second hired road uses the same shift allowance, subject to a quote.
    def queue_at(extra):
        end["required"] = lanes[end["resource"]] + extra
        return inspection_queue(checks, n, count - bays_down)

    def fit():
        nonlocal count
        for added_bays in range(3):
            if added_bays:
                count += 1
            for more in range(3):
                final["required"] = lanes[final["resource"]] + more
                if queue_at(count)["last_set_day"] > window:
                    continue
                low, high = 0, count
                while low < high:
                    middle = (low + high) // 2
                    if queue_at(middle)["last_set_day"] <= window:
                        high = middle
                    else:
                        low = middle + 1
                return low, queue_at(low)
        raise ValueError(("No bounded workshop schedule", sets, lines, mode))

    extra, queue = fit() if mode != BASE else (0, queue_at(0))
    lanes[final["resource"]] = final["required"]
    lanes[end["resource"]] = end["required"] + lanes_down
    extra_end = extra + lanes_down
    rate = factory.article()[2]["rates"][end["resource"]]
    if rate["basis"] != "units":
        raise ValueError("Price the car inspection equipment")
    floor_m2 = ceil(
        count
        * factory.CAP["assembly_bay_area_m2"]
        * factory.CAP["factory_storage_area_factor"]
    )
    return dict(
        capacity_sets=target,
        production_order=shop["configuration"],
        assembly_bays=count,
        vehicle_floor_m2=floor_m2,
        fitout_lanes=lanes,
        target_lanes=shop["fitout_lanes"],
        additional_test_lanes=extra_end,
        lost_bays=bays_down,
        lost_lanes=lanes_down,
        days=window,
        final_day=queue["last_set_day"],
        cars_per_bay=complete,
        frame_days=shop["shift_days_with_tail"],
        frame_window=shop["available_shift_days"],
        tested_resources=len(checks),
        passes_queue=queue["last_set_day"] <= window
        and shop["shift_days_with_tail"] <= shop["available_shift_days"],
    )


@lru_cache(maxsize=1024)
def stock(sets, lines, mode, *, factory_for=None):
    """Price fleet spares separately from hardware spares and factory capacity."""
    series = factory.order(sets, lines)
    if mode not in CONFIG:
        raise ValueError("Unknown reserve configuration")
    settings = CONFIG[mode]
    series = deepcopy(series)
    # Size only the production equipment for the larger comparison. Buy, service
    # and maintain the trains ordered in this tender, including their spares.
    if factory_for is not None and (type(factory_for) is not int or factory_for < sets):
        raise ValueError("Factory capacity below the ordered fleet")
    control = former_production(factory_for or sets, lines, mode)
    target = control["capacity_sets"]
    shop = factory.order(target, lines)
    campus = industrial.completion(series, shop, control, mode != BASE)
    capacity = campus["plan"]
    series.update(
        capacity_sets=target,
        production_order=shop["configuration"],
        works=campus,
        throughput_trial=capacity,
    )
    for k in ("assembly_bays", "vehicle_floor_m2", "fitout_lanes"):
        series[k] = capacity[k]
    spare = settings["critical_spares"] - factory.V["spares_share"]
    if spare < 0:
        raise ValueError("Check spare inventory")
    for q in series["prices"].values():
        vehicles = q["parts_usd"]["vehicles"]
        vehicles["spares"] += fsum(vehicles[item] for item in CRITICAL) * spare
        q["direct_usd_m"]["vehicles"] = fsum(vehicles.values()) / M
        # No foreign content or import duty assumed for local completion.
        # The original hall and production tools are credited in this bill.
        q["direct_usd_m"][industrial.BILL] = campus["bill"]["add_m"]
    series["parent_configuration"] = series["configuration"]
    series["configuration"] = identity(
        [
            series["parent_configuration"],
            target,
            shop["configuration"],
            capacity["assembly_bays"],
            capacity["fitout_lanes"],
            {
                k: campus["site"][k]
                for k in (
                    "areas",
                    "plot_m2",
                    "apron_m2",
                    "track_strip_m2",
                    "additional_plot_m2",
                    "storage_sets",
                    "storage_track_m",
                    "body_jigs",
                    "bogie_jigs",
                    "crane_cells",
                    "carriers",
                    "pack_docks",
                    "substation_blocks",
                    "installed_mva",
                    "shutdown_units",
                    "shutdown_kw",
                )
            },
            {
                r["item"]: (r["quantity"], r["unit"])
                for r in campus["bill"]["items"]
                if r["unit"] not in ("kWh", "h")
            },
            settings["critical_spares"],
            list(CRITICAL),
        ]
    )
    return series


def power_order(power, sites, depots, mode):
    if mode == BASE:
        return power
    settings = CONFIG[mode]
    d = solar(power, sites, depots, settings["pv_factor"], settings["storage_hours"])
    standby = (
        power["nominal_protection_sections"]
        * settings["spare_modules_per_face"]
        * BAT["module_kw"]
    )
    # Connected spare modules are isolated until substitution. Charge for
    # the complete installed wiring and protection but never draw twice.
    result = dict(power, **d)
    result.update(
        annual_mean_grid_mw=d["annual_grid_gwh"] * 1000 / 8760,
        operating_charger_kw=power["departure_kw"],
        spare_charger_kw=standby,
        incremental_charging_usd=power["incremental_charging_usd"]
        + standby
        * (
            BAT["charger_per_kw"]
            + BAT["network_feed_per_kw"] / BAT["charger_efficiency"]
        ),
        departure_kw=power["departure_kw"] + standby,
    )
    return result


def operations(i, power, series, km, sites, service_km):
    result = local_cost.operations(i, power, series, km, sites, service_km)
    if "works" in series:
        bill = series["works"]["bill"]
        result["annual"]["works_and_control"] += (
            bill["fixed_add_m"] * local_cost.O["fixed_upkeep"]
        )
        step = industrial.T["replacement_years"]
        result["events"] += [
            dict(year=t, scope="retained factory equipment", usd_m=bill["replace_m"])
            for t in range(step, local_cost.SYSTEM["comparison_years"], step)
        ]
    return result
