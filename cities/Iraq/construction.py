"""Apply Baghdad's U-girder and systems evaluators to a measured civil profile.

Keep power sectioning, track, fleets, station equipment, public access, land
conflicts, commissioning and risk on the entire alignment. All USD millions
except the original construction work orders and explicitly labelled rates.
"""

from functools import lru_cache
from dataclasses import replace
from . import local_cost, energy
from .factory import BAT
from collections import Counter
from itertools import pairwise
from math import ceil, fsum, isclose
import numpy as np
import shapely as sh
from shapely.ops import substring
from cities.Baghdad import (
    residential_delivery as works,
    residential_systems as systems,
    iraq_power,
)
from cities.Baghdad.engineering.mechanical.civil import (
    alignment_beams as beams,
    family_comparison as family,
    rail_fed_erection as erection,
)
from engineering.station_rail.common import identity
from .profile import quantities, complement, DEFAULTS, P
from .survey import PARAM
from .corridors import route_id
from .urban import SPEC

CONTROL = iraq_power.read_toml("residential-access.toml")["planning_service"]
SYSTEM = iraq_power.read_toml("system.toml")
FX = iraq_power.read_toml("iraq-market.toml")["currency"]["iqd_per_usd"]
BENCH = iraq_power.read_toml("airport-works.toml")
DELIVERY = PARAM["delivery"]
E = erection.load_assumptions()
YARD = erection.yard_layout(E)
CASES = systems.CASES


@lru_cache(maxsize=1000)
def work_order(km, deck):
    if not 0.02 <= km <= 300:
        raise ValueError("Outside 20 m stock domain")
    stock = family.evaluate_high_load(
        route_km=km,
        selected_family="U",
        selected_span_m=erection.SPAN_M,
        high_train_mass_kg=BAT["high_kg"],
    )
    trial = next(
        a for a in stock["rows"] if a["shared_pier"] and a["section"]["depth_m"] == 1.55
    )
    if trial["load_case_train_kg"]["high"] != BAT["high_kg"]:
        raise ValueError("Wrong traction battery load envelope")
    count = trial["full_standard_bays"]
    length = km * 1000 - count * erection.SPAN_M
    key = "rail_24h" if deck else "road_day"
    act = erection.compare_method(
        *erection.METHODS[key],
        bays=count,
        residual_m=round(length, 6),
        stock=trial,
        params=E,
        exclusion_pct=E["delivery"]["overhead_exclusion_pct"],
        yard=YARD,
        shared_offsite_yard=not deck,
    )
    # Only count explicitly scoped work. Replace broad kilometre allowances
    # once at route level with drainage, joints, access and pile takeoffs.
    charge = {
        k: a["installed_standard_stock_usd"]
        - a["common_scope_breakdown_usd"]["common_elevated_scope"]
        for k, a in act["cases"].items()
    }
    closures = int(round(length, 6) > 0)
    if trial["supports"] != count + 1 + closures or trial["bearings"] != 8 * (
        count + closures
    ):
        raise ValueError("Interface with closure takeoff")
    provision = {}
    for i, case in enumerate(CASES):
        c = act["cases"][case]["common_scope_breakdown_usd"]
        # One additional pair, including a support. Road lifting, casting
        # shifts and interfaces for the residual are in the erection model.
        provision[case] = closures * (
            (c["materials"] + c["fabrication"] + c.get("stressed_after_landing", 0))
            * local_cost.STATION["closure_factor"][i]
            / count
            + c["bearing_supply_and_install"] / count
            + c["supports"] / (count + 1)
        )
    return dict(
        closure_usd=provision,
        closure_bays=closures,
        closure_bearings=closures * 8,
        closure_support_positions=closures,
        route_km=km,
        standard_bays=count,
        standard_girders=2 * count,
        standard_support_positions=count + 1,
        standard_bearings=8 * count,
        residual_length_m=round(length, 6),
        dedicated_yards=2 * int(deck),
        launcher_sets=2 * int(deck),
        selected_planning_method=key,
        civil_physical_id=trial["physical_id"],
        high_train_kg=trial["load_case_train_kg"]["high"],
        chart_demand_t=trial["actions"]["chart_demand_t"],
        failed_checks=trial["failed_checks"],
        erection_study_id=identity([trial["physical_id"], act, km, BAT["high_kg"]]),
        calendar_days=act["calendar_days"],
        paid_total_method_and_casting_hours=act["labour_hours_including_casting"],
        loaded_beam_trips=act["public_road_beam_trips"],
        erection_lane_hours=act["road_lane_hours"],
        temporary_track_km=act["temporary_track_km"],
        civil_scope_usd=charge,
        crew_shifts=act["crew_shifts"],
        casting_shifts=act["yard_shifts"],
    )


def orders(net, profile, *, road=False):
    for code, line in net["lines"].items():
        # Approaches use the entire deck proxy. A gap in guideway interrupts
        # the launcher, and each new section needs new starters and finishes.
        gaps = [
            (r["start_m"], r["end_m"])
            for r in profile[code]["runs"]
            if r["kind"] == "ground"
        ]
        for i, (a, b) in enumerate(complement(gaps, line["one_way_km"] * 1000)):
            length = round((b - a) / 1000, 9)
            pair = (
                not road and not line["loop"] and length >= DELIVERY["launcher_min_km"]
            )
            yield dict(
                work_order(length, pair),
                section=f"{code}.{i+1}",
                line=code,
                from_m=a,
                to_m=b,
            )


def ground_cost(q, i):
    basket = BENCH["materials"]
    concrete = local_cost.concrete(local_cost.MIX)
    length = q["ground_m"]
    package = DEFAULTS["at_grade_protected_crossing_usd"][i]
    return dict(
        formation_earth=q["ground_earth_m3"]
        * DEFAULTS["at_grade_earthwork_usd_m3"][i]
        / 1e6,
        ground_slab=(
            q["ground_concrete_m3"] * concrete
            + q["ground_rebar_t"] * basket["reinforcing_steel_iqd_t"] / FX
        )
        * P["concrete_delivery_factor"][i]
        / 1e6,
        fence_drain=length * DEFAULTS["at_grade_drain_fence_usd_route_m"][i] / 1e6,
        intrusion_rescue=length * P["security_usd_metre"][i] / 1e6,
        grade_separation=q["access_packages"] * package / 1e6,
        culverts=q["ground_culverts"] * package / 1e6,
        common_retained=length
        * local_cost.ROUTE["evacuation_drainage_m"][i]
        * P["common_retained_share"]
        / 1e6,
        transitions=q["ramps"] * P["transition_interface_usd_m"][i],
    )


def crossing(q, i):
    return (
        q["major_bridges"] * DEFAULTS["bridge_temporary_usd_run"][i]
        + q["bridge_m"] * DEFAULTS["bridge_special_deck_usd_route_m"][i]
        + q["bridge_supports"] * DEFAULTS["bridge_foundation_extra_usd_support"][i]
    ) / 1e6


def special(net, profile, scale):
    """Use Baghdad's curve and short-piece bounds on a rigid metric copy.

    Only covered deck pieces get the increment. Reprice any partial boundary
    piece conservatively. Wet spans and station zones have separate holds.
    """
    counts = Counter()
    for k, line in net["lines"].items():
        ratio = np.array(scale) / beams.holistic_network.LOCAL_METRES
        mapped = dict(line, geometry=(np.array(line["geometry"]) * ratio).tolist())
        sites = {
            s: dict(coordinates=np.array(net["stations"][s]["coordinates"]) * ratio)
            for s in line["station_ids"]
        }
        geometry = sh.LineString(np.asarray(line["geometry"]) * scale)
        # Use clipped local wet reaches, retaining the protection margin.
        # A crossing hold on the girder grid is priced separately below.
        water = sh.union_all(
            [
                substring(geometry, a, b).buffer(0.02, quad_segs=2)
                for a, b in profile[k]["wet_m"]
            ]
        )
        junctions = [
            dict(
                id=f"{k}-over-{i}",
                line_ids=[k, x["other"]],
                coordinates=np.array(geometry.interpolate(x["at_m"]).coords[0])
                / beams.holistic_network.LOCAL_METRES,
            )
            for i, x in enumerate(profile[k]["flyovers"])
        ]
        data = beams._route(k, mapped, sites, water, True, junctions, ())
        if not isclose(
            data["reference_length_m"], line["one_way_km"] * 1000, abs_tol=0.001
        ):
            raise ValueError("Stock grid")
        gaps = [
            (r["start_m"], r["end_m"])
            for r in profile[k]["runs"]
            if r["kind"] == "ground"
        ]
        for row in data["bays"]:
            a, b = row["reference_start_m"], row["reference_end_m"]
            if any(x - 1e-4 <= a and b <= y + 1e-4 for x, y in gaps):
                continue
            if row["family"].endswith("_hold"):
                counts[row["family"] + "_m"] += b - a
            else:
                counts[row["family"]] += 2
    return counts


def delivery_basis(net, profile, scale, *, road=False):
    if (
        set(profile) != set(net["lines"])
        or route_id(net["lines"]) != net["candidate_id"]
    ):
        raise ValueError("Different networks")
    for code, p in profile.items():
        if p["candidate"] != net["candidate_id"] or p["line"] != code:
            raise ValueError("Mixed profile identity")
        start = 0.0
        for run in p["runs"]:
            if (
                run["kind"] not in ("ground", "elevated", "ramp")
                or abs(start - run["start_m"]) > 0.001
                or run["end_m"] <= start
            ):
                raise ValueError("Civil gap or overlap")
            start = run["end_m"]
    stock = list(orders(net, profile, road=road))
    q = quantities(profile)
    routes = [
        dict(line=k, route_km=l["one_way_km"], double_track_km=2 * l["one_way_km"])
        for k, l in net["lines"].items()
    ]
    km = fsum(x["route_km"] for x in routes)
    for k in profile:
        end = profile[k]["runs"][-1]["end_m"]
        if not isclose(net["lines"][k]["one_way_km"] * 1000, end, abs_tol=0.001):
            raise ValueError("Civil chainage " + k)
    if not isclose(
        sum(x["route_km"] for x in stock) * 1000 + q["ground_m"],
        km * 1000,
        abs_tol=0.001,
    ):
        raise ValueError("Unpriced guideway length")
    programme = works._programme(stock, DELIVERY["pairs"], DELIVERY["road_teams"], YARD)
    # Consumers must take grid site spacing from these whole routes, never the
    # shorter deck orders. Physical overlap is rejected before this evaluator.
    q = Counter(
        {
            **q,
            **dict(
                service_route_km=km,
                unique_guideway_km=km,
                double_track_km=2 * km,
                station_sites=len(net["stations"]),
                transfer_sites=len(net["transfers"]),
                street_transfer_links=0,
                station_line_platform_packages=sum(
                    len(x["station_ids"]) for x in net["lines"].values()
                ),
                tunnel_km=0,
                route_register=routes,
            ),
        }
    )
    for key in (
        "standard_bays",
        "standard_girders",
        "standard_support_positions",
        "standard_bearings",
        "closure_bays",
        "closure_bearings",
        "closure_support_positions",
        "residual_length_m",
        "loaded_beam_trips",
        "erection_lane_hours",
        "temporary_track_km",
    ):
        q[key] = sum(x[key] for x in stock)
    # Additional support crew required for the closing bay.
    labour = works._workforce(
        stock,
        dict(
            q,
            standard_support_positions=q["standard_support_positions"]
            + q["closure_support_positions"],
        ),
        programme,
        E,
    )
    for i, k in enumerate(CASES):
        other = labour["additional_standard_support_and_track_planning_hours"][k]
        other["ground_paid_hours"] = P["formation_hours_per_m"][i] * q["ground_m"] + P[
            "crossing_hours_per_package"
        ][i] * (q["access_packages"] + q["ground_culverts"])
    costs = local_cost.civil_cost(q, stock, programme, E, YARD)
    pieces = special(net, profile, scale)
    for i, k in enumerate(CASES):
        c = costs[k]
        direct = c["scope_usd_m"]
        direct["special_beam_increment"] = sum(
            pieces[key] * rate[i] / 1e6 for key, rate in beams.RATES.items()
        )
        direct["special_bridge_increment"] = crossing(q, i)
        # Each non-transfer crossing is charged on only one line. Preserve
        # full passenger station scope and the other line's standard deck.
        direct["interline_grade_separation"] = (
            q["flyovers"]
            * P["rail_packages"]
            * DEFAULTS["at_grade_protected_crossing_usd"][i]
            / 1e6
        )
        direct["minor_water_supports"] = (
            q["minor_water_deck"]
            * 2
            * DEFAULTS["bridge_foundation_extra_usd_support"][i]
            / 1e6
        )
        special_works = (
            direct["interline_grade_separation"]
            + direct["minor_water_supports"]
            + direct["special_bridge_increment"]
        )
        ground = ground_cost(q, i)
        path = SPEC["connections"]
        ground["village_airport_paths"] = (
            q["access_path_m"] * path["per_metre"][i]
            + q["additional_paths"] * path["per_site"][i]
        ) / 1e6
        direct.update(ground)
        c["annual_civil_inspection_usd_m"] += (
            sum(ground.values()) + special_works
        ) * P["ground_annual_share"][i]
        c["year15_ground_usd_m"] = (sum(ground.values()) + special_works) * P[
            "ground_year15_share"
        ][i]
    fields = (
        "line",
        "section",
        "from_m",
        "to_m",
        "standard_girders",
        "standard_bearings",
        "standard_support_positions",
        "residual_length_m",
        "closure_bays",
        "closure_bearings",
        "closure_support_positions",
        "closure_usd",
        "selected_planning_method",
        "civil_physical_id",
        "high_train_kg",
        "chart_demand_t",
        "failed_checks",
        "erection_study_id",
        "calendar_days",
        "paid_total_method_and_casting_hours",
        "loaded_beam_trips",
        "civil_scope_usd",
    )
    return dict(
        candidate_id=net["candidate_id"],
        quantities=dict(q),
        cost_cases=costs,
        orders=routes,
        elevated_orders=[{k: x[k] for k in fields} for x in stock],
        workforce=labour,
        programme=programme,
        beam_screen=dict(pieces),
    )


def retime(net, scale, policy, service, profile, matched, bands, opening):
    """Time curves, traction and charging before ordering the fleet."""
    from .curves import running

    J = replace(
        systems.service_assumptions(policy), acceleration_m_s2=BAT["acceleration_m_s2"]
    )
    train = SYSTEM["vehicle"]
    active = 0
    energy_lines = {}
    for code, line in net["lines"].items():
        plan = service["rolling_stock_lines"][code]
        timing, energy_lines[code] = energy.timetable(
            line,
            running(line, scale, J),
            profile[code]["runs"],
            matched[code]["runs"],
            J.dwell_s,
            service["terminal_turnback_s"],
            bands,
            None if opening else policy["headway_s"],
        )
        added = (
            timing["one_direction_running_and_dwell_s"]
            - plan["one_direction_running_and_dwell_s"]
        )
        count = ceil(timing["circulation_s"] / policy["headway_s"]) * (
            2 if line["loop"] else 1
        )
        active += count
        plan.update(
            **timing,
            curve_traction_and_charge_allowance_s=round(added, 4),
            active_trainsets=count,
        )
    fleet = ceil(active * (1 + policy["spare_fraction"]))
    depots = ceil(fleet / policy["nominal_sets_per_depot"])
    control = ceil(depots / policy["nominal_depots_per_control_centre"])
    service.update(
        active_trainsets=active,
        fleet_trainsets=fleet,
        reserve_trainsets=fleet - active,
        cars=fleet * train["cars_per_train"],
        depot_allowances=depots,
        control_centre_allowances=control,
    )

    return service, energy_lines


def price(
    net, profile, scale, *, name, road=False, headway_s=None, bands=None, surface=None
):
    civil = delivery_basis(net, profile, scale, road=road)
    policy = dict(CONTROL)
    if headway_s is not None:
        if headway_s <= 0:
            raise ValueError("Positive service interval required")
        policy["headway_s"] = headway_s
    schedule = systems.service_quantities(net, policy, SYSTEM["vehicle"])
    tph = 3600 / policy["headway_s"]
    if bands is None:
        bands = [tph] * 3
    if len(bands) != 3 or bands[0] != tph or min(bands) <= 0 or max(bands) > tph:
        raise ValueError("Invalid hourly schedule")
    service, energy_lines = retime(
        net,
        scale,
        policy,
        schedule,
        profile,
        surface or profile,
        bands,
        headway_s is not None,
    )
    freq = {k: list(bands) for k in net["lines"]}
    trains = sum(a * b for a, b in zip((4, 8, 6), bands, strict=True))
    km = 0
    for k, plan in service["rolling_stock_lines"].items():
        plan["running_train_km_day"] = 2 * trains * plan["route_km"]
        km += plan["running_train_km_day"]
    service.update(
        running_train_km_day=km,
        running_train_km_year=km * SYSTEM["vehicle"]["service_days_per_year"],
    )
    power = energy.network(name, net, service, energy_lines, freq)
    power["grid_kwh_per_train_km_allowance"] = (
        power["traction_gwh"] * 1e6 / service["running_train_km_year"]
    )
    calculation = local_cost.estimate(net, civil, service, power)
    costs = calculation["cost_cases"]
    discount = calculation["discount_rate"]
    annuity = sum(
        (1 + discount) ** -year for year in range(1, calculation["years"] + 1)
    )
    for k, row in costs.items():
        c = civil["cost_cases"][k]
        row["yard_rent_removed_usd_m"] = c["lease_credit_usd_m"]
        # Incremental civil scope carries design, test and risk only.
        j = CASES.index(k)
        multiplier = (
            local_cost.upfront(dict(row["direct_scope_usd_m"], matched_civil=1), j)[
                "installed_planning_usd_m"
            ]
            - row["installed_planning_usd_m"]
        )
        row["uncut_station_increment_usd_m"] = c["ground_station_credit"] * multiplier
        row["full_common_increment_usd_m"] = (
            row["direct_scope_usd_m"]["common_retained"]
            * (1 / P["common_retained_share"] - 1)
            * multiplier
        )
        row["annual_operations_total_usd_m"] = sum(
            row["annual_operations_usd_m"].values()
        )
        if c["year15_ground_usd_m"]:
            row["renewals"].append(
                dict(
                    year=15,
                    scope="water, flyovers, surface access, protection and formation",
                    usd_m=c["year15_ground_usd_m"],
                )
            )
        row["whole_life_present_usd_m"] = (
            row["installed_planning_usd_m"]
            + row["annual_operations_total_usd_m"] * annuity
            + sum(e["usd_m"] / (1 + discount) ** e["year"] for e in row["renewals"])
        )
    record = {k: v for k, v in civil.items() if k not in ("cost_cases", "orders")}
    record.update(calculation)
    record["construction_id"] = identity(
        [
            net["candidate_id"],
            {k: r["runs"] for k, r in profile.items()},
            record["elevated_orders"],
        ]
    )
    record["assembly_id"] = identity(
        [
            record["construction_id"],
            record["factory"]["configuration"],
            record["station_templates"],
            {k: [v["stations"], v["modules"]] for k, v in power["lines"].items()},
            power["pv_mwp"],
            power["stationary_mwh"],
        ]
    )
    record["evaluation_id"] = identity(record)
    return record
