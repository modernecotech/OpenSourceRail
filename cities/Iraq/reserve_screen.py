"""Set-level service, manufacturing, land and energy evidence for a priced service."""

from math import ceil, floor, fsum, isclose
import numpy as np

from engineering import operating_reserves as reserve
from engineering.station_rail.common import identity
from . import energy, factory, local_cost, reserve_system as rs, reserve_vehicle as rv
from .finance import P
from .energy import BAT, SUN

STRESS = reserve.STRESS
M = 1e6


def station_and_grid(power, lines, sites, depots, mode):
    """Provide capacities to investigate. Simultaneous operation still needs proof."""
    tph = P["mobility"]["max_tph"]
    future = {k: [tph] * 3 for k in power["lines"]}
    active = sum(
        l["circuits"] * ceil(l["circulation_s"] / (3600 / tph))
        for l in power["lines"].values()
    )
    future_sets = active + ceil(active * rs.reserve_target(power["name"], mode) - 1e-10)
    terminal = factory.sizes(future_sets, len(lines))
    peak = max(rv.hot_day(power, sites, terminal["depots"], frequency=future)) / 1000
    added = sum(
        max(0, x["usable"] * (tph / power["frequencies"][k][0] - 1))
        for k, x in lines.items()
    )
    # Simultaneous alighting from both approaches and one delayed headway
    # in each direction are space demands, not a layout or egress approval.
    places = energy.CAR["normal_places_per_train"]
    current = {k: power["frequencies"][k][0] for k in lines}
    # Line-by-line growth. Add departures on the affected routes only.
    growth = {
        k: max(
            current[k],
            ceil(current[k] * x["peak"] * (1 + STRESS["demand_growth"]) / x["usable"]),
        )
        for k, x in lines.items()
    }
    demand_sets = sum(
        l["circuits"] * ceil(l["circulation_s"] / (3600 / growth[k]))
        for k, l in power["lines"].items()
    )
    next_sets = demand_sets + ceil(
        demand_sets * rs.reserve_target(power["name"], mode) - 1e-10
    )
    return dict(
        growth_active=demand_sets,
        growth_sets=next_sets,
        growth_max_tph=max(growth.values()),
        ultimate_land_m2=terminal["depot_m2"] + terminal["approach_m2"],
        ultimate_tph=tph,
        ultimate_active=active,
        ultimate_sets=future_sets,
        ultimate_depots=terminal["depots"],
        ultimate_peak_hour_mw=peak,
        peak_two_way_new_places=2 * added,
        full_arrival_both_sides=2 * places,
        one_delayed_headway_both_sides=2 * places,
        gate_equivalents=ceil(2 * added / P["mobility"]["gate_per_hour"]),
        ultimate_connections_accepted=False,
    )


def land_and_factory(series, lines, mode):
    expansion = factory.sizes(
        series["fleet"] * rs.CONFIG[mode]["depot_land_multiple"], lines
    )
    trial = series["throughput_trial"]
    if (
        series["works"]["plan"] != trial
        or series["production_order"] != trial["production_order"]
    ):
        raise ValueError("Factory and annual price mismatch")
    money = series["prices"][factory.BASIS]
    stock = money["parts_usd"]["vehicles"]
    critical = fsum(stock[k] for k in rs.CRITICAL)
    setting = rs.CONFIG[mode]["critical_spares"]
    plant = money["parts_usd"]["tooling_recovery"]
    # A right to future land does not pay for tracks, workshops or pointwork.
    return dict(
        factory_cars=series["cars"],
        series_id=series["configuration"],
        depots=series["depots"],
        workshops=series["maintenance_bays"],
        depot_m2=series["depot_m2"],
        access_m2=series["approach_m2"],
        land_sets=expansion["fleet"],
        reserved_depots=expansion["depots"],
        reserved_depot_m2=expansion["depot_m2"],
        reserved_access_m2=expansion["approach_m2"],
        reserved_bays=expansion["maintenance_bays"],
        reserved_approaches=expansion["approaches"],
        reserved_turnouts=expansion["turnouts"],
        reserved_track_km=expansion["storage_m"] / 1000,
        later_depot_build_m=fsum(factory.depot(expansion, 0).values()) / M
        - money["direct_usd_m"]["depots_control"],
        works_m2=series["vehicle_floor_m2"],
        assembly_bays=series["assembly_bays"],
        works_m=series["works"]["bill"]["direct_m"],
        factory_increment_m=series["works"]["bill"]["add_m"],
        factory_land_m2=series["works"]["site"]["land_m2"],
        factory_peak_kw=series["works"]["site"]["estimated_peak_kw"],
        factory_mva=series["works"]["site"]["installed_mva"],
        factory_outage_clear=series["works"]["site"]["power_after_loss"],
        parts_days_clear=series["works"]["site"]["delay_fits"],
        firm_order_day=trial["order_day"],
        series_capacity=trial["capacity_sets"],
        test_lanes=trial["fitout_lanes"]["vehicle-end-test"],
        hired_set_lanes=trial["fitout_lanes"]["vehicle-set-test"],
        assembly_day=trial["final_day"],
        window_days=trial["days"],
        queue_clear=trial["passes_queue"],
        frame_days=trial["frame_days"],
        frame_shifts=trial["frame_window"],
        critical_base_m=critical / M,
        critical_fraction=setting,
        critical_inventory_m=critical * setting / M,
        all_inventory_m=stock["spares"] / M,
        critical_extra_m=critical * (setting - factory.V["spares_share"]) / M,
        critical_enquiry_low_m=critical * reserve.TRIALS["parts_low"] / M,
        frame_hours_actual=series["frame_hours"],
        direct_hours_actual=series["direct_hours"],
    )


def line_stress(network, mode, profiles, lines, series, power):
    growth = 1 + STRESS["demand_growth"]
    lost = max(
        0, STRESS["lost_charger_modules"] - rs.CONFIG[mode]["spare_modules_per_face"]
    )
    waiting = ceil(series["fleet"] * STRESS["equipment_unavailable"] - 1e-8)
    active = power["active_fleet"]
    availability = min(1, (series["fleet"] - waiting) / active)
    for code, trial in profiles.items():
        x = lines[code]
        train = next(rv.packs())
        run = rv.circuit(trial, train, lost=lost)
        tph = trial["frequency"][0]
        service = floor(availability * tph + 1e-8)
        capacity = x["usable"] * service / tph
        load = x["peak"] * growth
        if not 0 < tph <= P["mobility"]["max_tph"] or min(x["peak"], x["usable"]) <= 0:
            raise ValueError("No peak demand or excess frequency")
        yield dict(
            network=network,
            configuration=mode,
            line=code,
            tph=tph,
            working=run["active_sets"],
            waiting_sets_network=waiting,
            available_peak_tph=service,
            initial_peak=x["peak"],
            initial_usable=x["usable"],
            initial_fraction=x["peak"] / x["usable"],
            stress_peak=load,
            stress_usable=capacity,
            growth_required_tph=ceil(load * tph / x["usable"]),
            capacity_shortfall=max(0, load - capacity),
            after_missed_departure=max(0, capacity - x["usable"] / tph),
            lost_uncovered=lost,
            motion_repeatable=run["repeatable"],
            margin_kwh=run["margin_kwh"],
            missed_charge_bound_kwh=run["missed_charge_bound_kwh"],
            dwell_s=run["dwell_s"],
            held_for_duty=not run["repeatable"] or load > capacity,
            # If the repeatable duty fails, withhold this service while a
            # failed component awaits delivery. No invented substitute service.
            supported=min(1, capacity / load) if run["repeatable"] else 0.0,
            weight=x["weight"],
        )


def screen(
    name,
    mode,
    candidate,
    identifier,
    series,
    power,
    profiles,
    lines,
    sites,
    metrics,
    renewals,
    annual_km,
    years,
    tables,
    *,
    access=None,
):
    if set(lines) != set(profiles) or power["name"] != (
        "Baghdad" if name in ("First", "Together", "Order1", "Order2") else name
    ):
        raise ValueError("Reserve candidate mismatch")
    depots = series["depots"]
    day = rs.demand(power, sites, depots)
    hot = rv.hot_day(power, sites, depots)
    load = np.tile(hot, 365)
    pv = energy.sun(power["name"]) * power["pv_mwp"] * 1000 * SUN["yield_stress"]
    outage = reserve.simultaneous(
        load,
        pv,
        power["stationary_mwh"] * 1000,
        power["storage_kw"],
        SUN["roundtrip"],
        BAT["stationary_usable_share"],
    )
    standing = reserve.protected_dispatch(
        load,
        pv,
        power["stationary_mwh"] * 1000,
        power["storage_kw"],
        SUN["roundtrip"],
        BAT["stationary_usable_share"],
    )
    continuous = reserve.protected_dispatch(
        np.tile(day, 365),
        pv / SUN["yield_stress"],
        power["stationary_mwh"] * 1000,
        power["storage_kw"],
        SUN["roundtrip"],
        BAT["stationary_usable_share"],
    )
    tables["standby"].append(
        dict(
            network=name,
            configuration=mode,
            **standing,
            routine_reserve_share=continuous["solar_share"],
            routine_grid_gwh=continuous["grid_gwh"],
            routine_clear=continuous["standing_reserve_clear"],
            import_difference_m=(standing["grid_gwh"] - outage["grid_with_floor_gwh"])
            * local_cost.TARIFF[factory.SHARED_RATE]["delivered_usd_per_kwh"],
        )
    )
    stress = list(line_stress(name, mode, profiles, lines, series, power))
    if sum(x["working"] for x in stress) != power["active_fleet"]:
        raise ValueError("Workings changed during stress")
    tables["lines"].extend(stress)
    fleet = series["fleet"]
    supplies = land_and_factory(series, len(lines), mode)
    future = station_and_grid(power, lines, sites, depots, mode)
    # Retain all interline curves when protecting a growing number of
    # depot sites. Future land does not release construction funding.
    extra_power = 0
    if access is not None:
        yard = factory.LOCAL["yard"]
        extra_power = access["grid_gwh"]
        supplies["access_m2"] += access["new_land_m2"]
        if access["land_m2"] != series["depot_m2"] + supplies["access_m2"]:
            raise ValueError("Mismatch between paid links and depot land")
        curves = len(access["contacts"])
        extra = supplies["reserved_depots"] + curves - supplies["reserved_approaches"]
        strip = yard["approach_m"] * yard["approach_width_m"]
        supplies["reserved_access_m2"] += extra * strip
        supplies["reserved_approaches"] += extra
        from .parallel import mainline_connections

        junctions = mainline_connections(supplies["reserved_depots"], curves)
        supplies["reserved_turnouts"] += junctions["connection_points"]
        more = extra * (
            yard["approach_m"] * yard["approach_usd_metre"] + yard["connection_signals"]
        )
        more += junctions["junction_usd"]
        supplies["later_depot_build_m"] += more / M - access["extra_m"]
        future["ultimate_land_m2"] += (
            future["ultimate_depots"]
            + curves
            - max(len(lines), future["ultimate_depots"])
        ) * strip
    ratio = power["annual_load_gwh"] / (power["annual_load_gwh"] + extra_power)
    capacity = fsum(x["weight"] * x["supported"] for x in stress) / fsum(
        x["weight"] for x in stress
    )
    # A 90-day disruption contains one worst-start outage. Withhold the
    # entire failed interval. No fractional operation from unserved power.
    interrupted = STRESS["outage_hours"] if outage["worst_shortfall_mwh"] > 1e-6 else 0
    days = STRESS["delivery_delay_days"]
    covered = (365 - days + (days - interrupted / energy.SHIFTS) * capacity) / 365
    tariff = local_cost.TARIFF[factory.SHARED_RATE]["delivered_usd_per_kwh"]
    addition = (
        (outage["grid_with_floor_gwh"] - power["annual_grid_gwh"]) * days / 365 * tariff
    )
    rate = local_cost.SYSTEM["discount_rate_real"]
    # Adjust for ramp in the discounted passenger-km stream; keep the
    # annual cost at full service, including unserved hours and years.
    ramp = P["ramp"]
    weights = [(1 + rate) ** -i for i in range(1, years + 1)]
    level = fsum(
        w * (ramp[t] if t < len(ramp) else 1) for t, w in enumerate(weights)
    ) / fsum(weights)
    score = reserve.value(
        metrics["installed_m"],
        metrics["operating_m"] + addition,
        renewals,
        rate,
        years,
        annual_km * level,
        covered,
    )
    rates = [x["initial_fraction"] for x in stress]
    failed = [x for x in stress if not x["motion_repeatable"]]
    stress_qty = sum(x["capacity_shortfall"] > 0 for x in stress)
    service = identity(
        [
            name,
            power["frequencies"],
            {k: v["dwell_s"] for k, v in power["lines"].items()},
            lines,
        ]
    )
    return dict(
        network=name,
        candidate=candidate,
        configuration=mode,
        service=service,
        physical_order=identifier,
        evaluation=identity([identifier, service, reserve.POLICY, metrics]),
        physical_acceptance=False,
        sites=sites,
        active=power["active_fleet"],
        fleet=fleet,
        spare=fleet - power["active_fleet"],
        stations_charged=power["nominal_supply_sites"],
        faces=power["nominal_protection_sections"],
        spare_modules=int(power.get("spare_charger_kw", 0) / BAT["module_kw"]),
        installed_charger_mw=power["departure_kw"] / 1000,
        grid_peak_mw=max(day) / 1000,
        grid_max_import_mw=power["peak_hour_grid_mw"],
        hot_peak_mw=max(hot) / 1000,
        load_gwh=power["annual_load_gwh"],
        priced_empty_grid_gwh=extra_power,
        budget_solar_share=power["solar_fraction"] * ratio,
        budget_degraded_share=power["low_sun_fraction"] * ratio,
        pv_mwp=power["pv_mwp"],
        solar_area_ha=power["area_m2"] / 1e4,
        stationary_mwh=power["stationary_mwh"],
        converter_mw=power["storage_kw"] / 1000,
        normal_share=power["solar_fraction"],
        degraded_share=power["low_sun_fraction"],
        grid_gwh=power["annual_grid_gwh"],
        spill_gwh=power["spill_gwh"],
        traction_years=power["traction_years"],
        storage_years=power["stationary_years"],
        worst_peak=max(rates),
        lines=len(stress),
        delayed_sets=stress[0]["waiting_sets_network"],
        growth_holds=stress_qty,
        charging_holds=len(failed),
        critical_line=min(stress, key=lambda x: x["margin_kwh"])["line"],
        minimum_margin_kwh=min(x["margin_kwh"] for x in stress),
        hot_demand_gwh=fsum(load) / M,
        covered_on_stress_days=capacity,
        stress_served_fraction=covered,
        stress_additional_grid_m=addition,
        service_years=years,
        paid_km_m=annual_km / M,
        land_covers_ultimate=future["ultimate_sets"] <= supplies["land_sets"],
        **future,
        **supplies,
        **outage,
        **score,
        **metrics,
    )
