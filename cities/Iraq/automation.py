"""Post-2030 operating allowance, separate from engineering acceptance."""

from math import ceil
from .finance import P

A = P["automation"]


def roster(r, counts, mode):
    """Pool relief within each role and concession, never across concessions."""
    if mode not in ("lean", "more staff", "previous"):
        raise ValueError(mode)
    sites = r["sites"]
    previous = mode == "previous"
    extra = mode == "more staff"
    if (
        not 0 < A["shop_hours"] <= A["service_hours"] <= 24
        or not 0 < A["cover_hours"] <= 2000
    ):
        raise ValueError("Invalid duty hours")

    def cover(posts, hours=A["service_hours"]):
        return ceil(posts * hours * 365 / A["cover_hours"])

    # Reprice only separable payroll. Baghdad and the regional connector
    # retain their bundled accounts in full until suppliers split them.
    removed = r["bid"]["workforce"] if not previous else 0
    if not 0 <= removed < r["bid"]["opex"]:
        raise ValueError("Unreconciled payroll")
    security = sites * (A["security_per_station"] + extra)
    control = A["controllers_min"] + ceil(r["lines"] / A["lines_per_controller"])
    response = 2 * ceil(sites / A["sites_per_response_pair"])
    admin = (A["admin_core"] + ceil((sites + counts[1]) / A["units_per_admin"])) * (
        1 + extra
    )
    staff = dict(
        security=cover(security),
        controller=cover(control),
        response=cover(response),
        admin=admin,
    )
    shops = (
        [n * k for n, k in zip(counts, P["retail"]["staff_per_site"])]
        if previous
        else [
            cover(n, A["service_hours"] if extra else A["shop_hours"]) for n in counts
        ]
    )
    if previous:
        return dict(automation_capex=0, rail_change=0), shops
    payroll = sum(n * A[k + "_pay"] for k, n in staff.items()) / 1e6
    support = (sites * A["station_support"] + A["digital_support"]) / 1e6
    return (
        dict(
            first_service_year=A["start_year"] + r["build"],
            driver_posts=0,
            security_posts=security,
            controller_posts=control,
            response_posts=response,
            **{k + "_fte": v for k, v in staff.items()},
            removed_payroll=removed,
            rail_payroll=payroll,
            systems_support=support,
            automation_capex=(sites * A["station_systems"] + A["integration"]) / 1e6,
            rail_change=payroll + support - removed,
        ),
        shops,
    )
