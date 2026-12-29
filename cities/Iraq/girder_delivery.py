"""Quantity-led price and calendar for the Iraqi concession girder orders.

The Baghdad alignment evaluator defines the candidate pieces and interface
holds. The family evaluator supplies the 20 m handling envelope and the
rates. Neither a provisional pair nor a modelled lift releases a design.
"""

from collections import Counter
from functools import lru_cache
from itertools import groupby
from math import ceil, fsum, isclose
from typing import NamedTuple

from cities.Baghdad.engineering.mechanical.civil import (
    alignment_beams as beams,
    family_comparison as family,
    rail_fed_erection as erection,
)
from engineering.station_rail.common import identity
from . import local_cost
from .factory import BAT
from .survey import PARAM

DELIVERY = PARAM["delivery"]
E = erection.load_assumptions()
D, PRICES = E["delivery"], E["prices"]
YARD = erection.yard_layout(E)
SPAN = erection.SPAN_M
SHIFT = erection.SHIFT_H
SOURCE_RATE = local_cost.SHARED_RATE
INDEX = family.CASES.index(SOURCE_RATE)
BASIS = local_cost.LOCAL["price_basis"]
SHOP = family.read_toml(family.vehicle.PROTOTYPE / "shop-rates.toml")["rates"]
MATERIALS = dict(concrete=local_cost.concrete(local_cost.MIX), bar=local_cost.STEEL)


class Bay(NamedTuple):
    start: float
    end: float
    family: str
    girder_m: float  # total for both tracks
    hold: str = ""


def takeoff(rows, start, end):
    """Clip at ground limits. Reserve a full pair for each 20 m of a hold."""
    last = start
    for row in rows:
        a, b = row["reference_start_m"], row["reference_end_m"]
        lo, hi = max(a, start), min(b, end)
        if hi - lo <= beams.EPS:
            continue
        if abs(lo - last) > 0.001:
            raise ValueError("Discontinuous deck inventory")
        last = hi
        name = row["family"]
        if name.endswith("_hold"):
            count = ceil((hi - lo - beams.EPS) / SPAN)
            for j in range(count):
                yield Bay(
                    lo + (hi - lo) * j / count,
                    lo + (hi - lo) * (j + 1) / count,
                    "reserved",
                    2 * SPAN,
                    name,
                )
            continue
        lengths = [v["arc_length_m"] for v in row["track_pieces"].values()]
        if (
            len(lengths) != 2
            or not 0 < min(lengths) <= max(lengths) <= SPAN + beams.EPS
        ):
            raise ValueError("Girder length outside stock envelope")
        if lo > a + beams.EPS or hi < b - beams.EPS:
            # Keep a full material and handling allowance plus short-piece
            # work until the exact deck-to-ramp interface is detailed.
            name = "short_curved_ugirder" if "curved" in name else "short_closure"
            yield Bay(lo, hi, name, 2 * SPAN, "boundary_hold")
        else:
            yield Bay(lo, hi, name, min(2 * SPAN, fsum(lengths)))
    if abs(end - last) > 0.001:
        raise ValueError("Unpriced end of deck inventory")


def inventory(bays, closed=False):
    names = Counter(p.family for p in bays)
    holds = Counter()
    for p in bays:
        if p.hold:
            holds[p.hold + "_m"] += p.end - p.start
    detail = {k: 2 * n for k, n in names.items()}
    detail.update(holds)
    special = sum(names[k] for k in beams.RATES)
    if names["straight_20m"] + special + names["reserved"] != len(bays):
        raise ValueError("Unpriced girder family")
    return dict(
        bay_schedule_id=identity([closed, list(bays)]),
        closed=closed,
        budget_bays=len(bays),
        budget_girders=2 * len(bays),
        bearings=8 * len(bays),
        support_positions=len(bays) + int(not closed),
        straight_bays=names["straight_20m"],
        special_bays=special,
        reserved_bays=names["reserved"],
        held_bays=sum(bool(p.hold) for p in bays),
        held_m=fsum(holds.values()),
        budget_girder_m=fsum(p.girder_m for p in bays),
        beam_screen=detail,
    )


@lru_cache(maxsize=1024)
def handling_stock(count):
    # Exact count at 20 m. This envelope governs the handling, end details,
    # supports and interfaces. It does not set route or temporary rail length.
    if not 1 <= count <= 15000:
        raise ValueError("Outside stock study")
    result = family.evaluate_high_load(
        route_km=count / 50,
        selected_family="U",
        selected_span_m=SPAN,
        high_train_mass_kg=BAT["high_kg"],
    )
    stock = next(
        r
        for r in result["rows"]
        if r["shared_pier"] and r["section"]["depth_m"] == 1.55
    )
    if (
        stock["load_case_train_kg"]["high"] != BAT["high_kg"]
        or stock["full_standard_bays"] != count
        or stock["supports"] != count + 1
        or stock["bearings"] != 8 * count
        or stock["placements"] != 2 * count
    ):
        raise ValueError("Recheck battery loading and paired stock takeoff")
    return dict(
        stock, high_axle_t=max(result["load_cases"]["high"]["axle_kg_per_car"]) / 1000
    )


def rail_checks(stock):
    gross = stock["actions"]["mass_t"] + D["flatbed_tare_t"]
    axle = gross / D["flatbed_axles"]
    limit = stock["high_axle_t"]
    return dict(
        gross_t=gross,
        mean_axle_t=axle,
        operating_max_axle_t=limit,
        axle_group_review=axle > limit,
        mean_only_axles=ceil(gross / limit),
        girder_width_m=stock["section"]["width_m"],
        clear_channel_m=stock["section"]["clear_channel_m"],
        raised_cradle_review=stock["section"]["width_m"]
        > stock["section"]["clear_channel_m"],
        release=False,
    )


def seam_adjustment(stock):
    # A closed loop shares its start and end support. Keep all end bearings.
    updated = family.cost(
        dict(stock, supports=stock["supports"] - 1), local_cost.MIX, SHOP, MATERIALS, []
    )[SOURCE_RATE]
    old = stock["standard_only_cost_cases"][SOURCE_RATE]["installed_breakdown_usd"]
    return fsum(
        updated["installed_breakdown_usd"][k] - old[k]
        for k in ("materials", "supports")
    )


def material_adjustment(stock, total_m):
    """Only the length-dependent portion of the common bill changes.

    The cost evaluator is affine in length for a fixed 20 m section, strands,
    support and end details. Use the mean of both tracks for these terms only.
    No reductions to handling class, bearings, placements, moulds or checks.
    """
    length = total_m / stock["beams"]
    if not 0 < length <= SPAN + beams.EPS:
        raise ValueError("Invalid ordered stock length")
    sec = stock["section"]
    shorter = dict(
        stock,
        span_m=length,
        section=dict(
            sec, volume_m3=length * sec["area_m2"] + sec["local_thickening_m3"]
        ),
    )
    rate = family.cost(shorter, local_cost.MIX, SHOP, MATERIALS, [])[SOURCE_RATE]
    old = stock["standard_only_cost_cases"][SOURCE_RATE]["installed_breakdown_usd"]
    new = rate["installed_breakdown_usd"]
    return fsum(
        new.get(k, 0) - old.get(k, 0)
        for k in ("materials", "fabrication", "stressed_after_landing")
    )


def site_run(bays, rail, hours, rate, start):
    """Schedule an ordered front with the shared erection-study assumptions.

    Pace releases by cumulative mould-hours and pier availability. Keep
    changeovers on the casting bed and assembly on site. Charge separately for
    isolated road access windows between launcher advances. This remains a
    continuous productivity calculation, subject to a contractor shift plan.
    """
    n = len(bays)
    starters = D["starter_bays_each_end"] if rail else 0
    exposed = ceil((n - starters) * D["overhead_exclusion_pct"] / 100)
    bypass = (
        {starters + j for j in erection.exposure_schedule(n - starters, exposed)}
        if rail
        else set()
    )
    distance = D["yard_to_deck_rail_km_each"]
    elapsed = occupied = assembly = 0.0
    windows = []
    for i, p in enumerate(bays):
        # Reserve road placement at every unresolved interface. The quotes
        # must still establish street access and the ability to resume feed.
        road = not rail or i < starters or i in bypass or bool(p.hold)
        extra = beams.EXTRA_ASSEMBLY_H.get(p.family, 0)
        assembly += extra
        occupied += 2 * (D["mould_cycle_h"] + beams.CHANGEOVER_H.get(p.family, 0))
        released = D["initial_stock_per_yard"]
        cast = max(
            (2 * (i + 1) - released) / D["cast_pieces_per_yard_day"],
            (occupied - released * D["mould_cycle_h"]) / (24 * D["moulds_per_yard"]),
        )
        pier = (i + 1 - D["initial_released_bays_each_end"]) / D[
            "additional_pier_releases_per_end_per_day"
        ]
        elapsed = max(elapsed, cast, pier)
        if road:
            work = SHIFT * 2 / rate + extra
            elapsed += work / (
                (SHIFT if rail else hours) * D["road_front_availability"]
            )
            windows.append(work)
        else:
            work = (
                2 * erection.feed_hours(distance, D)
                + D["launcher_hours_per_standard_bay"]
                + D["track_extension_and_ground_check_h_per_bay"]
                + extra
            )
            elapsed += work / (hours * D["launcher_front_availability"])
            windows.append(0)
        if rail:
            elapsed += D["after_landing_deck_release_h"] / 24
        distance += (p.end - p.start) / 1000
    bookings = sum(ceil(fsum(g) / SHIFT) for road, g in groupby(windows, bool) if road)
    return dict(
        bays=n,
        road_bays=sum(bool(h) for h in windows),
        road_shifts=bookings,
        mould_hours=occupied,
        assembly_extra_hours=assembly,
        days=elapsed,
        ready_day=start + elapsed,
    )


def haul_staff(crew, trips, rate, booked):
    """Match truck and driver concurrency to the crane. Preserve haul payroll."""
    drivers = [r for r in crew if r["role"].startswith("Haul driver")]
    total = sum(r["paid_hours"] for r in drivers)
    if (
        not trips
        or not drivers
        or sum(r["staffed_front_shifts"] for r in drivers) != booked
    ):
        raise ValueError("Reconcile paid road shifts")
    # The common haul evaluator prices each loaded round trip by time.
    hours = total / trips
    per_shift = ceil(rate * hours / SHIFT)
    remaining = trips
    for r in drivers:
        shifts = r["staffed_front_shifts"]
        take = min(remaining, ceil(trips * shifts / booked))
        if take * hours > shifts * SHIFT * per_shift:
            raise ValueError("More drivers or vehicles required")
        r.update(posts_per_front=per_shift, paid_hours=take * hours)
        remaining -= take
    if remaining or sum(r["paid_hours"] for r in drivers) != total:
        raise ValueError("Haul hours out of balance")
    return per_shift, hours


def delivery(bays, km, mode, *, closed=False):
    """Adjust the common erection estimate for the actual order and calendar."""
    count = len(bays)
    quantities = inventory(bays, closed)
    stock = handling_stock(count)
    kind, hours = erection.METHODS[mode]
    rail = kind == "rail"
    act = erection.compare_method(
        kind,
        hours,
        bays=count,
        residual_m=0,
        stock=stock,
        params=E,
        exclusion_pct=D["overhead_exclusion_pct"],
        yard=YARD,
        shared_offsite_yard=not rail,
    )
    if not isclose(bays[-1].end - bays[0].start, 1000 * km, abs_tol=0.001):
        raise ValueError("Mismatched order length")
    if rail and (D["meeting_bays"] != 1 or YARD["independent_feed_paths"] != 1):
        raise ValueError("Check launch meeting and feed allowances")
    cut = (count - 1) // 2
    fronts = [bays[:cut], bays[:cut:-1]] if rail else [bays]
    meet = bays[cut] if rail else None
    rate = stock["standard_only_cost_cases"][SOURCE_RATE]["placements_per_shift"]
    if not rate or rate != stock["placements_per_shift"]:
        raise ValueError("Unmatched crane productivity")
    start = act["setup_and_initial_release_days"]
    runs = [site_run(b, rail, hours, rate, start) for b in fronts]
    road_bays = sum(f["road_bays"] for f in runs) + int(rail)
    extra_trips = 2 * road_bays - act["public_road_beam_trips"]
    if extra_trips < 0 or road_bays > count or (rail and road_bays == count):
        raise ValueError("Missing lifted girders")
    booked = sum(f["road_shifts"] for f in runs)
    finish = max(f["ready_day"] for f in runs)
    if rail:
        extra = beams.EXTRA_ASSEMBLY_H.get(meet.family, 0)
        booked += ceil((SHIFT * 2 / rate + extra) / SHIFT)
        finish += D["meeting_days"] + extra / (SHIFT * D["road_front_availability"])
        runs[-1]["mould_hours"] += 2 * (
            D["mould_cycle_h"] + beams.CHANGEOVER_H.get(meet.family, 0)
        )
        runs[-1]["assembly_extra_hours"] += extra
    launcher_days = sum(ceil(f["days"]) for f in runs) if rail else 0
    crew = erection.crews(E, rail, launcher_days, booked, hours, 2 * road_bays, 1)
    haul_posts, round_trip = haul_staff(crew, 2 * road_bays, rate, booked)
    cast_shifts = sum(
        max(
            ceil(
                2
                * (f["bays"] + int(rail and f is runs[-1]))
                / D["cast_pieces_per_yard_day"]
            ),
            ceil(f["mould_hours"] / D["moulds_per_yard"] / 24),
        )
        for f in runs
    )
    casting = [
        dict(
            r,
            staffed_front_shifts=cast_shifts,
            paid_hours=r["posts_per_front"] * cast_shifts * SHIFT,
        )
        for r in act["yard_shifts"]
    ]
    dry = launcher_days - act["launcher_dry_hire_days_across_fronts"]
    temp_km = km + 2 * D["yard_to_deck_rail_km_each"] if rail else 0
    lane_shifts = booked - act["road_plant_shift_bookings"]
    base = act["cases"][SOURCE_RATE]

    def unit(key):
        return PRICES[key][INDEX]

    changes = dict(
        measured_stock=material_adjustment(stock, quantities["budget_girder_m"]),
        lane_shifts=lane_shifts * family.TRIALS["closure_usd_shift"][INDEX],
        seam=seam_adjustment(stock) if closed else 0.0,
    )
    if rail:
        direct = stock["standard_only_cost_cases"][SOURCE_RATE][
            "installed_breakdown_usd"
        ]
        haul_and_lift = (direct["haul"] + direct["erection"]) / (2 * count)
        changes.update(
            interface_road_fallback=extra_trips
            * (haul_and_lift - unit("power_consumables_usd_per_launched_girder")),
            hire=dry
            * (
                unit("launcher_dry_use_usd_day_each")
                + unit("flatbed_dry_use_usd_day_each")
            ),
            payroll=fsum(r["cost_usd"][SOURCE_RATE] or 0 for r in crew)
            - base["temporary_and_other_costs_usd"]["launcher_payroll"],
            lease=2
            * (finish - act["calendar_days"])
            * YARD["area_m2"]
            * unit("yard_temporary_land_lease_usd_m2_day"),
            temporary_track=(temp_km - act["temporary_track_km"])
            * unit("temporary_track_installed_and_recovered_usd_km"),
        )
    elif mode == "road_extended":
        # Apply the second shift differential to both operated crane and haul
        # on the proportion of booked shifts after 14:00. Separate day crew.
        operated = base["road_allowance_usd"]
        changes["late_shift"] = (
            (operated["haul"] + operated["erection"])
            * (booked // 2)
            / booked
            * DELIVERY["late_shift_premium"]
        )
    charge = (
        base["installed_standard_stock_usd"]
        - base["common_scope_breakdown_usd"]["common_elevated_scope"]
        + fsum(changes.values())
    )
    return dict(
        **quantities,
        route_km=km,
        dedicated_yards=2 * int(rail),
        launcher_sets=2 * int(rail),
        selected_planning_method=mode,
        civil_physical_id=stock["physical_id"],
        high_train_kg=stock["load_case_train_kg"]["high"],
        chart_demand_t=stock["actions"]["chart_demand_t"],
        standard_stock_failed_checks=stock["failed_checks"],
        rail_feed_screen=rail_checks(stock) if rail else None,
        holds_on_road=quantities["held_bays"],
        added_road_trips=extra_trips,
        haul_drivers_per_shift=haul_posts,
        haul_vehicles_per_front=haul_posts,
        driver_hours_per_trip=round_trip,
        delivery_release=False,
        erection_study_id=identity(
            [
                stock["physical_id"],
                quantities,
                runs,
                mode,
                changes,
                charge,
                km,
                BAT["high_kg"],
            ]
        ),
        calendar_days=finish,
        paid_total_method_and_casting_hours=sum(
            r["paid_hours"] for r in crew + casting
        ),
        loaded_beam_trips=2 * road_bays,
        road_shift_bookings=booked,
        erection_lane_hours=act["road_lane_hours"]
        + lane_shifts * SHIFT * D["road_lanes_occupied"],
        temporary_track_km=temp_km,
        mould_hours=fsum(f["mould_hours"] for f in runs),
        assembly_extra_hours=fsum(f["assembly_extra_hours"] for f in runs),
        measured_adjustment_usd=changes,
        civil_scope_usd={BASIS: charge},
        crew_shifts=crew,
        casting_shifts=casting,
    )
