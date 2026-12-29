"""Apply Baghdad's U-girder and systems evaluators to a measured civil profile.

Keep power sectioning, track, fleets, station equipment, public access, land
conflicts, commissioning and risk on the entire alignment. All USD millions
except the original construction work orders and explicitly labelled rates.
"""

from dataclasses import replace
from . import local_cost, energy
from .girder_delivery import (
    DELIVERY,
    E,
    YARD,
    delivery,
    takeoff,
)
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
)
from engineering.station_rail.common import identity
from .profile import quantities, complement, DEFAULTS, P, union
from .corridors import route_id
from .urban import SPEC

CONTROL = iraq_power.read_toml("residential-access.toml")["planning_service"]
SYSTEM = iraq_power.read_toml("system.toml")
FX = iraq_power.read_toml("iraq-market.toml")["currency"]["iqd_per_usd"]
BENCH = iraq_power.read_toml("airport-works.toml")
CASES = local_cost.CASES
BASIS = local_cost.LOCAL["price_basis"]
SHARED_RATE = systems.CASES[0]
if SHARED_RATE != local_cost.SHARED_RATE:
    raise ValueError("Incompatible shared construction rates")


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
        * P["concrete_delivery_factor"]
        / 1e6,
        fence_drain=length * DEFAULTS["at_grade_drain_fence_usd_route_m"][i] / 1e6,
        intrusion_rescue=length * P["security_usd_metre"] / 1e6,
        grade_separation=q["access_packages"] * package / 1e6,
        culverts=q["ground_culverts"] * package / 1e6,
        common_retained=length
        * local_cost.ROUTE["evacuation_drainage_m"]
        * P["common_retained_share"]
        / 1e6,
        transitions=q["ramps"] * P["transition_interface_usd_m"],
    )


def crossing(q, i):
    return (
        q["major_bridges"] * DEFAULTS["bridge_temporary_usd_run"][i]
        + q["bridge_m"] * DEFAULTS["bridge_special_deck_usd_route_m"][i]
        + q["bridge_supports"] * DEFAULTS["bridge_foundation_extra_usd_support"][i]
    ) / 1e6


def orders(net, profile, scale, *, road=False, plans=None):
    """Price the same girder inventory used to screen curves and crossings."""
    from .curves import curve_plan

    for k, line in net["lines"].items():
        ratio = np.array(scale) / beams.holistic_network.LOCAL_METRES
        mapped = dict(line, geometry=(np.array(line["geometry"]) * ratio).tolist())
        sites = {
            s: dict(coordinates=np.array(net["stations"][s]["coordinates"]) * ratio)
            for s in line["station_ids"]
        }
        geometry = sh.LineString(np.asarray(line["geometry"]) * scale)
        # Preserve the exact chainage. A round buffer adds centimetres
        # and can turn an exact multiple of the stock length into a new bay.
        # The alignment evaluator adds its own approach margin at both ends.
        approach = beams.WATER_APPROACH_M
        bridges = profile[k]["bridges_m"]
        reaches = union(
            [
                *profile[k]["wet_m"],
                *(
                    (a + approach, b - approach) if b - a > 2 * approach else (a, b)
                    for a, b in bridges
                ),
            ],
            geometry.length,
        )
        water = sh.union_all(
            [
                substring(geometry, a, b).buffer(0.02, quad_segs=2, cap_style="flat")
                for a, b in reaches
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
        plan = curve_plan(line, scale, data["turns"])
        if plans is not None:
            plans[k] = plan
        if not isclose(
            data["reference_length_m"], line["one_way_km"] * 1000, abs_tol=0.001
        ):
            raise ValueError("Stock grid")
        gaps = [
            (r["start_m"], r["end_m"])
            for r in profile[k]["runs"]
            if r["kind"] == "ground"
        ]
        if gaps and line["loop"]:
            raise ValueError("Recheck the civil seam for a partly surface orbital")
        for a, b in bridges:
            unheld = fsum(
                max(0, min(b, x["reference_end_m"]) - max(a, x["reference_start_m"]))
                for x in data["bays"]
                if not x["family"].endswith("_hold")
            )
            if unheld > 0.001:
                raise ValueError(("Check crossing hold", k, a, b, unheld))
        for i, (a, b) in enumerate(complement(gaps, line["one_way_km"] * 1000)):
            length = (b - a) / 1000
            bays = list(takeoff(data["bays"], a, b))
            method = "road_day"
            if line["loop"] and length >= DELIVERY["extended_orbital_km"]:
                method = "road_extended"
            elif (
                not road and not line["loop"] and length >= DELIVERY["launcher_min_km"]
            ):
                method = "rail_24h"
            yield dict(
                delivery(bays, length, method, closed=line["loop"]),
                section=f"{k}.{i+1}",
                alignment_id=plan["alignment_id"],
                line=k,
                from_m=a,
                to_m=b,
            )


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
    plans = {}
    stock = list(orders(net, profile, scale, road=road, plans=plans))
    q = quantities(profile)
    routes = [
        dict(
            line=k,
            loop=l["loop"],
            route_km=l["one_way_km"],
            double_track_km=2 * l["one_way_km"],
        )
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
    # The shared scheduler assigns one lane and yard per road plant set.
    # An extended shift uses the same set with a separate afternoon crew.
    by_plant = [
        (
            dict(r, selected_planning_method="road_day")
            if r["selected_planning_method"] == "road_extended"
            else r
        )
        for r in stock
    ]
    programme = works._programme(
        by_plant, DELIVERY["pairs"], DELIVERY["road_teams"], YARD
    )
    long_roads = {
        r["section"] for r in stock if r["selected_planning_method"] == "road_extended"
    }
    programme["afternoon_road_teams"] = len(
        {
            r["road_team"]
            for r in programme["road_line_programmes"]
            if r["section"] in long_roads
        }
    )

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
        "budget_bays",
        "budget_girders",
        "support_positions",
        "bearings",
        "straight_bays",
        "special_bays",
        "reserved_bays",
        "held_bays",
        "held_m",
        "budget_girder_m",
        "mould_hours",
        "assembly_extra_hours",
        "road_shift_bookings",
        "loaded_beam_trips",
        "erection_lane_hours",
        "temporary_track_km",
    ):
        q[key] = sum(x[key] for x in stock)
    labour = works._workforce(
        stock,
        dict(q, standard_support_positions=q["support_positions"]),
        programme,
        E,
    )
    # One coordinated haul vehicle and driver per concurrent round trip.
    # The casting and delivery prices already include these paid hours.
    drivers = max(x["haul_drivers_per_shift"] for x in stock)
    posts = (
        sum(v for k, v in E["road_crew"].items() if not k.startswith("Haul driver"))
        + drivers
    )
    fronts = programme["active_road_day_teams"] + 2 * programme["active_launcher_pairs"]
    afternoon = programme["afternoon_road_teams"]
    programme.update(
        haul_vehicles=drivers * fronts,
        drivers_day=drivers * fronts,
        drivers_afternoon=drivers * afternoon,
    )
    labour["peak_covered_posts_envelope"].update(
        road_and_haul_day=fronts * posts, road_and_haul_afternoon=afternoon * posts
    )
    hours = "additional_standard_support_and_track_planning_hours"
    labour[hours] = {BASIS: labour[hours][SHARED_RATE]}
    for i, k in enumerate(CASES):
        other = labour["additional_standard_support_and_track_planning_hours"][k]
        other["ground_paid_hours"] = P["formation_hours_per_m"] * q["ground_m"] + P[
            "crossing_hours_per_package"
        ] * (q["access_packages"] + q["ground_culverts"])
    costs = local_cost.civil_cost(q, stock, programme, E, YARD)
    pieces = Counter()
    for order in stock:
        pieces.update(order["beam_screen"])
    if (
        sum(n for k, n in pieces.items() if not k.endswith("_m")) != q["budget_girders"]
        or q["support_positions"]
        != q["budget_bays"] + sum(not r["closed"] for r in stock)
        or q["bearings"] != q["budget_girders"] * 4
    ):
        raise ValueError("Inconsistent casting and support orders")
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
        ) * P["ground_annual_share"]
        c["year15_ground_usd_m"] = (sum(ground.values()) + special_works) * P[
            "ground_year15_share"
        ]
    fields = (
        "line",
        "section",
        "alignment_id",
        "from_m",
        "to_m",
        "closed",
        "bay_schedule_id",
        "budget_bays",
        "budget_girders",
        "support_positions",
        "bearings",
        "straight_bays",
        "special_bays",
        "reserved_bays",
        "held_bays",
        "held_m",
        "budget_girder_m",
        "beam_screen",
        "mould_hours",
        "assembly_extra_hours",
        "road_shift_bookings",
        "erection_lane_hours",
        "temporary_track_km",
        "measured_adjustment_usd",
        "selected_planning_method",
        "civil_physical_id",
        "high_train_kg",
        "chart_demand_t",
        "standard_stock_failed_checks",
        "rail_feed_screen",
        "haul_vehicles_per_front",
        "driver_hours_per_trip",
        "haul_drivers_per_shift",
        "holds_on_road",
        "added_road_trips",
        "delivery_release",
        "erection_study_id",
        "calendar_days",
        "paid_total_method_and_casting_hours",
        "loaded_beam_trips",
        "civil_scope_usd",
    )
    return dict(
        candidate_id=net["candidate_id"],
        quantities=dict(q),
        foundation_schedule=local_cost.foundation_schedule(q),
        cost_cases=costs,
        orders=routes,
        curve_plans=plans,
        alignment_ids={k: v["alignment_id"] for k, v in plans.items()},
        elevated_orders=[{k: x[k] for k in fields} for x in stock],
        workforce=labour,
        programme=programme,
        beam_screen=dict(pieces),
    )


def construction_identity(route, profile, record):
    """Only physical scope. A supplier quote or crew booking is an evaluation."""
    fields = (
        "line",
        "section",
        "alignment_id",
        "from_m",
        "to_m",
        "civil_physical_id",
        "closed",
        "bay_schedule_id",
        "budget_bays",
        "budget_girders",
        "support_positions",
        "bearings",
        "straight_bays",
        "special_bays",
        "reserved_bays",
        "held_bays",
        "held_m",
        "budget_girder_m",
        "beam_screen",
    )
    return identity(
        [
            route,
            record["alignment_ids"],
            {k: r["runs"] for k, r in profile.items()},
            [{k: row[k] for k in fields} for row in record["elevated_orders"]],
            record["foundation_schedule"],
            record["beam_screen"],
            {
                k: record["quantities"].get(k)
                for k in (
                    "ground_concrete_m3",
                    "ground_earth_m3",
                    "ground_rebar_t",
                    "fencing_m",
                    "access_packages",
                    "ground_culverts",
                    "flyovers",
                    "bridge_m",
                    "bridge_supports",
                    "major_bridges",
                    "minor_water_deck",
                    "access_path_m",
                )
            },
        ]
    )


def retime(
    net,
    scale,
    policy,
    service,
    profile,
    matched,
    bands,
    opening,
    plans,
    speed_cap_kmh=None,
    traction_policy=None,
):
    """Time curves, traction and charging before ordering the fleet."""
    from .curves import running

    J = replace(
        systems.service_assumptions(policy), acceleration_m_s2=BAT["acceleration_m_s2"]
    )
    train = SYSTEM["vehicle"]
    if J.speed_cap_km_h != train["speed_cap_kmh"]:
        raise ValueError("Journey and vehicle design speeds differ")
    if speed_cap_kmh is not None:
        if not 0 < speed_cap_kmh <= J.speed_cap_km_h:
            raise ValueError("Operating speed outside vehicle envelope")
        J = replace(J, speed_cap_km_h=speed_cap_kmh)
    service["speed_cap_kmh"] = J.speed_cap_km_h
    active = 0
    energy_lines = {}
    for code, line in net["lines"].items():
        plan = service["rolling_stock_lines"][code]
        timing, energy_lines[code] = energy.timetable(
            line,
            running(
                line, scale, J, plans[code], detail=opening, policy=traction_policy
            ),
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
    net,
    profile,
    scale,
    *,
    name,
    road=False,
    headway_s=None,
    bands=None,
    surface=None,
    speed_cap_kmh=None,
    traction_policy=None,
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
        civil.pop("curve_plans"),
        speed_cap_kmh,
        traction_policy,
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
    power.update(energy.per_km(power, service["running_train_km_year"]))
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
    record["construction_id"] = construction_identity(
        net["candidate_id"], profile, record
    )
    record["assembly_id"] = identity(
        [
            record["construction_id"],
            record["factory"]["configuration"],
            record["station_templates"],
            {
                k: [v["stations"], v["faces"], v["modules"], v["kw_per_face"]]
                for k, v in power["lines"].items()
            },
            power["pv_mwp"],
            power["stationary_mwh"],
        ]
    )
    record["evaluation_id"] = identity(record)
    return record
