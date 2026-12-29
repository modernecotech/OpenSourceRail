"""Demand first. Provisional service and incremental cost, with unchanged alignments."""

import json
from math import ceil, isclose
from .finance import P, PROFILE, fare, priced
from .inputs import IQ, study, budgets
from .survey import CITIES, REGION, A
from .construction import CONTROL
from . import factory, energy, local_cost, reserve_system

D = P["mobility"]


def city_inputs(r, files):
    name = r["name"]
    d = study(name)
    if d["study_id"] != r["evaluation"]:
        raise ValueError("Mixed service candidate")
    if D["destination_radius_m"] != A["walk_m"]:
        raise ValueError("Regenerate street catchments")
    population = 0
    for n in (CITIES if name == REGION else [name]):
        path = IQ / n / "city.json"
        files.add(path)
        population += json.loads(path.read_bytes())["city"]["population"]
    # Population proxies may already include outlying districts. Report the
    # street reach separately, never add it to the catalogue population.
    active = d["geography"]["cases"]["extended"]
    net = active["net"]
    access = active["access"]
    s = d["systems"]["service"]
    services = []
    for k, x in s["rolling_stock_lines"].items():
        line = net["lines"][k]
        services.append(
            dict(
                code=k,
                km=x["route_km"],
                gaps=x["station_calls"] - int(not line["loop"]),
                minutes=x["circulation_s"] / 60,
                circuits=2 if line["loop"] else 1,
                active=x["active_trainsets"],
                tph=3600 / s["directional_headway_s"],
                places=s["nominal_places_per_hour_direction"]
                * s["directional_headway_s"]
                / 3600,
                train_km=x["running_train_km_day"] * 365,
                destinations=access["line_destinations"][k],
                calls=x["station_calls"],
                through_villages=k in d["geography"]["detail"].get("joins", {}),
            )
        )
    return dict(
        name=name,
        population=population,
        mapped=access["mapped"],
        near=access["near"],
        walk_population=access["people"],
        services=services,
        fleet=r["fleet"],
    )


def prepare_travel(rows, detail, files):
    for r in rows:
        r["travel"] = [city_inputs(r, files)]
        if r["name"] == REGION and r["fleet"] != detail["fleet"]:
            raise ValueError("Separate fleet in regional plan")


def allocate(r):
    """Linked journeys per day before the distance premium and collection losses."""
    n = r["name"]
    year = P["automation"]["start_year"] + r["build"]
    share = (
        D["regional_share"]
        if n == REGION
        else D["baghdad_share"] if n == "Baghdad" else D["rail_share"]
    )
    visits = D["regional_visitors"] if n == REGION else D["visitors"]
    urban = {}
    population = 0
    for group in r["travel"]:
        opening = group["population"] * (1 + D["growth"]) ** (year - D["base_year"])
        population += opening
        access = 1 - D["destination_weight"] * (
            1 - group["near"] / max(1, group["mapped"])
        )
        urban[group["name"]] = (
            opening
            * D["journeys"]
            * D["reach"]
            * access
            * share
            * (1 + D["induced"])
            * (1 + visits)
        )
    return population, share, urban


def baghdad_pattern(role):
    """A directional commuter peak switches ends, the orbital stays busy longer."""
    trial = D["baghdad_loads"]
    if role == "orbital":
        return (
            trial["ring_shoulder"],
            trial["ring_quiet"],
            trial["ring_reverse"],
            trial["ring_mean_section"],
        )
    if role not in ("through", "urban-gap"):
        raise ValueError("Check the passenger profile for " + role)
    return (
        D["shoulder_load"],
        D["quiet_load"],
        trial["commuter_reverse"] if role == "through" else D["reverse"],
        D["section"],
    )


def planning_scale(r):
    if r["name"] != "Baghdad":
        return 1.0
    # The former 23% share defines a reproducible unit for the market. The
    # daily target already includes suburban and minibus-linked journeys.
    first_rate = P["commercial"]["km_prices"][0]
    return scale_for(plan(r, 1, directional=False), first_rate, D["baghdad_paid_daily"])


def plan(
    r,
    scale=None,
    *,
    concentrated=False,
    connections=None,
    directional=True,
    reserve=None,
    provision=None,
):
    """Size all priced additions against the same routes and peak workings."""
    if provision is None:
        provision = reserve_system.PREFERRED if directional else reserve_system.BASE
    if reserve is None:
        reserve = reserve_system.reserve_target(r["name"], provision)
    if not D["spares"] <= reserve <= 1:
        raise ValueError("Spare fleet outside the operating trial")
    if scale is None:
        scale = planning_scale(r)
    if scale <= 0:
        raise ValueError("Invalid demand scale")
    if (
        not 0 < D["reach"] <= 1
        or not 0 < D["section"] <= 1
        or not 0 <= D["destination_weight"] <= 1
        or not 0 <= D["long_boarding_fraction"] <= 1
        or D["spares"] != CONTROL["spare_fraction"]
    ):
        raise ValueError("Invalid mobility fractions")
    row = priced(r)
    bid = row["bid"]
    population, share, urban = allocate(r)
    if not 0 < share * scale <= 1 or population <= 0:
        raise ValueError("Demand exceeds the market")
    # When pickup locations are known, allocate only the walk market by
    # city weights. Each added gross linked journey enters at its station.
    connections = {} if connections is None else connections
    lines = {x["code"] for g in r["travel"] for x in g["services"]}
    walk = sum(urban.values()) * scale - sum(connections.values())
    if connections and (
        len(r["travel"]) != 1
        or not set(connections) <= lines
        or any(v < 0 for v in connections.values())
        or not walk > 0
    ):
        raise ValueError("Feeder trips outside railway service")
    service = []
    markets = []
    fleet = works = vehicles = operating = 0
    extra_hours = 18 - D["peak_hours"] - D["shoulder_hours"]
    hours = (
        D["peak_hours"]
        + D["shoulder_hours"] * D["shoulder_load"]
        + extra_hours * D["quiet_load"]
    )
    direction_hours = hours * (1 + D["reverse"])
    roles = {}
    if r["name"] == "Baghdad" and directional:
        net = study("Baghdad")["geography"]["cases"]["extended"]["net"]
        roles = {k: line["service_role"] for k, line in net["lines"].items()}
    for g in r["travel"]:
        lines = g["services"]
        # A weight of 20% means 20% of the passenger allocation reflects
        # mapped activity. Counting every feature as another 20% premium
        # makes the split depend on how densely individual shops are tagged.
        mix = D["destination_weight"]
        physical = [(x["calls"] * x["km"]) ** 0.5 for x in lines]
        places = sum(x["destinations"] for x in lines)
        weights = (
            [
                (1 - mix) * p / sum(physical) + mix * x["destinations"] / places
                for x, p in zip(lines, physical, strict=True)
            ]
            if places
            else physical
        )
        if concentrated:
            weights = [
                p * (1 + mix * x["destinations"] / x["calls"])
                for x, p in zip(lines, physical, strict=True)
            ]
        part = []
        for l, w in zip(lines, weights):
            daily = urban[g["name"]] * scale * w / sum(weights)
            if connections:
                daily = walk * w / sum(weights) + connections.get(l["code"], 0)
            gaps = l["gaps"]
            fraction = min(0.35, D["max_boarding_km"] / l["km"])
            if l["through_villages"]:
                longer = D["long_boarding_fraction"]
                fraction = (1 - longer) * fraction + longer * min(
                    0.35, D["long_boarding_km"] / l["km"]
                )
            stops = max(1, gaps * fraction) * PROFILE["boardings_per_linked_trip"]
            # The only section is both the mean and the busiest section.
            section = 1.0 if gaps == 1 else D["section"]
            peak = daily * stops / gaps / (direction_hours * section)
            uniform_peak = peak
            if roles:
                shoulder, quiet, reverse, spread = baghdad_pattern(roles[l["code"]])
                pattern_hours = (
                    D["peak_hours"]
                    + D["shoulder_hours"] * shoulder
                    + extra_hours * quiet
                )
                alternate = (
                    daily * stops / gaps / (pattern_hours * (1 + reverse) * spread)
                )
                peak = max(peak, alternate)
            usable = l["places"] * 0.85 * 0.99
            tph = max(l["tph"], ceil(peak / usable))
            # Each direction of a ring has an independent circulation.
            active = max(l["active"], l["circuits"] * ceil(l["minutes"] * tph / 60))
            km = l["train_km"] * tph / l["tph"]
            part.append(
                dict(
                    group=g["name"],
                    line=l["code"],
                    destinations=l["destinations"],
                    daily=daily,
                    peak=peak,
                    common_profile_peak=uniform_peak,
                    passenger_pattern=roles.get(l["code"], "standard"),
                    usable=usable * tph,
                    original_tph=l["tph"],
                    cycle_minutes=l["minutes"],
                    circuits=l["circuits"],
                    original_active=l["active"],
                    places=l["places"],
                    original_train_km=l["train_km"],
                    calls=l["calls"],
                    route_km=l["km"],
                    tph=tph,
                    seconds=3600 / tph,
                    active=active,
                    train_km=km,
                    gaps=gaps,
                )
            )
            m = dict(trips=daily * 365, stops=stops, km=stops * l["km"] / gaps)
            markets.append(m)
        ratio = max(
            0, sum(x["train_km"] for x in part) / sum(x["train_km"] for x in lines) - 1
        )
        active = sum(x["active"] for x in part)
        new = g["fleet"] + ceil(
            (active - sum(x["active"] for x in lines)) * (1 + D["spares"])
        )
        # Preserve the order already priced, including its integer spare
        # rounding, and buy any extra sets needed for the new reserve.
        new = max(new, active + ceil(reserve * active - 1e-10))
        fleet += new
        for x in part:
            x["group_fleet"] = new
            x["original_group_fleet"] = g["fleet"]
        service.extend(part)
    if len(service) != r["lines"] or not isclose(
        sum(m["trips"] for m in markets), sum(urban.values()) * scale * 365
    ):
        raise ValueError("Service allocation mismatch")
    original_hours = sum(
        x["fraction_of_service_hours"] * x["peak_flow_fraction"] * 18
        for x in PROFILE["time_profile"]
    )
    original_peak_entries = r["trips"] / 365 / original_hours
    extra_entries = max(0, sum(urban.values()) * scale / hours - original_peak_entries)
    gates = ceil(extra_entries / D["gate_per_hour"])
    (group,) = r["travel"]
    sys = study(group["name"])["systems"]
    duties = {x["line"]: [x["tph"]] * 3 for x in service}
    if set(duties) != set(sys["power"]["lines"]):
        raise ValueError("Different service and energy circuits")
    series = (
        reserve_system.stock(fleet, r["lines"], provision)
        if directional
        else factory.order(fleet, r["lines"])
    )
    power = energy.profile(
        r["name"], sys["power"]["lines"], duties, r["sites"], fleet, series["depots"]
    )
    power = dict(sys["power"], **power, frequencies=duties)
    power = reserve_system.power_order(power, r["sites"], series["depots"], provision)
    km = sum(x["train_km"] for x in service)
    power.update(energy.per_km(power, km))
    if power["active_fleet"] != sum(x["active"] for x in service):
        raise ValueError("Traction and service rotations differ")
    from . import installation

    field = (
        installation.allowance(sys["quantities"], series, power, sys["workforce"])
        if directional
        else None
    )
    repriced = {}
    for i, key in enumerate(factory.CASES):
        control = sys["cost_cases"][key]
        full = reserve_system.operations(i, power, series, r["km"], r["sites"], km)
        direct = dict(control["direct_scope_usd_m"], **full["scope"])
        add = local_cost.increased_service(direct, ratio, i) + gates * D["gate_usd_m"]
        direct["circulation_and_controls"] = add
        if field:
            direct[installation.BILL] = field["direct_m"]
            full["events"] += field["events"]
        annual = dict(control["annual_operations_usd_m"], **full["annual"])
        annual["additional_circulation"] = add * D["gate_upkeep"]
        unchanged = [
            e for e in control["renewals"] if e not in control["renewal_series"]
        ]
        renewal = (
            unchanged
            + full["events"]
            + [
                dict(
                    year=15,
                    scope="extra station and interlocking equipment",
                    usd_m=add * D["renewal_fraction"],
                )
            ]
        )
        repriced[key] = dict(
            **local_cost.upfront(direct, i),
            annual_operations_total_usd_m=sum(annual.values()),
            annual_operations_usd_m=annual,
            renewals=renewal,
            plant_usd_m=full["plant_usd_m"],
            yard_rent_removed_usd_m=control["yard_rent_removed_usd_m"],
        )
        vehicles += direct["vehicles"] - control["direct_scope_usd_m"]["vehicles"]
    revised = budgets(dict(cost_cases=repriced), r["build"])[factory.BASIS]
    works = revised["capital"] - bid["capital"] - vehicles
    operating = revised["opex"] - bid["opex"]
    if (
        not directional
        and provision == reserve_system.BASE
        and fleet == r["fleet"]
        and not gates
        and all(x["tph"] == x["original_tph"] for x in service)
    ):
        # Re-summing line-km may change the final binary digit. Only a
        # verified identical service may report exact zero incremental cost.
        if max(abs(operating), abs(works), abs(vehicles)) > 1e-9:
            raise ValueError("Changed cost for identical service")
        operating = works = vehicles = 0.0
    row["bid"] = revised
    return dict(
        row,
        fleet=fleet,
        markets=markets,
        trips=sum(m["trips"] for m in markets),
        intervals=sum(m["trips"] * m["stops"] for m in markets),
        capacity=sum(2 * 18 * 365 * x["usable"] * x["gaps"] for x in service),
        service=service,
        supply=power,
        series=series,
        installation=field,
        installed=repriced,
        mobility=dict(
            provision=provision,
            **installation.summary(field),
            factory_m=series["works"]["bill"]["direct_m"] if directional else None,
            factory_plot_m2=series["works"]["site"]["land_m2"] if directional else None,
            stock_configuration=series["configuration"],
            solar_m2=power["area_m2"],
            solar_fraction=power["solar_fraction"],
            solar_low_fraction=power["low_sun_fraction"],
            pv_mwp=power["pv_mwp"],
            stationary_mwh=power["stationary_mwh"],
            peak_hour_grid_mw=power["peak_hour_grid_mw"],
            imported_gwh=power["annual_grid_gwh"],
            electricity_gwh=power["annual_load_gwh"],
            battery_replacement=power["traction_years"],
            battery_cycles=power["annual_pack_cycles"],
            opening_population=population,
            rail_share=share * scale,
            extra_gates=gates,
            original_fleet=r["fleet"],
            reserve_target=reserve,
            spare_trains=fleet - sum(x["active"] for x in service),
            extra_stock=vehicles,
            extra_infrastructure=works,
            extra_operations=operating,
            annual_train_km=sum(x["train_km"] for x in service),
            active_trains=sum(x["active"] for x in service),
            market_scale=scale,
            concentrated=concentrated,
            cost_basis=factory.BASIS,
            max_tph=max(x["tph"] for x in service),
            frequency_hold=any(x["tph"] > D["max_tph"] for x in service),
        ),
    )


def scale_for(row, rate, target):
    paid = sum(
        m["trips"]
        * (1 + rate * m["km"] / fare(m["stops"])) ** P["commercial"]["elasticity"]
        for m in row["markets"]
    )
    return target * 365 / (paid * PROFILE["collection_fraction"])
