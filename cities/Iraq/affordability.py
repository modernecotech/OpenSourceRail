"""Whole-railway cost ledger and bounded design tests for the investor documents.

All amounts come from completed orders. The historic system is read only here,
after pricing, so it cannot change a unit rate, loan, fare or investment return.
"""

from math import ceil, cos, fsum, isclose, radians, sqrt, tan
import json
import tomllib

from . import energy, first_cash, girder_delivery as deck, local_cost, speed_view
from .capital import write_csv
from engineering.station_rail.common import identity
from .construction import BASIS, SYSTEM, SHARED_RATE, beams, crossing, price
from .factory import BAT, LOCAL
from .first_routes import load_survey
from .inputs import study
from .local_cost import foundation_schedule
from .procurement import grouped
from .survey import HERE, PARAM, NAMES

SPEC = HERE / "cost-basis.toml"
EXAMPLE = tomllib.loads(SPEC.read_text())


def beam_screen(radius, sweep, approach_m):
    """Price the incremental double-track section on a clear viaduct.

    The example starts and ends at station centres on tangent. Count the
    illustrative through girders there too, with no site or junction zones.
    Use the Baghdad stock and sagitta rules on both tracks. Common stations,
    alignment transitions, special protection and approval remain outside.
    """
    inside, outside = (radius + side * beams.PITCH_M / 2 for side in (-1, 1))
    if inside < beams.MIN_RADIUS_M:
        raise ValueError("Inside track below the curved girder screen")
    turn = dict(
        unsigned_sweep_rad=sweep,
        candidate_outside_radius_m=outside,
        candidate_inside_radius_m=inside,
    )
    arc = beams._pieces(0, radius * sweep, "curve", turn=turn)
    approach = beams._pieces(0, approach_m, "tangent")
    if any(family.endswith("_hold") for _, _, family in arc + approach):
        raise ValueError("Unresolved girder family")
    angle = sweep / len(arc)
    sag = outside * (1 - cos(angle / 2))
    if (
        sag > beams.MAX_SAGITTA_M + beams.EPS
        or outside * angle > beams.SPAN_M + beams.EPS
    ):
        raise ValueError("Outside girder exceeds the stock envelope")
    index = beams.family.CASES.index(SHARED_RATE)

    def premium(bays):
        return fsum(
            2 * beams.RATES[k][index] for _, _, k in bays if k != "straight_20m"
        )

    # Paired lengths sum to twice the centreline length on concentric arcs.
    # Place the mirror-image straight pieces at the other end of the arc.
    layout = []
    at = 0.0
    for start, end, name in (*approach, *arc, *reversed(approach)):
        length = end - start
        layout.append(deck.Bay(at, at + length, name, 2 * length))
        at += length
    km = at / 1000
    job = deck.delivery(layout, km, "road_day")
    qty = dict(
        job,
        elevated_m=at,
        ramp_m=0,
        service_route_km=km,
        station_sites=0,
        ground_sites=0,
        station_line_platform_packages=0,
        transfer_sites=0,
        route_register=[dict(route_km=km)],
    )
    # Incremental order in a longer line. Share an already paid casting
    # yard and identical station works at each end. Price both end supports.
    civil = local_cost.civil_cost(
        qty,
        [job],
        dict(shared_offsite_yards=0, shared_offsite_yard_lease_days=0),
        deck.E,
        deck.YARD,
    )[BASIS]["scope_usd_m"]
    direct = dict(
        guideway=civil["elevated_civil"],
        track=civil["track_walkways"],
        site=civil["land_utilities_disruption"],
        special=(premium(arc) + 2 * premium(approach)) / 1e6,
    )
    return dict(
        direct_section_usd_m=fsum(direct.values()),
        section_items_usd_m=direct,
        supports=job["support_positions"],
        bearings=job["bearings"],
        mould_hours=job["mould_hours"],
        road_shifts=job["road_shift_bookings"],
        erection_id=job["erection_study_id"],
        span_limit_m=beams.SPAN_M,
        inside_radius_m=inside,
        outside_radius_m=outside,
        outside_sagitta_m=sag,
        bays=2 * len(approach) + len(arc),
        curved_girders=2 * len(arc),
        straight_girders=4 * sum(k == "straight_20m" for _, _, k in approach),
        closure_girders=4 * sum(k == "short_closure" for _, _, k in approach),
        curved_increment_usd=premium(arc),
        closure_increment_usd=2 * premium(approach),
    )


def bridge_threshold(opening, sections):
    """Ask what would remove one foundation allowance while retaining a crossing."""
    q = opening["quantities"]
    (line,) = [name for name, p in sections.items() if p["bridges_m"]]
    ((start, end),) = sections[line]["bridges_m"]
    span = beams.SPAN_M
    if (
        q["major_bridges"] != 1
        or not isclose(end - start, q["bridge_m"])
        or (ceil((end - start) / span) + 1 != q["bridge_supports"])
    ):
        raise ValueError("Check the crossing and support quantities")
    target = (q["bridge_supports"] - 2) * span
    if not 0 < target < q["bridge_m"]:
        raise ValueError("Invalid bridge threshold")
    revised = dict(q, bridge_m=target, bridge_supports=q["bridge_supports"] - 1)
    index = beams.family.CASES.index(SHARED_RATE)
    current = crossing(q, index)
    if not isclose(current, opening["cost"]["special_bridge_increment"]):
        raise ValueError("Crossing differs from the purchase schedule")
    return dict(
        line=line,
        start_m=start,
        end_m=end,
        allowance_usd=current * 1e6,
        protected_m=q["bridge_m"],
        supports=q["bridge_supports"],
        threshold_m=target,
        shorter_by_m=q["bridge_m"] - target,
        conditional_reduction_usd=(current - crossing(revised, index)) * 1e6,
        feasible_alignment_known=False,
        financing_input=False,
    )


def corner(design, speed_kmh):
    """Two stops on fixed tangents. A circular fillet between the same rays.

    At both ends the train is stationary. Use symmetric acceleration and
    braking, no cant, flat grade and no transitions. The trial cap applies to
    the whole leg, including the straights. Dwell is the same in both cases.
    """
    theta = radians(design["turn_degrees"])
    reach = design["stop_to_intersection_m"]
    ratio = design["radius_ratio"]
    lat = PARAM["alignment"]["lateral_acceleration_m_s2"]
    accel = BAT["acceleration_m_s2"]
    if not (
        0 < theta < radians(180) and 0 < ratio < 1 and min(speed_kmh, lat, accel) > 0
    ):
        raise ValueError("Invalid bend or motion envelope")
    radius = (speed_kmh / 3.6) ** 2 / lat

    def leg(r):
        mid = r + beams.PITCH_M / 2
        straight = reach - mid * tan(theta / 2)
        if straight < PARAM["alignment"]["straight_each_side_m"]:
            raise ValueError("Bend encroaches on the platform approach")
        arc = theta * r
        distance = 2 * straight + arc
        outer = distance + beams.PITCH_M * theta
        cap = sqrt(lat * r)
        v = min(cap, sqrt(accel * distance))
        other_v = min(cap, sqrt(accel * outer))
        return dict(
            beam_screen=beam_screen(mid, theta, straight),
            route_radius_m=mid,
            outer_distance_m=outer,
            outer_motion_s=outer / other_v + other_v / accel,
            radius_m=r,
            arc_m=arc,
            straight_m_each_end=straight,
            distance_m=distance,
            corner_cut_m=mid * (1 / cos(theta / 2) - 1),
            cap_kmh=3.6 * cap,
            attained_kmh=3.6 * v,
            motion_s=distance / v + v / accel,
        )

    fast, slow = leg(radius), leg(radius * ratio)
    higher = fast["beam_screen"]["direct_section_usd_m"]
    lower = slow["beam_screen"]["direct_section_usd_m"]
    return dict(
        kind="Illustrative geometry and incremental civil cost",
        section_difference_usd_m=higher - lower,
        section_fraction=1 - lower / higher,
        avoidable_work_to_halve_usd_m=2 * lower - higher,
        financing_input=False,
        **design,
        lateral_m_s2=lat,
        acceleration_m_s2=accel,
        fast=fast,
        slow=slow,
        delay_s=slow["motion_s"] - fast["motion_s"],
        outer_delay_s=slow["outer_motion_s"] - fast["outer_motion_s"],
        track_spacing_m=beams.PITCH_M,
        land_difference_m=fast["corner_cut_m"] - slow["corner_cut_m"],
        civil_saving_usd_m=None,
    )


def imported(reference, opening):
    """Report the difference between published works intensities in original USD."""
    printed = reference["total_usd"]
    components = sum(
        reference[k + "_usd"] for k in ("civil", "equipment", "premium", "contingency")
    )
    if printed <= 0 or abs(printed - components) > 1 or reference["length_km"] <= 0:
        raise ValueError("Check the original PC-I works summary")
    legacy = printed / 1e6 / reference["length_km"]
    return dict(
        reference,
        rounding_usd=printed - components,
        usd_m_per_km=legacy,
        gap_fraction=1 - opening["usd_m_per_km"] / legacy,
        matched_saving_usd_m=None,
        financing_input=False,
    )


def stage_bill(order):
    """Exhaustive, mutually exclusive groups. Reject new unallocated works."""
    build = order["rates"][BASIS]["build"].copy()

    def take(*keys):
        return fsum(build.pop(k) for k in keys)

    bill = {
        "Guideway, track and site works": take(
            "elevated_civil",
            "track_walkways",
            "land_utilities_disruption",
            "special_beam_increment",
            "special_bridge_increment",
            "interline_grade_separation",
            "minor_water_supports",
            "formation_earth",
            "ground_slab",
            "fence_drain",
            "intrusion_rescue",
            "grade_separation",
            "culverts",
            "common_retained",
            "transitions",
            "village_airport_paths",
        ),
        "Stations and access": take("stations_access"),
        "Trains and onboard batteries": take("vehicles"),
        "Power, charging and storage": take(
            "line_traction_supply", "grid_charging_buffers"
        ),
        "Depots, workshops and factory": take(
            "depots_control",
            "tooling_recovery",
            "extra_yard",
            "factory_completion",
            "depot_links",
        ),
        "Installation, payroll and parallel sites": take(
            "parallel_delivery", "field_installation"
        ),
        "Control, recovery and peak service": take(
            "signalling_comms",
            "brake_protection_recovery",
            "automation",
            "additional_service",
        ),
        "Design, tests, freight, sourcing and risk": take(
            "design", "testing", "risk_and_freight", "uk_premium"
        ),
    }
    if build or not isclose(fsum(bill.values()), order["rates"][BASIS]["installed"]):
        raise ValueError("Incomplete or duplicated works scope")
    return bill


def operating_limits(order, power, peak):
    """Check active-set rotation, rounding and an illustrative terminal throat.

    On each of these two open-ended lines a full circuit has two turnbacks.
    Assume alternating use of two reversing berths at each end. With all
    spare time absorbed at terminals even the better split leaves at most
    this much free time at the busier end. The stub test assumes both tails
    must clear the full train length at rest-to-motion acceleration.
    """
    delays = power["idle_seconds"]
    lines = order["rolling_stock_lines"]
    limit = SYSTEM["vehicle_geometry"]["train_length_m"]
    acceleration = BAT["acceleration_m_s2"]
    clear = 2 * sqrt(2 * limit / acceleration)
    if set(lines) != {"M09", "T03"} or any(
        power["lines"][k]["circuits"] != 1
        or len(delays[k]) != 3
        or not isclose(
            delays[k][0],
            r["active_trainsets"] * peak - r["circulation_s"],
            abs_tol=1e-6,
        )
        for k, r in lines.items()
    ):
        raise ValueError(
            "Use the two open-ended survey sections with three service bands"
        )
    available = (
        2 * peak - order["terminal_turnback_s"] - max(d[0] for d in delays.values()) / 2
    )
    # Illustrate one way to move recovery away from the throat while
    # preserving each cycle and the allowance for auxiliary energy.
    visits = {k: 2 * (r["station_calls"] - 2) for k, r in lines.items()}
    if min(visits.values()) <= 0:
        raise ValueError("Recovery test needs intermediate stations")
    recovery = {k: delays[k][0] / n for k, n in visits.items()}
    for k, r in lines.items():
        if r["dwell_s"] + recovery[k] >= peak or not isclose(
            r["circulation_s"] + recovery[k] * visits[k], r["active_trainsets"] * peak
        ):
            raise ValueError("Distributed peak recovery exceeds the window")
    duty = {}
    for k, r in lines.items():
        aux = BAT["auxiliary_kw"] / 3600 / energy.DRIVE["battery_discharge_efficiency"]
        gross = power["lines"][k]["gross_discharge_kwh_pair"]
        daily = fsum(
            h * t * (gross + delay * aux)
            for h, t, delay in zip(
                (4, 8, 6), power["frequencies"][k], delays[k], strict=True
            )
        )
        duty[k] = daily * 365 / (r["active_trainsets"] * energy.PACK)
    pooled = (
        fsum(duty[k] * r["active_trainsets"] for k, r in lines.items())
        / power["active_fleet"]
    )
    if not isclose(pooled, power["annual_pack_cycles"]):
        raise ValueError("Check pooled and line-specific battery wear")
    return dict(
        min_cycle_margin_s=min(min(d) for d in delays.values()),
        min_peak_margin_s=min(d[0] for d in delays.values()),
        min_shoulder_margin_s=min(d[1] for d in delays.values()),
        min_quiet_margin_s=min(d[2] for d in delays.values()),
        two_berth_free_s=available,
        stub_clear_lower_bound_s=clear,
        two_berth_time_screen=available >= clear,
        m09_distributed_peak_s_per_call=recovery["M09"],
        t03_distributed_peak_s_per_call=recovery["T03"],
        after_distribution_free_s=2 * peak - order["terminal_turnback_s"],
        after_distribution_time_screen=2 * peak - order["terminal_turnback_s"] >= clear,
        active_pack_cycles_year=pooled,
        m09_pack_cycles_year=duty["M09"],
        t03_pack_cycles_year=duty["T03"],
        needs_rotation=max(duty.values()) * power["traction_years"] > BAT["cycles"],
    )


def speed_trials(opening, service_case, config, *, policy=None):
    """Reprice every duty on identical geometry. No automatic route selection."""
    chosen = opening["service"]
    peak = chosen["directional_headway_s"]
    control = chosen["speed_cap_kmh"]
    minimum, step = config["minimum_kmh"], config["increment_kmh"]
    if not 0 < minimum < control or step <= 0 or (control - minimum) % step:
        raise ValueError("Check operating trial limits")
    (bands,) = set(map(tuple, opening["power"]["frequencies"].values()))
    rows = []
    caps = [control] if policy else range(control, minimum - 1, -step)
    for cap in caps:
        system = price(
            service_case["net"],
            service_case["profile"],
            service_case["scale"],
            name=service_case["city"],
            headway_s=peak,
            bands=list(bands),
            speed_cap_kmh=cap,
            traction_policy=policy,
        )
        order = system["service"]
        power = system["power"]
        if (
            system["candidate_id"] != opening["cost"]["candidate"]
            or not isclose(
                order["running_train_km_year"], chosen["running_train_km_year"]
            )
            or order["directional_headway_s"] != peak
            or order["nominal_places_per_hour_direction"]
            != chosen["nominal_places_per_hour_direction"]
        ):
            raise ValueError("Speed trial changed route, timetable or capacity")
        plan = opening["itinerary"]
        inputs = first_cash.preparation(
            "Together", service_case, plan, system, system, BASIS
        )
        terms, cash, _, _ = first_cash.run(
            inputs,
            plan,
            "speed check",
            opening["field"]["paid"],
            km_price=first_cash.O["offer_rate"],
            debt=first_cash.F["lower_debt_share"],
        )
        if (
            not policy
            and cap == control
            and (
                system["evaluation_id"] != opening["cost"]["evaluation"]
                or not isclose(terms["installed"], opening["terms"]["installed"])
            )
        ):
            raise ValueError("Cannot reproduce the priced opening")
        # Constant opening dollars, no financing. Discount actual replacement
        # bills once. Do not count the reserve transfers a second time.
        years = SYSTEM["comparison_years"]
        disc = SYSTEM["discount_rate_real"]
        operations = cash[terms["build"] : terms["build"] + years]
        if len(operations) != years:
            raise ValueError("Truncated economic comparison")

        def present(key):
            # A replacement paid at the close of year 30 funds year 31.
            # Keep it in the concession, outside this engineering window.
            bills = operations[:-1] if key == "renewal_or_exit" else operations
            return fsum(
                x[key] / x["cost_index"] / (1 + disc) ** t
                for t, x in enumerate(bills, 1)
            )

        lines = order["rolling_stock_lines"]
        screens = {code: v["speed_screen"] for code, v in lines.items()}
        (profile,) = {v["traction_policy"] for v in screens.values()}
        if any(
            v["alignment_id"]
            != chosen["rolling_stock_lines"][code]["speed_screen"]["alignment_id"]
            for code, v in screens.items()
        ):
            raise ValueError("Different alignment in operating test")

        rows.append(
            dict(
                candidate=system["candidate_id"],
                construction=system["construction_id"],
                evaluation=system["evaluation_id"],
                cap_kmh=cap,
                traction_policy=profile,
                m09_alignment_id=screens["M09"]["alignment_id"],
                t03_alignment_id=screens["T03"]["alignment_id"],
                max_lateral_m_s2=max(v["max_lateral_m_s2"] for v in screens.values()),
                m09_dwell_s=lines["M09"]["dwell_s"],
                t03_dwell_s=lines["T03"]["dwell_s"],
                peak_s=peak,
                m09_seconds=lines["M09"]["one_direction_running_and_dwell_s"],
                t03_seconds=lines["T03"]["one_direction_running_and_dwell_s"],
                **operating_limits(order, power, peak),
                fleet=order["fleet_trainsets"],
                spares=order["reserve_trainsets"],
                charging_faces=power["nominal_protection_sections"],
                train_gwh=power["traction_gwh"],
                grid_gwh=power["annual_grid_gwh"],
                solar_gwh=power["solar_used_gwh"],
                pack_years=power["traction_years"],
                charging_screen=all(
                    x["reduced_power_clear"] for x in power["lines"].values()
                ),
                installed_usd_m=terms["installed"],
                annual_usd_m=terms["opex"],
                present_operations_usd_m=present("opex"),
                present_renewals_usd_m=present("renewal_or_exit"),
                present_total_usd_m=terms["installed"]
                + present("opex")
                + present("renewal_or_exit"),
                physical_acceptance=False,
            )
        )
    if len({r["construction"] for r in rows}) != 1:
        raise ValueError("Unmatched civil construction")
    return rows


def ground_works(record):
    """Isolate the structures displaced and the work that replaces them.

    Subtract the shared quantities on the full mapped network. Changes to
    yards, girder runs and delivery belong to the structure difference.
    Include different station and charging requirements only when reconciling
    to installed cost. Do not add these contributions to a priced order.
    """
    mixed, raised = record["systems"], record["raised"]
    q, qr = mixed["quantities"], raised["quantities"]
    service = mixed["service"]
    quantities = (
        "service_route_km",
        "double_track_km",
        "station_sites",
        "major_bridges",
        "bridge_m",
        "flyovers",
        "tunnel_km",
    )
    service_fields = (
        "directional_headway_s",
        "nominal_places_per_hour_direction",
        "speed_cap_kmh",
        "fleet_trainsets",
        "running_train_km_year",
    )
    if (
        mixed["candidate_id"] != raised["candidate_id"]
        or not isclose(qr["elevated_m"], 1000 * qr["service_route_km"], abs_tol=0.001)
        or q["ground_m"] <= 0
        or q["tunnel_km"]
        or any(not isclose(q[k], qr[k]) for k in quantities)
        or any(not isclose(service[k], raised["service"][k]) for k in service_fields)
    ):
        raise ValueError("Unmatched suburban service or alignment")

    base, ref = (system["cost_cases"][BASIS] for system in (mixed, raised))
    ground_items = (
        "formation_earth",
        "ground_slab",
        "fence_drain",
        "intrusion_rescue",
        "grade_separation",
        "culverts",
        "common_retained",
        "transitions",
    )
    delta = {
        k: ref["direct_scope_usd_m"][k] - cost
        for k, cost in base["direct_scope_usd_m"].items()
    }
    if any(ref["direct_scope_usd_m"][k] for k in ground_items):
        raise ValueError("Ground works in the elevated control")
    avoid = fsum(
        delta.pop(k)
        for k in ("elevated_civil", "special_beam_increment", "minor_water_supports")
    )
    replace = -fsum(delta.pop(k) for k in ground_items)
    stations, power = delta.pop("stations_access"), delta.pop("grid_charging_buffers")
    indirect = fsum(
        ref[k] - base[k] for k in ("design_usd_m", "testing_usd_m", "allowance_usd_m")
    )
    installed = ref["installed_planning_usd_m"] - base["installed_planning_usd_m"]
    if (
        min(avoid, replace) <= 0
        or any(abs(v) > 1e-8 for v in delta.values())
        or not isclose(avoid - replace + stations + power + indirect, installed)
        or not isclose(installed, record["savings"][BASIS]["installed_usd_m"])
    ):
        raise ValueError("Unreconciled suburban works")
    return dict(
        candidate=mixed["candidate_id"],
        mixed_evaluation=mixed["evaluation_id"],
        raised_evaluation=raised["evaluation_id"],
        headway_s=service["directional_headway_s"],
        cap_kmh=service["speed_cap_kmh"],
        trains=service["fleet_trainsets"],
        ground_km=q["ground_m"] / 1000,
        access_packages=q["access_packages"],
        culverts=q["ground_culverts"],
        ramps=q["ramps"],
        deck_work_displaced_usd_m=avoid,
        ground_works_usd_m=replace,
        structure_change_fraction=1 - replace / avoid,
        station_difference_usd_m=stations,
        power_difference_usd_m=power,
        indirect_difference_usd_m=indirect,
        installed_difference_usd_m=installed,
        whole_network_change_fraction=installed / ref["installed_planning_usd_m"],
        financing_input=False,
        physical_acceptance=False,
    )


def deck_orders(first):
    """Unpack each matched site order without summing overlapping networks."""

    def emit(scope, candidate, jobs):
        for row in jobs:
            counts = row["beam_screen"]
            premium = fsum(
                counts.get(k, 0) * v[deck.INDEX] for k, v in beams.RATES.items()
            )
            keys = (
                "line",
                "section",
                "from_m",
                "to_m",
                "alignment_id",
                "bay_schedule_id",
                "budget_bays",
                "straight_bays",
                "special_bays",
                "reserved_bays",
                "held_bays",
                "held_m",
                "budget_girders",
                "budget_girder_m",
                "bearings",
                "support_positions",
                "mould_hours",
                "assembly_extra_hours",
                "selected_planning_method",
                "road_shift_bookings",
                "closed",
                "added_road_trips",
                "haul_drivers_per_shift",
                "haul_vehicles_per_front",
                "driver_hours_per_trip",
                "holds_on_road",
                "delivery_release",
                "loaded_beam_trips",
                "erection_lane_hours",
                "temporary_track_km",
                "calendar_days",
                "paid_total_method_and_casting_hours",
                "high_train_kg",
                "chart_demand_t",
                "erection_study_id",
            )
            yield dict(
                scope=scope,
                candidate=candidate,
                **{
                    k: (row["rail_feed_screen"] or {}).get(k)
                    for k in (
                        "gross_t",
                        "mean_axle_t",
                        "operating_max_axle_t",
                        "axle_group_review",
                        "mean_only_axles",
                        "girder_width_m",
                        "clear_channel_m",
                        "raised_cradle_review",
                    )
                },
                **{k: row[k] for k in keys},
                **{k + "_girders": counts.get(k, 0) for k in beams.RATES},
                material_adjustment_usd=row["measured_adjustment_usd"][
                    "measured_stock"
                ],
                stock_and_erection_usd=row["civil_scope_usd"][BASIS],
                special_increment_usd=premium,
                physical_acceptance=False,
            )

    for name in NAMES:
        data = study(name)["systems"]
        yield from emit(name, data["candidate_id"], data["elevated_orders"])
    for name, c in first["candidate"].items():
        yield from emit("opening " + name, c["cost"]["candidate"], c["orders"])


def turn_register(pair, out):
    """All opening turns and every metro turn below the minimum screen."""
    rows = []
    routes = {}

    def record(scope, candidate, order):
        screens = {
            k: v["speed_screen"] for k, v in order["rolling_stock_lines"].items()
        }
        total = minimum = 0
        for code, item in screens.items():
            turns = item["turn_review"]
            if (
                sum(t["minimum_radius_hold"] for t in turns)
                != item["minimum_radius_holds"]
            ):
                raise ValueError("Missing tight turns")
            total += item["turn_count"]
            minimum += item["minimum_radius_holds"]
            for t in turns:
                rows.append(
                    dict(
                        scope=scope,
                        candidate=candidate,
                        line=code,
                        alignment_id=item["alignment_id"],
                        **t,
                        physical_acceptance=False,
                    )
                )
        return dict(lines=len(screens), turns=total, minimum_radius_holds=minimum)

    opening = record("opening Together", pair["cost"]["candidate"], pair["service"])
    if len(rows) != opening["turns"]:
        raise ValueError("Incomplete opening geometry")
    example = max(
        (
            r
            for r in rows
            if r["line"] == "T03"
            and isclose(r["peak_kmh"], r["uncanted_cap_kmh"])
            and r["peak_kmh"] < pair["service"]["speed_cap_kmh"]
        ),
        key=lambda r: abs(r["signed_sweep_deg"]),
    )
    screens = [
        v["speed_screen"] for v in pair["service"]["rolling_stock_lines"].values()
    ]
    (lateral,) = {v["lateral_screen_m_s2"] for v in screens}
    (policy,) = {v["traction_policy"] for v in screens}
    for name in NAMES:
        system = study(name)["systems"]
        routes[name] = record(name, system["candidate_id"], system["service"])
    write_csv(out / "turn-limits.csv", rows)
    return dict(
        opening,
        traction_policy=policy,
        lateral_m_s2=lateral,
        minimum_inside_m=beams.MIN_RADIUS_M,
        held_turns=sum(v["held_turns"] for v in screens),
        limiting_example=example,
        metro=routes,
        unfit=sum(r["minimum_radius_holds"] for r in routes.values()),
        metro_turns=sum(r["turns"] for r in routes.values()),
    )


def curve_order(arc, design_kmh, lateral):
    """Isolate the curved pieces at one mapped turn. Adjacent works stay open."""
    angle = radians(abs(arc["signed_sweep_deg"]))

    def option(inside):
        outside = inside + beams.PITCH_M
        route = (inside + outside) / 2
        turn = dict(
            unsigned_sweep_rad=angle,
            candidate_inside_radius_m=inside,
            candidate_outside_radius_m=outside,
        )
        parts = beams._pieces(0, route * angle, "curve", turn=turn)
        if any(k.endswith("_hold") for _, _, k in parts):
            raise ValueError("Check actual arc fit before comparing curved pieces")
        return dict(
            inside_m=inside,
            outside_arc_m=outside * angle,
            limit_kmh=3.6 * sqrt(inside * lateral),
            tangent_m=route * tan(angle / 2),
            girders=2 * len(parts),
            premium_usd=fsum(2 * beams.RATES[k][deck.INDEX] for _, _, k in parts),
        )

    if arc["status"] != "candidate":
        raise ValueError("Cannot use an unresolved turn in a girder example")
    return dict(
        proposed=option(arc["candidate_inside_radius_m"]),
        at_design_speed=option((design_kmh / 3.6) ** 2 / lateral),
        financing_input=False,
        whole_section_difference_usd=None,
    )


def recovery_trial(pair, control):
    """Test moving recovery to stops with the timetable and orders unchanged.

    Keep the original maximum idle heat charge for the whole cycle. Moving
    the spare seconds does not create extra load. Calculate opportunity
    energy only, before taper or any interruption. This is not revenue,
    avoided consumption or a credit against installed equipment.
    """
    power, order = pair["power"], pair["service"]
    extra = BAT["unplanned_isolation_s"]
    turn = order["terminal_turnback_s"]
    peak = control["peak_s"]
    result = {}
    for code, line in order["rolling_stock_lines"].items():
        charging = power["lines"][code]
        visits = 2 * (line["station_calls"] - 2)
        live = 2 * (len(charging["stations"]) - 2)
        stays = line["dwell_s"] + extra
        seconds = power["idle_seconds"][code][0]
        terminal = (seconds - extra * visits) / 2
        if (
            not 0 <= terminal
            or not 0 < live <= visits
            or stays >= peak
            or not isclose(
                line["circulation_s"] + visits * extra + terminal * 2,
                peak * line["active_trainsets"],
            )
        ):
            raise ValueError("Insufficient recovery in the peak schedule")
        kw = charging["kw_per_face"] * BAT["reduced_power_fraction"]
        # Reduced-power supply at each end already leaves 40 s free.
        # No extra opportunity is counted at the reversing berths.
        window = stays - BAT["connection_seconds"] - BAT["unplanned_isolation_s"]
        at_end = turn - BAT["terminal_margin_seconds"] - BAT["unplanned_isolation_s"]
        original = charging["slower_margin_kwh"]
        supply = kw * (live * window + 2 * at_end) / 3600
        used = kw * (live * (window - extra) + 2 * at_end) / 3600 - original
        revised = supply - used
        result[code] = dict(
            extra_stop_s=extra,
            dwell_s=stays,
            intermediate_visits=visits,
            intermediate_charge_visits=live,
            per_end_recovery_s=terminal,
            free_berth_s=2 * peak - turn - terminal,
            original_margin_kwh=original,
            extra_live_seconds=live * extra,
            available_kwh=supply,
            required_kwh=used,
            margin_kwh=revised,
            lost_second_per_charge_kwh=kw * (live + 2) / 3600,
            lost_one_pulse_kwh=kw * max(window, at_end) / 3600,
            physical_acceptance=False,
            financing_input=False,
        )
    return result


def ledger(first, stages, parameters):
    pair = first["candidate"]["Together"]
    from . import reserve_orders, reserve_cases, reserve_system
    from .feeder_inputs import station_budget

    control = pair["cost"]
    selected = first["investment"]["Together"]
    revised = reserve_orders.opening(
        pair, reserve_cases.EARLY, reserve_system.PREFERRED
    )
    if (
        not isclose(revised["terms"]["installed"], selected["installed_m"])
        or revised["reserve_id"] != selected["physical_order"]
    ):
        raise ValueError("Opening investment differs from the quoted railway")
    opening = dict(
        control,
        trains=selected["fleet"],
        installed=selected["installed_m"],
        usd_m_per_km=selected["installed_m"] / control["km"],
        evaluation=selected["evaluation"],
    )
    groups = grouped(pair, BASIS)
    if not isclose(groups.pop("Installed total"), control["installed"]):
        raise ValueError("Reconcile purchase orders with installation")
    (f,) = stages["first"]["facilities"]
    order = stages["order"][0]
    item = order["rates"][BASIS]
    if (
        not isclose(item["installed"], f["installed"])
        or f["order"] != order["reserve_id"]
        or f["parent_assembly"] != order["assembly"]
        or f["reserve_evaluation"] != order["reserve_evaluation"]
    ):
        raise ValueError("Stage purchase and financing identities differ")
    return dict(
        price_basis=BASIS,
        price_year=LOCAL["price_year"],
        crossing_limit_per_km=PARAM["civil"]["max_crossing_packages_per_km"],
        handback_share=first_cash.P["handback_share"],
        ground_works={n: ground_works(study(n)) for n in ("Baghdad", "Mid-Euphrates")},
        stage=dict(
            candidate=order["candidate"],
            evaluation=order["reserve_evaluation"],
            assembly=order["reserve_id"],
            programme=identity(order["programme_bid"]),
            parent_programme=order["programme_id"],
            finance_evaluation=f["finance_evaluation"],
            lines=order["codes"],
            km=order["km"],
            stations=order["sites"],
            trains=order["fleet"],
            works_usd_m=stage_bill(order),
            foundations=foundation_schedule(order["delivery"]["quantities"]),
            deck={
                k: order["delivery"]["quantities"][k]
                for k in (
                    "straight_bays",
                    "special_bays",
                    "reserved_bays",
                    "budget_girders",
                    "held_bays",
                    "bearings",
                )
            },
            cars=order["cars"],
            final_test_hours=LOCAL["vehicle"]["final_test_hours"] * order["cars"],
            depot_access=order["programme_bid"]["depot_access"],
            concession_usd_m=life_cost(stages),
            installed_usd_m=f["installed"],
            annual_usd_m=item["opex"] + station_budget(order["sites"]),
            uses_usd_m=f["total"],
            usd_m_per_km=f["installed"] / order["km"],
        ),
        speed_control=dict(
            candidate=control["candidate"],
            evaluation=control["evaluation"],
            km=control["km"],
            installed_usd_m=control["installed"],
            works_usd_m=groups,
        ),
        opening=dict(
            assembly=selected["physical_order"],
            candidate=opening["candidate"],
            evaluation=opening["evaluation"],
            km=opening["km"],
            stations=opening["sites"],
            trains=opening["trains"],
            works_usd_m=revised["works"],
            foundations=foundation_schedule(pair["quantities"]),
            deck={
                key: pair["quantities"][key]
                for key in (
                    "budget_bays",
                    "budget_girders",
                    "straight_bays",
                    "special_bays",
                    "reserved_bays",
                    "held_bays",
                    "support_positions",
                    "bearings",
                    "mould_hours",
                    "assembly_extra_hours",
                )
            },
            cars=revised["series"]["cars"],
            hours_per_car=LOCAL["vehicle"]["final_test_hours"],
            final_test_hours=LOCAL["vehicle"]["final_test_hours"]
            * revised["series"]["cars"],
            station_support_hours_day=LOCAL["operation"]["station_hours_day"],
            installed_usd_m=opening["installed"],
            usd_m_per_km=opening["usd_m_per_km"],
        ),
        corner=corner(parameters["corner"], pair["service"]["speed_cap_kmh"]),
        legacy_imported=imported(
            parameters["legacy_imported"],
            dict(usd_m_per_km=f["installed"] / order["km"]),
        ),
        physical_acceptance=False,
        supplier_prices_confirmed=False,
    )


def publish(out, first, stages):
    parameters = EXAMPLE
    result = ledger(first, stages, parameters)
    config = parameters["operating_trial"]
    pair = first["candidate"]["Together"]
    survey = load_survey()["cases"]["Together"]
    result["crossing"] = bridge_threshold(pair, survey["profile"])
    runs = speed_trials(pair, survey, config)
    (alternative,) = speed_trials(pair, survey, config, policy="reaccelerate")
    if (
        alternative["construction"] != runs[0]["construction"]
        or alternative["evaluation"] == runs[0]["evaluation"]
    ):
        raise ValueError("Check matched construction and different speed profiles")
    limits = turn_register(pair, out)
    result["curves"] = limits
    result["curve_order"] = curve_order(
        limits["limiting_example"], runs[0]["cap_kmh"], limits["lateral_m_s2"]
    )
    result["recovery_trial"] = recovery_trial(pair, runs[0])
    write_csv(out / "speed-tests.csv", runs)
    write_csv(out / "deck-orders.csv", list(deck_orders(first)))
    by_speed = {r["cap_kmh"]: r for r in runs}
    # Trial rankings inform prototype testing. Neither is a timetable release.
    tests = [r for r in runs if r["charging_screen"]]
    if not tests:
        raise ValueError("No trial meets the reduced charging screen")
    if not set(config["comparison_kmh"]) <= by_speed.keys():
        raise ValueError("Speed example outside the trial")
    result["speed_test"] = dict(
        trials=len(runs),
        minimum_kmh=runs[-1]["cap_kmh"],
        years=SYSTEM["comparison_years"],
        real_discount=SYSTEM["discount_rate_real"],
        control=runs[0],
        reacceleration=alternative,
        comparisons=[by_speed[v] for v in config["comparison_kmh"]],
        least_capital=min(tests, key=lambda r: r["installed_usd_m"]),
        least_present_cost=min(tests, key=lambda r: r["present_total_usd_m"]),
    )
    (out / "cost-basis.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    speed_view.publish(out, result, runs)
    (out.parent / "COSTS.md").write_text(note(result))
    first["cost_basis"] = result


def life_cost(stages):
    """Phase 1 alone. Nominal cash paid to others, without principal or reserve deposits."""
    rows = stages["first"]["annual"]
    (f,) = stages["first"]["facilities"]
    if [r["year"] for r in rows] != list(range(1, first_cash.P["years"] + 1)):
        raise ValueError("Missing concession years")

    def total(*keys):
        return fsum(row[k] for row in rows for k in keys)

    cost = {
        "Installed railway": total("works"),
        "Formation and lender charges": total(
            "formation", "fees", "premium", "undrawn_fee"
        ),
        "Construction interest": total("build_interest", "bridge_interest"),
        "Operations and routine maintenance": total("operating"),
        "Renewals and handback": total("renewal_bill"),
        "Interest after opening": total("buyer_interest", "bank_interest"),
    }
    if not (
        isclose(cost["Installed railway"], f["installed"])
        and isclose(
            fsum(list(cost.values())[:3]) + f["working"] + f["debt_reserve"], f["total"]
        )
        and isclose(total("bank_principal", "buyer_principal"), f["bank"] + f["buyer"])
        and isclose(
            fsum(cost.values()),
            total("uses", "operating", "renewal_bill", "service")
            - f["working"]
            - f["debt_reserve"]
            - f["bank"]
            - f["buyer"],
        )
    ):
        raise ValueError("Reconcile works, operating years, debt and retained cash")
    return cost


def note(data):
    """Readable audit trail for both books and the front README."""
    stage, pair = data["stage"], data["opening"]
    legacy = data["legacy_imported"]
    foundation = stage["foundations"]
    girders = stage["deck"]
    access = stage["depot_access"]
    c = data["corner"]
    fast, slow = c["fast"], c["slow"]
    a, b = fast["beam_screen"], slow["beam_screen"]
    crossing = data["crossing"]
    s = data["speed_test"]
    other = s["reacceleration"]
    turns = data["curves"]
    arc = turns["limiting_example"]
    detail = data["curve_order"]
    outside, wider = detail["proposed"], detail["at_design_speed"]
    m09, t03 = (data["recovery_trial"][k] for k in ("M09", "T03"))
    control, build, life = s["control"], s["least_capital"], s["least_present_cost"]

    def money(v):
        return f"${v:,.1f}m"

    def table(values):
        amount = fsum(values.values())
        return "\n".join(
            f"| {name} | {money(v)} | {v/amount:.1%} |" for name, v in values.items()
        )

    def speed(r):
        return (
            f"| {r['cap_kmh']} | {r['m09_seconds']/60:.2f} | {r['t03_seconds']/60:.2f} | "
            f"{r['min_cycle_margin_s']:.1f} | {r['fleet']} | {r['grid_gwh']:.2f} | {r['pack_years']} |"
        )

    bg, me = (data["ground_works"][n] for n in ("Baghdad", "Mid-Euphrates"))
    ground_rows = "\n".join(
        f"| {name} | {w['ground_km']:.2f} | {money(w['deck_work_displaced_usd_m'])} | "
        f"{money(w['ground_works_usd_m'])} | {w['structure_change_fraction']:.1%} | "
        f"{money(w['installed_difference_usd_m'])} ({w['whole_network_change_fraction']:.1%}) |"
        for name, w in (("Baghdad", bg), ("Central Euphrates", me))
    )
    return f"""# How OpenSourceRail can lower the cost of an urban railway

[Investor brief](Iraqi-Railway-Company/Investor-brief.pdf) · [Investment plan](Iraqi-Railway-Company/Investment-plan.pdf) · [Calculation record](data/cost-basis.json) · [Published inputs](cost-basis.toml)

In Baghdad the company could use the same moulds for thousands of concrete beams, assemble trains in Iraqi workshops and support common equipment across the routes. That changes the cost of the **whole railway**. It also gives the operator a local source for repairs. Passengers, local authorities and maintenance teams can help decide where standard designs fit and where special work is worth the cost.

[Explore the bend and operating speeds offline](data/Speed-and-cost.html). Download the file and open it in a browser. Switch between the two alignments, then change only the timetable on the eastern Baghdad lines.

Each proposal uses one **{data['price_basis']} estimate** in **{data['price_year']} US dollars**. Optimisation here means reusing standard work, choosing ground or elevated construction by site, screening charging layouts and sizing service and workshops for the route. It does not establish the lowest achievable price. The published unit allowances assume repeat production, productive workshops, favourable foundations and volume purchases. Supplier offers, site investigations and independent review are still needed.

## The first four Baghdad lines

M09, T01, T02 and T03 would cover **{stage['km']:.1f} km** with {stage['stations']} stations and {stage['trains']} six-car trains. [Inspect the bill](Baghdad-stages/bills.csv) and [the construction programme](Baghdad-stages/construction.csv). The amounts include both tracks. Divide by route length once.

| Included in the first order | Installed | Share |
|---|---:|---:|
{table(stage['works_usd_m'])}
| **Works before financing** | **{money(stage['installed_usd_m'])}** | **100%** |

That is **${stage['usd_m_per_km']:.2f}m per route km**. The [funding plan](Baghdad-stages/README.md) needs **{money(stage['uses_usd_m'])}** through opening, including formation, interest, fees, working cash and debt reserves. The full Baghdad vision includes this work. Decide on the other four lines separately. The short survey alignments are contained in Phase 1.

[Review the priced labour, machinery and vehicles](Baghdad-stages/PRODUCTION.md) and [earlier package checks](Baghdad-stages/DELIVERY.md). Guarantee double the Baghdad trade rate, with retention and shift premiums. Allow for installation, transport and simultaneous sites. Deduct the work already inside unit prices. The first order covers stations, trains, depot workshops and the train factory. Hired equipment and labour can sit inside fabrication or delivered prices. Check inclusions before adding payroll. The financial allowance for work can change only with a credible handover programme.

Seek three outer depots on T01, T02 and T03. M09 would use the T01 and T03 depots. The depot budget includes {money(access['direct_m'])} for track access and switches, plus {money(access["road_cost_m"])} for road access. The yearly estimate includes {access['empty_km_year']:,.0f} empty train-km between the depots and service lines. Obtain a timed movement plan and surveyed connection prices before accepting the budget.

### What the company would spend over 35 years

| Phase 1 alone | Nominal cash cost | Share |
|---|---:|---:|
{table(stage['concession_usd_m'])}
| **Total across 35 years** | **{money(fsum(stage['concession_usd_m'].values()))}** | **100%** |

This is the sum paid over time, before tax. Routine operations and maintenance including feeders in the first complete service year cost {money(stage['annual_usd_m'])}. Operating prices and fares then increase by {first_cash.P['inflation']:.0%} a year in dollars. The company pays for replacements when due. It also allows {data['handback_share']:.0%} of installed value, indexed to year 35, to return the railway in serviceable condition. The total excludes loan principal, equity distributions and transfers into reserves. Counting those alongside the assets or bills they pay for would duplicate cost. Opening liquidity stays in the funding requirement. The return calculation uses the actual dates of investor payments and dividends. See [the first order and the later subscription](Baghdad-stages/plan.json).

## Where the design can save money

1. **Use a standard kit for ordinary work.** Reuse 20 m concrete beam moulds, platform panels, bearing details and lifting equipment. Price the exceptions, including curves, crossings, difficult ground, accessible circulation, diversions and night work.
2. **Set speed to suit the street.** A lower local cap can let the railway turn inside an existing corridor. A short delay may avoid an expensive diversion. Verify the effect on train cycles, waiting time, depot capacity and the passenger's full journey.
3. **Buy common parts and build skills locally.** Use commercial off-the-shelf drives, embedded computers, sensors and power electronics where they meet railway duty. Compare mass-produced bus components with their required protection, cooling, enclosures, connectors and support. Check [factory prices](local-production.toml) and [energy equipment](energy.toml).
4. **Share control software across the railway.** OpenSourceRail develops code for protection, interlocking, train management, doors, dispatch and recording. Common controllers and maintained software can avoid repeated licence fees and custom boards. Keep qualified protection hardware, independent braking, integration, cybersecurity, validation, training, spares and updates in the enquiry. [FUXA, the gateway and ERPNext](../../deployment/README.md) handle supervision and business records. They cannot authorise movements.

### Where ground track can more than halve the cost of structures

On the mapped suburban routes, reserve a fenced strip and separate every public crossing. Keep the train service, speed, route and station locations fixed. For each network, subtract the structures that both layouts need. Then cost the elevated spans, supports and delivery work that disappear and the protected ground works that take their place.

| Six-minute service | Ground km | Extra deck avoided | Ground works | Reduction on those works | Net reduction on the whole railway |
|---|---:|---:|---:|---:|---:|
{ground_rows}

The Baghdad calculation includes {bg['access_packages']:,} crossing packages, {bg['culverts']} culverts and {bg['ramps']} ramps. It also pays for earthworks, reinforced slabs, fencing, drainage, security and rescue access. A major crossing may require several packages. The route screen allows at most {data['crossing_limit_per_km']:g} mapped crossing packages per km on a proposed ground section including its approaches. Verify the roads, utilities, flood levels, emergency access and available land in the field.

On the whole Baghdad network the difference between the two structural bills is {money(bg['deck_work_displaced_usd_m']-bg['ground_works_usd_m'])}. Stations save another {money(bg['station_difference_usd_m'])}, additional solar generation and stationary storage cost {money(-bg['power_difference_usd_m'])}, and design, tests and other allowances fall by {money(bg['indirect_difference_usd_m'])}. Track, trunk bridges and trains are still needed. The cost change already appears in the [network estimates](METROPOLITAN.md). The calculation holds {bg['trains']} trains and a {bg['cap_kmh']} km/h cap in Baghdad. The independent Central Euphrates network uses {me['trains']} trains. Do not deduct these amounts again from the more frequent peak service, construction orders or investor calls.

### A few seconds can change where a line fits

Imagine two station centres each {c['stop_to_intersection_m']} m from the point where their approach lines meet. The tracks are {c['track_spacing_m']} m apart. Use the inside track to set speed in both directions. The table shows that track’s distance and running time. The route turns {c['turn_degrees']} degrees. Both paths connect the same stops. With no allowance for track banking, square the speed in metres per second, then divide by the lateral acceleration limit of {c['lateral_m_s2']} m/s² to get the minimum circular radius. A train accelerates and brakes at {c['acceleration_m_s2']} m/s² on level track. The times exclude equal station dwell.

| Illustrative maximum | Radius | Arc length | Full leg | Running time |
|---|---:|---:|---:|---:|
| {fast['cap_kmh']:.1f} km/h | {fast['radius_m']:.0f} m | {fast['arc_m']:.1f} m | {fast['distance_m']:.1f} m | {fast['motion_s']:.2f} s |
| {slow['cap_kmh']:.1f} km/h | {slow['radius_m']:.0f} m | {slow['arc_m']:.1f} m | {slow['distance_m']:.1f} m | {slow['motion_s']:.2f} s |

For **{c['delay_s']:.1f} additional seconds**, the smaller curve passes **{c['land_difference_m']:.1f} m closer to the street corner** along its bisector. The arc is half as long. On the outer track the time rises from {fast['outer_motion_s']:.2f} to {slow['outer_motion_s']:.2f} seconds. The straight approaches lengthen and the full route grows by {slow['distance_m']-fast['distance_m']:.1f} m. Halving the civil cost of a difficult section is a target to investigate. The radius calculation alone earns no discount.

### Which part of the bill halves?

Use Baghdad’s [girder rules](../Baghdad/engineering/mechanical/civil/alignment_beams.py) on both tracks. Allow up to {a['span_limit_m']} m between supports and test the inside and outside girders. Assume clear approaches, with through beams at both platforms. A straight girder still costs money. The last column counts only the extra work of producing a curve.

| Maximum | Spans | Standard straight girders | Short straight girders | Curved girders | Curving premium |
|---|---:|---:|---:|---:|---:|
| {fast['cap_kmh']:.1f} km/h | {a['bays']} | {a['straight_girders']} | {a['closure_girders']} | {a['curved_girders']} | ${a['curved_increment_usd']:,.0f} |
| {slow['cap_kmh']:.1f} km/h | {b['bays']} | {b['straight_girders']} | {b['closure_girders']} | {b['curved_girders']} | ${b['curved_increment_usd']:,.0f} |

At ${a['curved_increment_usd']/a['curved_girders']:,.0f} extra per curved girder, swapping {a['curved_girders']-b['curved_girders']} of them for standard pieces removes **${a['curved_increment_usd']-b['curved_increment_usd']:,.0f} of fabrication work**. Both layouts still need {a['bays']} spans, {a['supports']} supports, {a['bearings']} bearings and ${a['closure_increment_usd']:,.0f} of extra work on short straight pieces.

**Price the entire bend.** On a line that already has a casting yard and the same two stations, the fast alignment needs ${a['direct_section_usd_m']:.3f}m for the deck, foundations, delivery, track, utility and access allowances. The slower one needs ${b['direct_section_usd_m']:.3f}m. The extra straight length absorbs part of the fabrication saving. The net change on this work is **${c['section_difference_usd_m']*1e6:,.0f} ({c['section_fraction']:.1%})** before design fees and risk.

To halve that direct bill, the faster layout would also need to incur at least **${c['avoidable_work_to_halve_usd_m']:.3f}m** of avoidable work. Double the slower bill and subtract the faster bill to get this threshold. A major diversion might qualify. No site has been credited with that saving.

For a site decision, survey the alternative paths. Include transitions, easements, clearances, grades, foundations, utilities, buildings, construction access, bearing angles, special beams and the full crossing. Compare the two bills at the same capacity, accessibility and safety requirements. A bridge can remain necessary at either speed. Verify the tighter inside track, transition lengths, comfort, platform interfaces and train clearance before accepting any bend.

**A real site to survey.** On the {crossing['line']} survey section, the protected crossing from km {crossing['start_m']/1000:.3f} to {crossing['end_m']/1000:.3f} is {crossing['protected_m']:.2f} m long. Its ${crossing['allowance_usd']:,.0f} bridge allowance includes {crossing['supports']} supports. If surveyors can shorten the protected length by {crossing['shorter_by_m']:.2f} m to {crossing['threshold_m']} m without losing clearances, one support allowance and the extra deck length would fall away. That is ${crossing['conditional_reduction_usd']:,.0f} before realignment costs. See the [crossing register](First-lines/site-checks.csv). The budget retains the full crossing. Neither example reduces an investor’s cash requirement.

### How the train takes the turns in Baghdad

Apply the speed limit to the track with the smaller radius. On {arc['line']} near km {arc['vertex_chainage_m']/1000:.3f}, the inside track has a radius of {arc['candidate_inside_radius_m']:.2f} m. With no banking, the limit of {turns['lateral_m_s2']} m/s² brings the train down to {arc['peak_kmh']:.1f} km/h. Use the same alignment for the beam order and timetable. Allow for the longer outer arc. The [turn register](data/turn-limits.csv) lists all {turns['turns']} proposed bends on the opening, including {turns['held_turns']} with unresolved civil details. Across the {len(turns['metro'])} independent proposals, {turns['unfit']} of {turns['metro_turns']:,} bends fall below the {turns['minimum_inside_m']:g} m minimum inside radius. The register identifies each of these for redesign. Provisional running times carry those holds.

**What one turn costs.** The proposed {arc['line']} bend needs {outside['girders']} curved girders. Its outside arc measures {outside['outside_arc_m']:.2f} m, within one span. To carry {control['cap_kmh']} km/h through that turn the inside radius would have to reach {wider['inside_m']:.0f} m. The outside arc would then measure {wider['outside_arc_m']:.2f} m, requiring {wider['girders']} girders in all. This doubles the fabrication premium from ${outside['premium_usd']:,.0f} to ${wider['premium_usd']:,.0f}. Other nearby bends limit speed too. Check the tangents, piers, adjacent spans and stations together before deciding if a wider curve even fits.

**Accelerate once between stops.** Where a bend limits speed, hold the highest steady speed that fits the leg, then brake for the platform. Compare this with accelerating again after each restriction. With the same track and {control['peak_s']}-second departures, annual traction energy falls from {other['train_gwh']:.1f} to {control['train_gwh']:.1f} GWh. The M09 charging dwell falls from {other['m09_dwell_s']:g} to {control['m09_dwell_s']:g} seconds. T03 takes {control['t03_seconds']-other['t03_seconds']:.1f} seconds longer end to end. The opening needs {control['fleet']} trains instead of {other['fleet']}. After paying for the extra train, the reduced need for charging and power equipment cuts the installed bill by {money(other['installed_usd_m']-control['installed_usd_m'])}. This change is already in the estimate.

### How speed affects an engineering example

For the two eastern Baghdad survey sections only, hold the M09 and T03 alignments, station sites, vehicle design and {control['peak_s']}-second peak fixed. Recalculate dwell, charging faces, heat and reduced charging power, fleet including spares, solar, imports and pack replacements. The margin is the shortest spare time for a round trip on either line across peak, shoulder and quiet hours. There is no civil saving on the unchanged track.

| Operating cap (km/h) | M09 minutes | T03 minutes | Margin (s) | Trains | Grid GWh/year | Pack years |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(speed(r) for r in [control,*s['comparisons'],build,life])}

The [speed tests](data/speed-tests.csv) cover {s['trials']} caps from {s['minimum_kmh']} to {control['cap_kmh']} km/h. The lowest installed cost occurs at {build['cap_kmh']} km/h with only {build['min_peak_margin_s']:.1f} seconds spare at peak. The lowest {s['years']}-year present cost at {s['real_discount']:.0%} real occurs at {life['cap_kmh']} km/h. Its advantage depends heavily on assumed battery life. The fleet grows from {control['fleet']} to {life['fleet']} trains and the journey takes about {(life['m09_seconds']-control['m09_seconds'])/60:.1f} minutes longer on M09. Test reliability, battery ageing, real journeys and lost demand before changing the {control['cap_kmh']} km/h design cap. This comparison counts installed works, {s['years']} years of operations and the renewals needed to serve those years. Replacements at the end of year {s['years']} still enter concession cash for the following year.

**Prove the train diagrams before ordering.** At {control['cap_kmh']} km/h the least recovery is {control['min_peak_margin_s']:.1f} seconds at peak and {control['min_shoulder_margin_s']:.1f} on the shoulder. If trains alternate between two reversing berths and absorb all spare time at the ends, even a balanced split leaves only {control['two_berth_free_s']:.1f} seconds free in one berth. For a stub where a departing and arriving train each clear a full train length from or to rest, they need at least {control['stub_clear_lower_bound_s']:.1f} seconds together, before route release. That arrangement fails the time check. Check crossovers and separate arrival and departure paths.

**Test a {m09['dwell_s']:g}-second stop.** Move {m09['extra_stop_s']:g} seconds from recovery into each intermediate visit. With the same peak fleet and interval, split the remaining time evenly between the ends. The train could use the extra time to finish connecting and charge. Allow for all the original auxiliary loads. At {BAT['reduced_power_fraction']:.0%} output with a {BAT['unplanned_isolation_s']:g}-second loss at each connection, compare available charging energy with the requirement over one round trip.

| Line | Time free per reversing berth | Spare kWh at {control['m09_dwell_s']:g} s | Spare kWh at {m09['dwell_s']:g} s | kWh lost if the longest charge fails |
|---|---:|---:|---:|---:|
| M09 | {m09['free_berth_s']:.1f} s | {m09['original_margin_kwh']:.2f} | {m09['margin_kwh']:.1f} | {m09['lost_one_pulse_kwh']:.1f} |
| T03 | {t03['free_berth_s']:.1f} s | {t03['original_margin_kwh']:.2f} | {t03['margin_kwh']:.1f} | {t03['lost_one_pulse_kwh']:.1f} |

Those {m09['extra_stop_s']:g} seconds add {m09['extra_stop_s']*m09['intermediate_visits']/2/60:.1f} minutes to an M09 passenger’s end-to-end trip and {t03['extra_stop_s']*t03['intermediate_visits']/2/60:.1f} to T03. The extra opportunity to charge cannot cover a repeated loss of the longest connection. Trial the switches, route release, braking, charging in heat, failure recovery and actual passenger loads. The model takes no financial credit for this experiment.

This engineering example assumes that trains rotate between lines to spread wear across the active fleet, with no credit for spares. Compare the separate cycle counts in the speed tests against {BAT['cycles']:,} cycles or {BAT['calendar_years']} years, whichever comes first. Where the table flags a need for rotation, prove depot access and the exchange plan or budget earlier replacements.

## Legacy imported costs for comparison only

Use the complete Phase 1 railway here, including one ring and three through routes with ground sections. The two sections above have no stand-alone depot arrangement and are excluded as investment options.

Lahore’s Orange Line is a historical example with [imported trains]({legacy['train_source']}) and local civil works. The [project description]({legacy['scope_source']}) lists {legacy['length_km']:.2f} km, including {legacy['cut_cover_km']:.2f} km of cut-and-cover construction, {legacy['stations']} stations and {legacy['sets']} five-car sets. The [April {legacy['year']} works estimate]({legacy['cost_source']}) combines {money(legacy['civil_usd']/1e6)} of civil work, {money(legacy['equipment_usd']/1e6)} of electrical and mechanical work, {money(legacy['premium_usd']/1e6)} of project premium and {money(legacy['contingency_usd']/1e6)} of contingency. Use the published total, which differs from its rounded rows by one dollar.

| Works before financing | Year of estimate | Route km | All works | Per route km |
|---|---:|---:|---:|---:|
| OpenSourceRail, Baghdad Phase 1 | {data['price_year']} | {stage['km']:.2f} | {money(stage['installed_usd_m'])} | ${stage['usd_m_per_km']:.2f}m |
| Legacy imported example, Lahore | {legacy['year']} | {legacy['length_km']:.2f} | {money(legacy['total_usd']/1e6)} | ${legacy['usd_m_per_km']:.2f}m |

Baghdad’s estimated installed cost per kilometre is **{legacy['gap_fraction']:.1%} below** that historical figure in original dollars. The gap describes scale. The routes, civil conditions, capacity, procurement, years and cost boundaries differ. The comparison supplies no price to the Iraqi estimates or financing. There is no matched imported operating or renewal offer.

A buyer can verify a saving by obtaining a delivered import offer against the same train capacity, timetable, civil designs, sites, installation, acceptance and support period. Sum each complete bill first, including parts, delivery, training, maintenance and renewals at the same price date. Compare the two totals, with financing shown separately. Do not sum percentage savings or apply a single discount to each item.

## What the estimate depends on

For Phase 1, allow {girders['straight_bays']:,} straight spans, {girders['special_bays']:,} special spans and {girders['reserved_bays']:,} reserved spans. This includes {girders['budget_girders']:,} girders and {girders['bearings']:,} bearing positions. Confirm construction methods for {girders['held_bays']:,} spans on hold.

Across Phase 1, the [foundation calculation](local_cost.py) allows for additional shafts at {foundation['affected_support_share']:.0%} of {foundation['route_supports']:,} route supports and rounds the same fraction separately on each of {foundation['elevated_platforms']} island platforms. That gives {foundation['extra_guideway_shafts']} route shafts and {foundation['extra_station_shafts']} platform shafts, each {foundation['bored_length_m']} m deep. Investigate soil, hydraulics and working space before relying on {foundation['bored_m']:,} m of drilling. These quantities assume favourable ground.

The factory allows {pair['hours_per_car']:g} hours per car for final inspection. That adds {stage['final_test_hours']:,} hours across {stage['cars']} cars beyond assembly checks. Operations allow {pair['station_support_hours_day']:g} hours of daily station support per site in addition to security and shop staff. Verify the inspection plan, actual tasks, accessible assistance and emergency response. The estimate depends on efficient work as well as favourable unit prices. Reprice any missing people, equipment or time before ordering.

## Evidence and limits

The [series-production calculator](factory.py) uses Iraqi material and labour inputs, plant bookings and provisional equipment rates. The shared engineering tables retain their original sensitivity studies. This proposal uses their first series schedule, consistent with the original staged order. The 38 kW station service load and 270 t structural load check stay in force. The [previous price studies](https://github.com/modernecotech/OpenSourceRail/tree/7405e8f6abc9c2bcfac2aea1a86e58379ac9e79e/cities/Iraq) retain their own scope.

Rebuild with `python3 -m cities.Iraq.publish`. The [calculation](affordability.py) reconciles the complete works groups with the cash account and keeps the legacy estimate outside it. The Iraqi battery proposal is a separate engineering case from the passive-wheel platform reference. Obtain matched bids, site evidence, industry qualification and independent railway approval.
"""
