"""Whole minibus duties, bounded access, and optional service tests in Iraq."""

from collections import Counter
from dataclasses import replace
from math import fsum, hypot, isclose

from engineering.feeder_service import (
    Duty,
    Market,
    allocate,
    connections,
    cycle_seconds,
)
from . import survey
from .feeder_inputs import CYCLE, DEMAND, DUTY, ORDERS, TRIALS
from .finance import P, PROFILE
from .first_cash import O
from .funding import T

DAYS = O["equivalent_days"]
FARE = T["test_ticket"]
COLLECT = PROFILE["collection_fraction"]
BUS = Duty(**{k: DUTY[k] for k in Duty.__dataclass_fields__})
MARKET = Market(
    P["mobility"]["journeys"],
    DEMAND["feed_share"],
    DEMAND["legs_per_journey"],
    DEMAND["additional"],
    COLLECT,
    FARE,
    DAYS,
    P["ramp"][0],
)
SCHEMES = ("Walk", "Single", "Pool", "Partner")
ROADS = ("Initial", "Return")
M = 1e6


CENTRE = survey.centre("Baghdad")
GRID = survey.scale("Baghdad")


def outer(site):
    x, y = site["coordinates"]
    lon, lat = CENTRE
    dx, dy = GRID
    return hypot((x - lon) * dx, (y - lat) * dy) >= DUTY["priority_radius_km"] * 1000


def schemes(name):
    return (*SCHEMES, "Outer") if name == "Baghdad" else SCHEMES


def services(g, roads):
    if roads not in ROADS:
        raise ValueError("Unknown routing policy")
    key = "paired" if roads == "Return" else "runs"
    return {k: dict(s, runs=s[key]) for k, s in g["sites"].items()}


def seconds(r, *, speed=CYCLE["km_h"], dwell=CYCLE["dwell_s"]):
    length = (r["road_m"] + r.get("return_m", r["road_m"])) / 2
    calls = len(r["pickups"]) + len(r.get("return_pickups", r["pickups"]))
    return cycle_seconds(length, 0, speed, 0, CYCLE["turn_total_s"]) + calls * dwell


def plan(
    g,
    scheme,
    roads="Initial",
    *,
    fare=FARE,
    price=BUS.daily_usd,
    share=MARKET.feed_share,
    additional=MARKET.additional,
    cycle=BUS.cycle_min,
    legs=None,
    operator_paid=False,
    rail_min=None,
    transfer=None
):
    """One railway budget per station or a pooled budget with whole-day hires.

    Initial routes reproduce the supplied potential. Return routes are a fresh
    assignment of both sides of a street circuit. Never add the two populations.
    """
    if scheme not in schemes(g["name"]):
        raise ValueError("Service outside layout")
    if operator_paid and scheme != "Partner":
        raise ValueError("No partner to fund")
    sites = services(g, roads)
    if not sites:
        raise ValueError("No stations")
    duty = replace(BUS, daily_usd=price, cycle_min=cycle)
    cap = BUS.legs_day * duty.cycles / BUS.cycles
    duty = replace(duty, legs_day=cap if legs is None else min(cap, legs))
    market = replace(MARKET, fare_usd=fare, feed_share=share, additional=additional)
    priority = (
        {k for k, s in sites.items() if outer(s)}
        if g["name"] in ("Baghdad", *ORDERS, "TwoLines", "ThreeLines")
        else set()
    )
    jobs = allocate(sites, scheme, duty, market, DUTY["max_duties"], priority=priority)
    use = Counter()
    by_line = Counter()
    priority_added = priority_jobs = reach = warn = 0
    for (station, k), job in jobs.items():
        s = sites[station]
        run = s["runs"][k - 1]
        if run["round"] != k or (
            roads == "Return"
            and (run["flags"] or run["scheduled_s"] > duty.cycle_min * 60)
        ):
            raise ValueError("Wrong duty cycle or spoke")
        use[station] += job["duties"]
        reach += run["people"]
        if run["flags"]:
            warn += job["duties"]
        if rail_min is not None:
            job["connection"] = connections(
                duty, rail_min, job["duties"], **(transfer or {})
            )
            # A missed or abandoned transfer loses an existing linked trip.
            # Do not fill its seat from an assumed standby queue.
            job["legs"] *= job["connection"]["retention"]
        job["paid"] = market.paid(job["legs"])
        if station in priority:
            priority_added += job["paid"]
            priority_jobs += job["duties"]
        for code in s["lines"]:
            by_line[code] += job["paid"] / len(s["lines"])
    tasks = sum(use.values())
    billed = (
        0
        if scheme == "Walk"
        else tasks if scheme in ("Pool", "Outer") or operator_paid else len(sites)
    )
    cost = billed * duty.annual_usd / M
    operator = tasks * duty.annual_usd / M
    boardings = fsum(j["legs"] for j in jobs.values())
    paid = market.paid(boardings)
    if not isclose(sum(by_line.values()), paid) or boardings > tasks * duty.cap + 1e-6:
        raise ValueError("Duplicate feeder journey or overbooked duty")
    annual = market.fares(boardings) / M
    result = dict(
        network=g["name"],
        roads=roads,
        plan=scheme,
        sites=len(sites),
        active_sites=len(use),
        duties=tasks,
        outer_people=round(reach, 2),
        priority_active=len(priority & use.keys()),
        priority_duties=priority_jobs,
        priority_paid=priority_added,
        flagged_duties=warn,
        minibus_legs=boardings,
        new_paid=paid,
        bus_cost_m=cost,
        annual_fares_m=annual,
        contribution_m=annual - cost,
        year1_m=annual * market.first_year - cost,
        operator_cost_m=operator,
        outside_m=max(0, operator - cost),
        unused_m=max(0, cost - operator),
        duty_price=price,
        cycles=duty.cycles,
        cap_legs=duty.cap,
        rail_fare=fare,
        feed_share=share,
        additional=additional,
        paid_duties=billed,
        peak_buses=max(use.values(), default=0),
        movements=tasks * duty.cycles * 2,
    )
    return result, jobs, dict(by_line)


def unit():
    return dict(
        cycles=BUS.cycles,
        seat_legs=BUS.seat_legs,
        annual_usd=BUS.annual_usd,
        peak_slots=BUS.peak_seats,
        legs=BUS.cap,
        peak_boardings=BUS.cap * BUS.peak_direction_share,
        paid=MARKET.paid(BUS.cap),
        fares_usd=MARKET.fares(BUS.cap),
        mature_usd=MARKET.fares(BUS.cap) - BUS.annual_usd,
        minimum=MARKET.break_even(BUS),
        minimum_opening=MARKET.break_even(BUS, opening=True),
    )


def operations(g, roads, scheme, res):
    """One entry per hired route. Buses are staggered evenly on that route."""
    sites = services(g, roads)
    _, jobs, _ = res
    starts = Counter()
    for (k, _), j in jobs.items():
        starts[k] += j["duties"]
    for (k, i), job in sorted(jobs.items()):
        r = sites[k]["runs"][i - 1]
        head = BUS.cycle_min / job["duties"]
        yield dict(
            network=g["name"],
            roads=roads,
            plan=scheme,
            station=k,
            spoke=i,
            vehicles=job["duties"],
            departures_each_way=job["duties"] * BUS.cycles,
            interval_min=head,
            expected_wait_min=head / 2,
            linked_legs=job["legs"],
            paid=job["paid"],
            peak_legs=BUS.peak_direction_share * job["legs"],
            peak_seats=BUS.peak_seats * job["duties"],
            paid_km_day=(r["road_m"] + r.get("return_m", r["road_m"]))
            * job["duties"]
            * BUS.cycles
            / 1000,
            cycle_s=round(r.get("scheduled_s", seconds(r)), 2),
            recovery_s=round(BUS.cycle_min * 60 - r.get("scheduled_s", seconds(r)), 2),
            bay_occupancy_fraction=starts[k] * TRIALS["bay_minutes"] / BUS.cycle_min,
            flags=" / ".join(r["flags"]),
        )
