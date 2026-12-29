"""Offline arithmetic on disjoint direct items. This does not underwrite a loan."""

from math import fsum, isclose
import json

from .delivery import HERE, MANDATE, MILLION, P_EXPORT, SOURCES, FX
from .capital import write_csv
from .factory import V
from .local_cost import upfront
from .raises import LEVERAGE

TEMPLATE = HERE / "quote-check.html"


def factor(name, bill):
    """Apply exactly the existing marginal freight, design, test and risk rates."""
    zero = dict.fromkeys(bill, 0.0)
    return upfront(dict(zero, **{name: 1.0}), 0)["installed_planning_usd_m"]


GROUPS = {
    "stations_access": "Stations",
    "grid_charging_buffers": "Solar and storage",
    "line_traction_supply": "Distribution and charging",
    "vehicles": "Trains",
    "depots_control": "Depots",
    "tooling_recovery": "Train factory and rescue",
    "elevated_civil": "Viaduct",
    "track_walkways": "Track",
}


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
    audit = p["verification"]
    e = audit["equipment"]
    beam = audit["beam"]
    pier = audit["pier"]
    piles = audit["shafts"]
    station = p["stations"]
    vehicle = costs["vehicles"]
    sites = costs["stations_access"]
    power = p["energy_usd_m"]
    spares = V["spares_share"]
    units = {
        "lifts": (station["accessible_lifts"], "lift"),
        "stairs": (station["staircases"], "staircase"),
        "platformDoors": (station["platform_door_openings"], "platform opening"),
        "lights": (e["platform_m2"], "m² of platform"),
        "island": (station["elevated"], "raised island"),
        "platformPile": (piles["platform_shafts"] * piles["length_m"], "drilled metre"),
        "solar": (p["pv_kw"], "kWp"),
        "storage": (e["stationary_kwh"], "kWh"),
        "setBattery": (e["emergency_kwh"], "kWh"),
        "battery": (p["pack_kwh"], "kWh protected"),
        "ac": (p["components"]["Roof HVAC module"], "roof unit"),
        "doors": (p["components"]["Door opening and controller"], "opening"),
        "interior": (p["cars"], "car"),
        "bogies": (p["components"]["Removable powered bogie"], "bogie equipment set"),
        "girder": (beam["count"], "girder"),
        "pier": (pier["count"], "support"),
        "routePile": (piles["route_shafts"] * piles["length_m"], "drilled metre"),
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
        "depotPay": (works["depot_track"]["track_m"], "track metre"),
        "trackPlant": (length, "track metre"),
    }

    def add(name, note, scope, v, identifier, spare_share=0):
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
                group=GROUPS[scope],
                spares=spare_share,
                factor=factor(scope, amounts),
            )
        )

    def rest(scope):
        return amounts[scope] - fsum(
            r["allowance"] for r in rows if r["scope"] == scope
        )

    for identifier, name, note, v in (
        (
            "lifts",
            "Accessible lifts",
            "Keep both routes at every new site",
            e["lifts_usd"],
        ),
        ("stairs", "Fixed stairs", "No escalators in the bill", e["stairs_usd"]),
        (
            "platformDoors",
            "Platform doors",
            "Both platform edges, separate from train doors",
            sites["platform_doors"],
        ),
        (
            "lights",
            "Lighting and fire services",
            "Combined allowance. Local distribution stays below",
            sites["lighting_fire"],
        ),
        (
            "island",
            "Platform supports",
            "Separate footings, columns and heads, excluding shafts",
            piles["platform_shallow_usd"],
        ),
        (
            "platformPile",
            "Extra platform shafts",
            "Existing length only. Verify net changes to footings",
            piles["platform_usd"],
        ),
    ):
        add(name, note, "stations_access", v / MILLION, identifier)
    add(
        "Remaining station work",
        f"{p['site_count']} new sites. Panels, slabs, finishes, links, approaches, dispatch and local power",
        "stations_access",
        rest("stations_access"),
        "sites",
    )
    add(
        "Solar generation",
        "Network supply before shared allowances",
        "grid_charging_buffers",
        power["pv"],
        "solar",
    )
    add(
        "Stationary batteries",
        "Shared storage. No dedicated station backup specified",
        "grid_charging_buffers",
        power["stationary_storage"],
        "storage",
    )
    add(
        "Network feeders",
        "Distribution and grid connections",
        "line_traction_supply",
        power["feeders"],
        "feeders",
    )
    add(
        "Charging plant",
        "Station and depot charging",
        "line_traction_supply",
        power["chargers"],
        "chargers",
    )
    for identifier, name, note, v in (
        (
            "battery",
            "Traction batteries",
            "Include thermal and fire protection",
            vehicle["traction_pack"] + vehicle["thermal_and_fire"],
        ),
        (
            "setBattery",
            "Emergency supply",
            "Independent train battery",
            vehicle["emergency"],
        ),
        (
            "ac",
            "Air conditioning and ventilation",
            "Roof equipment. Confirm electrical and cooling duties",
            vehicle["hvac"],
        ),
        (
            "doors",
            "Train doors",
            "Two leaves, drive and controller per opening",
            vehicle["door"] + e["door_controls_usd"],
        ),
        (
            "interior",
            "Enclosure and interior",
            "Skin, glass, insulation, floor, seating and accessible fittings",
            vehicle["enclosure_interior"],
        ),
        (
            "bogies",
            "Powered running equipment",
            "Wheels, bearings, springs, brakes, motors, drives and mounting. Frames separate",
            e["running_equipment_usd"],
        ),
    ):
        add(name, note, "vehicles", v * (1 + spares) / MILLION, identifier, spares)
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
        f"{p['fleet']} sets. Stock, consumables, connections, other controls, auxiliaries and their spares",
        "vehicles",
        rest("vehicles"),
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
    depot_wage = works["depot_track"]["field_wages_usd"] / MILLION
    add(
        "Depot track wages",
        "Fit rails and fasteners in stabling roads and workshops",
        "depots_control",
        depot_wage,
        "depotPay",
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
        / MILLION
        - depot_wage,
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
    for identifier, name, note, v in (
        (
            "girder",
            "Prestressed girders",
            f"Mean across {beam['length_m']:,.0f} m. Include reinforcement, strand, fabrication and final stressing",
            beam["subtotal_usd"],
        ),
        (
            "pier",
            "Shared route supports",
            "Footing, column, head, steel and field work. Additional shafts separate",
            pier["subtotal_usd"],
        ),
        (
            "routePile",
            "Extra route shafts",
            "Existing length only. Retain ordinary supports",
            piles["route_usd"],
        ),
        (
            "yards",
            "Casting yards",
            "Forms and hardstand inside the viaduct bill only",
            audit["works"]["in_civil_usd"],
        ),
    ):
        add(name, note, "elevated_civil", v / MILLION, identifier)
    add(
        "Remaining viaduct work",
        "Bearings, joints, drains, closures and other site work",
        "elevated_civil",
        rest("elevated_civil"),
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
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate quote identifier")
    for k in GROUPS:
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
                weaker=p["verification"]["pier"]["route_trials"][1],
                pileRate=SOURCES["site"]["pile_usd_m"],
                pileLength=p["verification"]["shafts"]["length_m"],
                maxSupportCount=p["verification"]["pier"]["count"],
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
    data = inputs(book)
    write_csv(
        folder / "unit-rates.csv",
        [
            dict(
                stage=p["stage"],
                order=p["assembly"],
                package=r["scope"],
                item=r["name"],
                unit=r["unit"] or "package",
                quantity=round(r["quantity"], 8),
                usd_per_unit=round(
                    r["allowance"] * MILLION / r["quantity"] / (1 + r["spares"]), 12
                ),
                initial_spares_fraction=r["spares"],
                direct_usd=round(r["allowance"] * MILLION, 4),
                change_factor=r["factor"],
                inclusions=r["note"],
            )
            for p, s in zip(book["packages"], data["stages"], strict=True)
            for r in s["rows"]
        ],
    )
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    template = TEMPLATE.read_text()
    if template.count("__QUOTES__") != 1 or "</" in raw:
        raise ValueError("Invalid quote data")
    (folder / "Quote-check.html").write_text(template.replace("__QUOTES__", raw))
