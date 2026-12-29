"""Fund site work missing a firm installation scope, once per physical order.

Baghdad wages are purchasing proxies, not contractor bids. Keep protection for
unconfirmed installation in a local account. Credit it when a matching supply
price demonstrably covers unloading, fixing, final connections and handover.
"""

from functools import lru_cache
from math import ceil, fsum, isclose, sqrt
from pathlib import Path
import tomllib

from . import factory, girder_delivery as gd, local_cost as lc
from .factory import BAT, BASIS, FX
from .stage_resources import SHIFT

SPEC = Path(__file__).with_name("installation.toml")
TERMS = tomllib.loads(SPEC.read_text())
M = 1e6
BILL = "field_installation"


def crews(key):
    from .delivery import SOURCES

    numbers = TERMS["crews"][key]
    skills = ("engineer", "skilled", "semi_skilled", "unskilled")
    if any(type(n) != int or n < 0 for n in numbers) or not sum(numbers):
        raise ValueError("Crew size for " + key)
    price = fsum(n * SOURCES["wage_" + k] for k, n in zip(skills, numbers, strict=True))
    return sum(numbers), price / FX


@lru_cache(maxsize=1)
def supports():
    """Credit fixing, forming and batch delivery against the same $4,500.

    Apply only an excess. Survey and pours are distinct from form fabrication
    and bar work. Do not combine this allowance with the old hours shortcut.
    """
    from . import cost_check, delivery

    cap = gd.handling_stock(1)["support"]
    b, d = cap["footing_width_m"], cap["footing_depth_m"]
    x, y, h = cap["cap_cross_track_m"], cap["cap_along_track_m"], cap["cap_depth_m"]
    gross = cap["concrete_m3"]
    height = lc.CONCEPT["pier"]["column_height_m"]
    column = sqrt((gross - b * b * d - x * y * h) / height)
    corner = 4 * (b * d + column * height) + 2 * h * (x + y) + x * y - column**2
    f = dict(
        steel_t=gross * lc.MIX["rebar_t_per_m3"][0],
        count=1,
        concrete_m3=gross,
        contact_m2=corner,
        field_usd_each=lc.MIX["support_works_usd_each"][0] * 1.25,
    )
    example = dict(resources=dict(shift_hours=SHIFT, hours=dict(support=0, casting=0)))
    split = cost_check.trade_test(example, f, dict(bar_t=0), delivery.SOURCES)
    return dict(
        field_usd=f["field_usd_each"],
        fixing_usd=split["fixing_usd"],
        forming_usd=split["forming_usd"],
        batch_usd=split["batch_and_delivery_usd"],
        left_usd=split["remainder_each_usd"],
        trade_hours=split["fixing_h"] + split["forming_h"],
    )


def machines(series):
    """Count purchased tools in the installed works. Exclude hired operations."""
    lots = series["frame_orders"]
    if "capacity_sets" in series:
        matched = factory.order(series["capacity_sets"], 1)
        lots = matched["frame_orders"]
    fixed = 0
    for lot in lots:
        x = lot["machines"]
        paired = x["body"] + x["bogies"]
        fixed += paired + max(3, paired) + x["prep"] + x["saw"] + 1
    rates = factory.article()[2]["rates"]
    return fixed + sum(
        n for k, n in series["fitout_lanes"].items() if rates[k]["basis"] == "units"
    )


def wage_terms():
    from .delivery import SOURCES

    t = TERMS
    for key in ("unskilled", "semi_skilled", "skilled", "engineer"):
        base = SOURCES["wage_" + key]
        cash = t["guarantee"] * base
        retention = cash * t["retention"]
        premium = cash * t["extra_shift_premium"] * t["unsocial_share"]
        gross = cash + premium + retention
        yield dict(
            trade=key,
            observed_iqd=base,
            basic_iqd=cash,
            retention_iqd=retention,
            shift_average_iqd=premium,
            worker_iqd=gross,
            worker_usd=gross / FX,
            price_usd=gross * (1 + t["site"] + t["employer"]) / FX,
        )


def launcher_credit(work):
    """Credit the exact payroll already purchased on each launcher shift."""
    duty = gd.erection.crews(gd.E, True, 1, 0, 24, 0, 1)
    rates = {}
    for row in duty:
        if row["phase"] == "rail-fed erection" and row["paid_hours"]:
            rates[row["shift"]] = (
                row["cost_usd"][factory.SHARED_RATE] / row["paid_hours"]
            )
    hours = 0
    total = 0
    for row in work["crew_shifts"]:
        if row["phase"] == "rail-fed erection":
            hours += row["paid_hours"]
            total += row["paid_hours"] * rates[row["shift"]]
    if hours != work["paid_rail_fed_erection_hours"]:
        raise ValueError("Launcher shift hours do not reconcile")
    return hours, total


def existing(q, series, work):
    """Physical hours and pay already allowed where identifiable."""
    from . import stage_resources as sr

    c = work["additional_standard_support_and_track_planning_hours"][BASIS]
    stock = series["prices"][BASIS]["parts_usd"]["vehicles"]
    frame = fsum(
        factory.frames(lot["cars"])["price"][BASIS]["direct_local_labour_usd"]
        for lot in series["frame_orders"]
    )
    fit = series["direct_hours"] - series["frame_hours"]
    script = factory.article()[4]["direct_assembly_labour"]
    finish = (
        fit
        * script["cases"][factory.SHARED_RATE]["usd_per_car"]
        / script["hours_per_car"]
        + stock["trial_checks"]
    )
    tests = series["cars"] * factory.V["final_test_hours"]
    shop = series["works"]
    (handling,) = [x for x in shop["bill"]["items"] if x["item"] == "indirect"]
    pier = supports()
    n = q["support_positions"]
    rail = sr.track_parts(q)
    depot = sr.depot_parts(series)
    counts = dict(
        pier=(pier["trade_hours"] * n, (pier["fixing_usd"] + pier["forming_usd"]) * n),
        casting=(work["paid_casting_hours"], None),
        road=(work["paid_road_erection_and_haul_hours"], None),
        launcher=launcher_credit(work),
        ground=(c["ground_paid_hours"], None),
        route_track=(rail["priced_field_hours"], rail["field_wages_usd"]),
        depot_track=(depot["priced_field_hours"], depot["field_wages_usd"]),
        train_frame=(series["frame_hours"], frame),
        train_finish=(fit + tests, finish),
        train_logistics=(shop["site"]["support_hours"], handling["usd"]),
    )
    if counts.keys() != TERMS["retention_work"].keys():
        raise ValueError("Omitted payroll")
    return counts


def jobs(q, series, power, work, duration=1.0):
    from .delivery import TIMING

    settings = TERMS
    if not (duration >= 1 and 0 < settings["utilisation"] <= 1):
        raise ValueError("Invalid site productivity")
    uplift = 1 + settings["employer"] + settings["site"]
    sites = q["station_sites"]
    stations = lc.station_quantities(q)
    n, rem = divmod(
        power["departure_kw"]
        + series["maintenance_bays"] * BAT["isolated_depot_charger_kw"],
        BAT["module_kw"],
    )
    if (
        rem
        or series["cars"] <= 0
        or not isclose(sites * 2, stations["accessible_lifts"])
    ):
        raise ValueError("Check installed interfaces")
    counts = dict(
        supports=(q["support_positions"], "shared pier"),
        lifts=(stations["accessible_lifts"], "lift"),
        doors=(stations["platform_door_openings"], "platform opening"),
        panels=(sites, "station distribution"),
        dispatch=(stations["platforms"], "line platform"),
        cabling=(q["service_route_km"], "route km"),
        chargers=(n, "240 kW module"),
        couplers=(power["nominal_protection_sections"], "charging face"),
        grid=(power["nominal_supply_sites"], "protected site"),
        storage=(power["stationary_mwh"], "stationary MWh"),
        machines=(machines(series), "purchased unit"),
        depot=(series["maintenance_bays"], "maintenance bay"),
        control=(series["centres"], "control centre"),
        cars=(series["cars"], "completed car"),
        station=(stations["platforms"], "line platform"),
        solar=(power["pv_mwp"], "MWp"),
    )
    orders = settings["jobs"] | settings["covered"]
    if counts.keys() != orders.keys():
        raise ValueError("Site scope mismatch")
    priced = existing(q, series, work)
    for k, (item, team) in settings["retention_work"].items():
        people, _ = crews(team)
        counts[k] = (priced[k][0], "person-hour")
        orders[k] = [item, team, 1 / (people * SHIFT), 0, 0]
    for k, (item, team, shifts, age, repeat) in orders.items():
        qty, unit = counts[k]
        people, day = crews(team)
        if k == "solar":
            shifts = settings["solar_days_50mw"] / 50 / people
        elif k == "station":
            shifts = ceil(TIMING["station_months"] * factory.LAND["workdays"] / 12)
        if k in ("chargers", "couplers"):
            age = BAT["electronics_years"]
        elif k == "storage":
            age = power["stationary_years"]
        inside = k in settings["covered"] or k in priced
        booked = qty * shifts if inside else qty * shifts / settings["utilisation"]
        paid = booked * duration
        ordinary = day * booked * uplift
        base = day * paid * settings["guarantee"]
        bonus = base * settings["retention"]
        premium = base * settings["extra_shift_premium"] * settings["unsocial_share"]
        payroll = (base + bonus + premium) * uplift
        known = priced[k][1] if k in priced else None
        credit = min(payroll, (ordinary if known is None else known)) if inside else 0.0
        if k == "supports":
            credit = min(payroll, max(0, supports()["left_usd"]) * qty)
        plant = 0.0
        if k == "cars":
            # Priced incoming logistics are supplier to works. Here the
            # completed car leaves the works and must reach its depot.
            plant = qty * (
                settings["car_lifts"] * lc.MIX["lift_usd_each"][0]
                + settings["car_trips"] * gd.SHOP["civil-haul"]["usd"][0]
            )
        value = payroll - credit + plant
        if min(credit, plant, value, paid, people) < 0 or (repeat and age < 1):
            raise ValueError("Check installation cost " + k)
        yield dict(
            job=k,
            description=item,
            unit=unit,
            quantity=qty,
            crew=team,
            people=people,
            shifts_per_unit=shifts,
            paid_team_days=paid,
            person_hours=paid * people * SHIFT,
            raw_usd_per_shift=day,
            raw_wages_m=paid * day / M,
            guaranteed_m=base / M,
            retention_m=bonus / M,
            shift_allowance_m=premium / M,
            overhead_m=(base + bonus + premium) * (uplift - 1) / M,
            loaded_m=payroll / M,
            existing_pay_status=(
                "explicit"
                if known is not None
                else (
                    "proxy"
                    if inside
                    else "remainder" if k == "supports" else "unconfirmed"
                )
            ),
            inside_rate_m=credit / M,
            local_operated_plant_m=plant / M,
            extra_m=value / M,
            renewal_years=age,
            renewal_fraction=repeat,
            status=(
                "premium" if inside else "difference" if k == "supports" else "reserve"
            ),
            quoted=False,
        )


def allowance(q, series, power, work, *, duration=1.0):
    data = list(jobs(q, series, power, work, duration))

    def total(key):
        return fsum(row[key] for row in data)

    incurred = total("extra_m")
    if not isclose(
        incurred,
        total("loaded_m") - total("inside_rate_m") + total("local_operated_plant_m"),
    ):
        raise ValueError("Duplicate crew credit")
    repeats = []
    for x in data:
        age = x["renewal_years"]
        if age:
            repeats.extend(
                dict(
                    year=year,
                    scope="site work for " + x["job"],
                    usd_m=x["extra_m"] * x["renewal_fraction"],
                )
                for year in range(age, lc.SYSTEM["comparison_years"], age)
            )
    cost = project(incurred)
    return dict(
        jobs=data,
        direct_m=incurred,
        labour_m=incurred - total("local_operated_plant_m"),
        transport_m=total("local_operated_plant_m"),
        covered_m=total("inside_rate_m"),
        active_hours=total("person_hours"),
        all_in_pay_m=total("loaded_m"),
        guarantee_m=total("guaranteed_m"),
        retention_m=total("retention_m"),
        extra_shifts_m=total("shift_allowance_m"),
        premium_only_m=fsum(x["extra_m"] for x in data if x["status"] == "premium"),
        **cost,
        events=repeats,
        supplier_accepted=False,
    )


def project(direct):
    from .inputs import export_policy
    from .finance import P

    common = 1 + lc.K["design"] + lc.K["test"]
    design = direct * lc.K["design"] * export_policy()["design"]
    premium = design * P["uk_share"] * P["uk_uplift"]
    return dict(
        installed_m=direct * common * (1 + lc.K["contingency"]) + premium,
        premium_m=premium,
        contract_m=design + premium,
    )


def with_works(field, series):
    return project(field["direct_m"] + series["works"]["bill"]["add_m"])


def summary(field):
    if not field:
        return {}
    return dict(
        field_direct_m=field["direct_m"],
        field_installed_m=field["installed_m"],
        field_pay_m=field["labour_m"],
        vehicle_transfer_m=field["transport_m"],
        field_hours=field["active_hours"],
        funded_retention_m=field["retention_m"],
    )
