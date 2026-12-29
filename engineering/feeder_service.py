"""Daily minibus service, payment and transfer sensitivities for station access.

All volumes are single legs unless labelled linked or paid. A vehicle duty
includes both directions. This is a scheduling bound, not route approval.
"""

from dataclasses import dataclass
from math import ceil, floor, isfinite


@dataclass(frozen=True)
class Duty:
    seats: int
    hours: float
    cycle_min: float
    legs_day: float
    peak_direction_share: float
    daily_usd: float
    days: int

    def __post_init__(self):
        if not (
            type(self.seats) is int
            and self.seats > 0
            and 0 < self.hours <= 24
            and 0 < self.cycle_min <= self.hours * 60
            and 0 < self.peak_direction_share <= 1
            and isfinite(self.daily_usd)
            and self.daily_usd > 0
            and isfinite(self.legs_day)
            and self.legs_day >= 0
            and type(self.days) is int
            and 1 <= self.days <= 366
        ):
            raise ValueError("Invalid operating duty")

    @property
    def cycles(self):
        return floor(60 * self.hours / self.cycle_min)

    @property
    def seat_legs(self):
        return 2 * self.cycles * self.seats

    @property
    def peak_seats(self):
        # A fixed clock hour may contain fewer departures than the daily average.
        return floor(60 / self.cycle_min) * self.seats

    @property
    def cap(self):
        return min(
            self.legs_day, self.seat_legs, self.peak_seats / self.peak_direction_share
        )

    @property
    def annual_usd(self):
        return self.daily_usd * self.days


@dataclass(frozen=True)
class Market:
    journeys: float
    feed_share: float
    legs_per_journey: float
    additional: float
    collected: float
    fare_usd: float
    sales_days: int
    first_year: float

    def __post_init__(self):
        if not (
            all(isfinite(v) and v > 0 for v in (self.journeys, self.fare_usd))
            and 1 <= self.legs_per_journey <= 2
            and type(self.sales_days) is int
            and 1 <= self.sales_days <= 366
            and 0 < self.first_year <= 1
            and all(
                0 <= v <= 1 for v in (self.feed_share, self.additional, self.collected)
            )
        ):
            raise ValueError("Invalid feeder market")

    def legs(self, people):
        if not isfinite(people) or people < 0:
            raise ValueError("Invalid assigned population")
        return people * self.journeys * self.feed_share * self.legs_per_journey

    def paid(self, legs):
        return legs / self.legs_per_journey * self.additional * self.collected

    def fares(self, legs):
        return self.paid(legs) * self.fare_usd * self.sales_days

    def break_even(self, duty, *, opening=False):
        return ceil(
            duty.annual_usd
            / (self.fare_usd * self.sales_days * (self.first_year if opening else 1))
        )


def cycle_seconds(metres, pickups, km_h, dwell_s, turn_total_s):
    """Provisional return along the same streets with two end turns in total."""
    if not (
        metres > 0
        and type(pickups) is int
        and pickups >= 0
        and km_h > 0
        and dwell_s >= 0
        and turn_total_s >= 0
    ):
        raise ValueError("Invalid cycle")
    return 7.2 * metres / km_h + 2 * pickups * dwell_s + turn_total_s


def connections(
    duty,
    rail_minutes,
    vehicles,
    *,
    timed_wait_min=None,
    miss_probability=0.0,
    transfer_friction_min=0.0,
    retention_loss_per_min=0.0,
    separate_payment_loss=0.0
):
    """Average two directions equally. Vehicle starts are evenly staggered.

    Each affected passenger misses one scheduled departure. The retention
    effect applies only to excess wait and ticket friction relative to
    random arrivals, with a ceiling at the assumed market. Never book a bonus.
    """
    if not (
        rail_minutes > 0
        and type(vehicles) is int
        and vehicles > 0
        and 0 <= miss_probability <= 1
        and 0 <= retention_loss_per_min <= 1
        and 0 <= separate_payment_loss <= 1
        and transfer_friction_min >= 0
        and (timed_wait_min is None or timed_wait_min >= 0)
    ):
        raise ValueError("Invalid transfer assumptions")
    headway = duty.cycle_min / vehicles
    reference = (headway + rail_minutes) / 4

    def wait(h):
        regular = h / 2 if timed_wait_min is None else min(h / 2, timed_wait_min)
        return regular + h * miss_probability

    extra = max(
        0, (wait(headway) + wait(rail_minutes)) / 2 + transfer_friction_min - reference
    )
    return dict(
        bus_interval_min=headway,
        to_bus_min=wait(headway),
        to_rail_min=wait(rail_minutes),
        retention=max(0, 1 - retention_loss_per_min * extra)
        * (1 - separate_payment_loss),
    )


def allocate(sites, scheme, duty, market, max_duties, *, priority=()):
    """Assign whole vehicle duties, with a fixed assigned population per route.

    Each candidate must contain only residents assigned to that route. A route
    not selected releases no population back into the allocation.
    """
    if (
        scheme not in ("Walk", "Single", "Pool", "Outer", "Partner")
        or type(max_duties) is not int
        or max_duties < 1
    ):
        raise ValueError("Invalid feeder allocation")
    if scheme == "Walk":
        return {}
    offers = []
    for key, site in sites.items():
        for route in site["runs"]:
            k = route["round"]
            want = market.legs(route["people"])
            for j in range(max_duties):
                if scheme == "Single" and (j or k != 1):
                    continue
                remaining = want - j * duty.cap
                n = min(duty.cap, remaining)
                if n <= 0:
                    break
                first = scheme == "Outer" and key in priority and k == 1 and j == 0
                offers.append((not first, -n, -remaining, j, k, key))
    pooled = scheme in ("Outer", "Pool")
    jobs = {}
    usage = {}
    count = 0
    for ordinary, neg, _, _, k, key in sorted(offers):
        if pooled and count >= len(sites):
            break
        if usage.get(key, 0) >= max_duties:
            continue
        if (
            pooled
            and ordinary
            and market.fares(-neg) * market.first_year < duty.annual_usd
        ):
            continue
        usage[key] = usage.get(key, 0) + 1
        job = jobs.setdefault((key, k), dict(legs=0.0, duties=0))
        job["legs"] -= neg
        job["duties"] += 1
        count += 1
    return jobs
