"""Offline arithmetic on disjoint direct items. This does not underwrite a loan."""

from math import fsum, isclose
import json

from .delivery import HERE, MANDATE, MILLION, P_EXPORT, SOURCES, FX
from .local_cost import upfront
from .raises import LEVERAGE

TEMPLATE = HERE / "quote-check.html"


def factor(name, bill):
    """Apply exactly the existing marginal freight, design, test and risk rates."""
    zero = dict.fromkeys(bill, 0.0)
    return upfront(dict(zero, **{name: 1.0}), 0)["installed_planning_usd_m"]


def items(p):
    costs = p["components_usd"]
    works = p["resources"]
    deck = works["decks_usd"]
    amounts = p["build_m"]
    rows = []
    hours = works["hours"]
    track = works["track"]
    moves = p["quantities"]["loaded_beam_trips"]
    # Reprice the same scope by its purchased unit. A road booking can
    # cover more than one girder. Use paid installation metres for track,
    # with rounded crew shifts retained in the construction calendar.
    length = track["track_m"]
    units = {
        "pay": (
            fsum(hours[k] for k in ("frame", "finishing", "final_test")),
            "paid hour",
        ),
        "workshop": (p["workshop_m2"], "m²"),
        "hall": (p["hall_m2"], "m²"),
        "kit": (p["maintenance_bays"], "maintenance bay"),
        "recovery": (p["depots"], "rescue vehicle"),
        "crane": (moves, "girder placed"),
        "haul": (moves, "round trip"),
        "hire": (works["paired_front_days"], "day for a pair"),
        "crew": (hours["launch"], "paid hour"),
        "trackPay": (length, "track metre"),
        "trackPlant": (length, "track metre"),
    }

    def add(name, note, scope, v, identifier):
        quantity, unit = units.get(identifier, (1, None))
        if v < 0 or quantity <= 0:
            raise ValueError(name)
        rows.append(
            dict(
                id=identifier,
                name=name,
                note=note,
                allowance=v,
                quantity=quantity,
                unit=unit,
                scope=scope,
                factor=factor(scope, amounts),
            )
        )

    add(
        "Stations and access",
        f"{p['site_count']} new sites, {p['existing_sites']} existing, {p['stations']['platforms']} platforms",
        "stations_access",
        amounts["stations_access"],
        "sites",
    )
    add(
        "Train production pay",
        "Blended cost for frames, finishing and inspection",
        "vehicles",
        works["shop_pay_m"],
        "pay",
    )
    add(
        "Factory hire",
        "Machine time in the train price",
        "vehicles",
        works["machine_hire_m"],
        "machining",
    )
    add(
        "Remaining train supply",
        f"{p['fleet']} sets, including spares",
        "vehicles",
        amounts["vehicles"] - works["shop_pay_m"] - works["machine_hire_m"],
        "stock",
    )
    add(
        "Depot buildings",
        f"{p['workshop_m2']:,.0f} m² of workshops",
        "depots_control",
        costs["depots_control"]["workshops"] / MILLION,
        "workshop",
    )
    add(
        "Depot equipment",
        "Workshop kit for " + str(p["maintenance_bays"]) + " bays",
        "depots_control",
        costs["depots_control"]["workshop_kit"] / MILLION,
        "kit",
    )
    add(
        "Other depot and control",
        "Ground, tracks, access, services and control",
        "depots_control",
        fsum(
            v
            for k, v in costs["depots_control"].items()
            if k not in {"workshops", "workshop_kit"}
        )
        / MILLION,
        "depot",
    )
    add(
        "Assembly hall",
        f"{p['hall_m2']:,.0f} m² of production floor",
        "tooling_recovery",
        costs["tooling_recovery"]["hall"] / MILLION,
        "hall",
    )
    add(
        "Factory equipment",
        (
            "Purchased tools and first article"
            if costs["tooling_recovery"]["article"]
            else "Added tools only, first article already paid"
        ),
        "tooling_recovery",
        works["machinery_and_jigs_m"] + costs["tooling_recovery"]["article"] / MILLION,
        "factory",
    )
    add(
        "Rescue vehicles",
        f"{p['depots']} vehicles",
        "tooling_recovery",
        p["recovery_m"],
        "recovery",
    )
    add(
        "Road cranes",
        "Per placement, including late shifts and operators",
        "elevated_civil",
        deck["erection"] / MILLION,
        "crane",
    )
    add(
        "Beam transport",
        f"{p['quantities']['loaded_beam_trips']:,} loaded trips and returns",
        "elevated_civil",
        deck["haul"] / MILLION,
        "haul",
    )
    mobilisation = deck["launcher_mobilisation"] + deck["flatbed_mobilisation"]
    add(
        "Mobilise launchers and flatbeds",
        "Delivered equipment, separate from hire",
        "elevated_civil",
        mobilisation / MILLION,
        "launch",
    )
    add(
        "Launcher and flatbed hire",
        "One day for one launcher and its flatbed, excluding crew",
        "elevated_civil",
        (deck["launcher_dry_use"] + deck["flatbed_dry_use"]) / MILLION,
        "hire",
    )
    add(
        "Launcher crews",
        "Pay including shift allowances",
        "elevated_civil",
        deck["launcher_payroll"] / MILLION,
        "crew",
    )
    add(
        "Other viaduct works",
        "Standard fabrication, supports and yards",
        "elevated_civil",
        amounts["elevated_civil"]
        - works["launcher_and_flatbed_m"]
        - works["road_plant_m"]
        - deck["launcher_payroll"] / MILLION,
        "other",
    )
    plant = track["field_machine_usd"] + track["field_geometry_usd"]
    wages = track["field_wages_usd"]
    add(
        "Track installation pay",
        "Field crew, both directions",
        "track_walkways",
        wages / MILLION,
        "trackPay",
    )
    add(
        "Track machinery and survey",
        "Installation equipment and geometry checks",
        "track_walkways",
        plant / MILLION,
        "trackPlant",
    )
    add(
        "Remaining track and walkways",
        "Rail, fasteners, welding and access",
        "track_walkways",
        works["track_usd"]["rails_fasteners_welds_access"] / MILLION,
        "trackSupply",
    )
    for k in [
        "track_walkways",
        "stations_access",
        "vehicles",
        "tooling_recovery",
        "depots_control",
        "elevated_civil",
    ]:
        if not isclose(
            fsum(r["allowance"] for r in rows if r["scope"] == k), amounts[k]
        ):
            raise ValueError("Non-additive quote rows " + k)
    return rows


def inputs(book):
    data = []
    for i, p in enumerate(book["packages"]):
        choices = []
        for key in ("two closes", "earlier resized loans"):
            timeline = book["calendars"][key][i]
            cash = book["cash"][key]["orders"][i]
            choices.append(
                dict(
                    total=cash["total"],
                    bank=cash["bank"],
                    buyer=cash["buyer"],
                    delay=(cash["buyer"] * P_EXPORT + cash["bank"] * p["bank_rate"])
                    / 4,
                    months=timeline["duration"],
                    teams=timeline["stations"]["teams"],
                    quarter=timeline["opening_quarter"],
                    pickups=timeline["site_pickups"],
                )
            )
        data.append(
            dict(
                rows=items(p),
                plans=choices,
                km=p["route_km"],
                installed=p["installed_m"],
                heldExtras=p["build_m"]["special_beam_increment"]
                + p["build_m"]["special_bridge_increment"],
                extraYard=p["extra_yard_m"],
                pickupsRate=SOURCES["pickup_iqd"] / FX / MILLION,
                hall=p["market"]["hall_difference_m"],
                workshop=p["market"]["workshop_difference_m"],
            )
        )
    return dict(
        stages=data,
        leverage=LEVERAGE,
        limit=MANDATE["stage_target"],
        review=book["review_id"],
    )


def write(folder, book):
    raw = json.dumps(
        inputs(book), ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )
    template = TEMPLATE.read_text()
    if template.count("__QUOTES__") != 1 or "</" in raw:
        raise ValueError("Invalid quote data")
    (folder / "Quote-check.html").write_text(template.replace("__QUOTES__", raw))
