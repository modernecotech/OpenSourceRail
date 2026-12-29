"""Build a Baghdad GoA4 order from the local steel shop, not a complete-train price.

Use the revised shop article, its member list, manufacturing route and installed
allocations together. The price is an enquiry, not installed or measured evidence.
"""

import csv
import json
import tomllib
from functools import lru_cache
from importlib import import_module
from math import ceil, isclose
from pathlib import Path

from cities.Baghdad import iraq_power
from engineering.station_rail.common import identity
from .survey import HERE, ROOT

BG = ROOT / "cities/Baghdad"
ENG = BG / "engineering"
SHOP = ENG / "prototype"
RAPID = import_module("cities.Baghdad.engineering.prototype.rapid-production.compare")
SPEC = HERE / "local-production.toml"
LOCAL = tomllib.loads(SPEC.read_text())
V = LOCAL["vehicle"]
POLICY = iraq_power.read_toml("residential-access.toml")["planning_service"]
SYSTEM = iraq_power.read_toml("system.toml")
CAR = SYSTEM["vehicle"]
GEOM = SYSTEM["vehicle_geometry"]
CONTROL = SYSTEM["control_electronics"]
ELECTRONICS = LOCAL["electronics"]
ENERGY_PATH = HERE / "energy.toml"
ENERGY = tomllib.loads(ENERGY_PATH.read_text())
BAT = ENERGY["storage"]
FX = iraq_power.read_toml("iraq-market.toml")["currency"]["iqd_per_usd"]
BASKET = iraq_power.read_toml("airport-works.toml")
CIVIL = ENG / "mechanical/civil"
SCHEDULE = ROOT / "docs/operator-review/delivery/quantities.json"
LINE = ROOT / "campaigns/line30-affordable-benchmark.toml"
TRACK = ROOT / "docs/design-engine/line30-benchmark/result.json"
IQ = tomllib.loads(LINE.read_text())
CAP = IQ["capital"]
BENCH = json.loads(TRACK.read_bytes())["civil"]
LAND = tomllib.loads((HERE / "mandate.toml").read_text())["industrial_land"]
BASIS = LOCAL["price_basis"]
CASES = (BASIS,)
# Shared engineering studies retain their full historical sensitivity tables.
# Slot 0 is the series-production schedule used for the original staged order.
SHARED_RATE = "low"
if BASIS != "optimised" or RAPID.RATE_CASES[0] != SHARED_RATE:
    raise ValueError("Check the series-production rate mapping")


def sources():
    return [
        Path(__file__),
        SPEC,
        ENERGY_PATH,
        LINE,
        TRACK,
        SCHEDULE,
        HERE / "mandate.toml",
        BG / "train-operation.toml",
        CIVIL / "concept.toml",
        CIVIL / "section-results.json",
        SHOP / "vehicle-factory/installed-fitout-bom.csv",
        SHOP / "shop-costs.json",
        SHOP / "cam/sheet-schedule.csv",
        Path(RAPID.__file__),
        *(SHOP / f for f in RAPID.SOURCE_FILES),
    ]


@lru_cache(maxsize=1)
def article():
    src, shop, cam, rates, revised, _ = RAPID.read_source(SHOP)
    ga = json.loads(src["vehicle-factory/installed-ga.json"])
    service = json.loads((SHOP / "shop-costs.json").read_bytes())
    if any(
        ga[k] != shop[k] or ga[k] != service[k]
        for k in ("candidate_id", "frame_revision")
    ):
        raise ValueError("Reconcile the vehicle drawing, shop and rate register")
    if iraq_power.read_toml("train-operation.toml") != dict(
        grade_of_automation="GoA4", permanent_driver_cabs=0, outer_end_use="passenger"
    ):
        raise ValueError("Review cab, rescue and passenger space")
    if (
        CAR["cars_per_train"],
        CAR["normal_places_per_train"],
        CAR["axles_per_train"],
    ) != (6, 700, 24):
        raise ValueError("Re-evaluate the steel train and workcells")
    labour = json.loads(SCHEDULE.read_bytes())["studies"]["first"]["vehicle"]
    gross = ga["gross_stock_kg_per_car"]
    bars = RAPID.read_csv(src["cam/saw-stock.csv"])
    weight = {
        x["nominal_stock_mm"]: float(x["nominal_kg_per_m"])
        for x in revised
        if x["nominal_kg_per_m"]
    }
    # Order complete bars and plate sheets. Reuse the opening yield on subsequent
    # orders. Do not sell offcuts twice or count the gross cut list again.
    kg = sum(
        weight[b["stock_section"]] * int(b["bars"]) * float(b["raw_length_mm"]) / 1000
        for b in bars
    )
    steel = tomllib.loads((CIVIL / "concept.toml").read_text())["materials"][
        "steel_mass_kg_m3"
    ]
    with (SHOP / "cam/sheet-schedule.csv").open() as stream:
        layouts = {}
        for b in csv.DictReader(stream):
            charge = (
                int(b["sheets"])
                * float(b["sheet_x_mm"])
                * float(b["sheet_y_mm"])
                * float(b["thickness_mm"])
                * steel
                / 1e9
            )
            if charge != layouts.setdefault(b["layout"], charge):
                raise ValueError("Inconsistent plate nesting")
        kg += sum(layouts.values())
    bought = kg / cam["cars"]
    if bought < gross or not isclose(bought / gross, 1, rel_tol=0.3):
        raise ValueError("Raw stock and cut mass")
    counts = shop["opening_drivers"]
    if (
        counts["Braced steel body"] != cam["cars"]
        or sum(labour["hours_per_car_by_stage"].values())
        != labour["direct_assembly_labour"]["hours_per_car"]
    ):
        raise ValueError("Wrong assembly or labour edition")
    names = {r["id"] for r in shop["resources"] if r["shop"] == "Vehicle works"}
    if set(LOCAL["workshop"]) != names or any(
        not isinstance(v, (int, float)) or v <= 0 for v in LOCAL["workshop"].values()
    ):
        raise ValueError("Match every operation to one local rate")
    local = {
        "rates": {
            k: dict(basis=rates["rates"][k]["basis"], usd=[v] * len(RAPID.RATE_CASES))
            for k, v in LOCAL["workshop"].items()
        }
    }
    return (shop, cam, local, RAPID.screen_tubes(bars, revised), labour, gross, bought)


def sizes(sets, lines):
    if type(sets) != int or sets < 1:
        raise ValueError("A complete railway needs an integer fleet")
    depot_bays = ceil(sets * CAP["depot_workshop_fraction_of_fleet"])
    depots = ceil(sets / POLICY["nominal_sets_per_depot"])
    repair = depot_bays * CAP["depot_bay_length_m"] * CAP["depot_bay_width_m"]
    track = sets * CAP["depot_storage_length_per_train_m"]
    centres = ceil(depots / POLICY["nominal_depots_per_control_centre"])
    # Capacity reserved for a rapid two-year series after prototype preparation.
    years = LOCAL["capital"]["first_build_years"] - LAND["non_production_years"]
    cars = sets * CAR["cars_per_train"]
    assembly = ceil(
        cars
        * LAND["assembly_days_per_car"]
        / (years * LAND["workdays"] * LAND["utilisation"])
    )
    approaches = max(depots, lines)
    access = approaches * LOCAL["yard"]["approach_m"]
    return dict(
        fleet=sets,
        approaches=approaches,
        approach_length_m=access,
        approach_m2=access * LOCAL["yard"]["approach_width_m"],
        turnouts=sets + depot_bays + 2 * depots,
        cars=cars,
        depots=depots,
        centres=centres,
        maintenance_bays=depot_bays,
        depot_m2=ceil(
            (track * CAP["depot_storage_track_pitch_m"] + repair)
            * (1 + CAP["depot_circulation_fraction"])
        ),
        workshop_m2=repair,
        storage_m=track,
        production_years=years,
        assembly_bays=assembly,
        vehicle_floor_m2=ceil(
            assembly * CAP["assembly_bay_area_m2"] * CAP["factory_storage_area_factor"]
        ),
    )


@lru_cache(maxsize=512)
def frames(cars):
    shop, cam, rates, tubes, *_ = article()
    if not 1 <= cars <= V["max_frame_batch"]:
        raise ValueError("Divide the order into parallel production lots")
    r = RAPID.quote(shop, rates, cam, tubes, cars, "shared_cnc")
    return dict(
        cars=cars,
        days=r["last_coated_frame_set_shift_days"],
        crew_hours=r["direct_local_crew_hours"],
        machines=r["machine_counts"],
        price={BASIS: r["price_cases"][SHARED_RATE]},
    )


def fitout(cars, years, i):
    shop, cam, rates, *_ = article()
    # Separate purchase and hire. Body and bare bogie frame resources are in
    # the rapid shop estimate. Remaining operations start at bogie fit.
    start = False
    purchases = hires = 0
    lanes = {}
    bookings = {}
    for row in shop["resources"]:
        key = row["id"]
        if key == "vehicle-bogie-fit":
            start = True
        if row["shop"] != "Vehicle works":
            continue
        loads = row["load"]
        if not start:
            # The frame route already hires the crane and tracker for
            # bodies and bogies. Add the later loads on the same resources.
            extra = {
                "vehicle-shop-crane": "Roof HVAC module",
                "vehicle-metrology": "Door opening and controller",
            }
            if key not in extra:
                continue
            loads = [x for x in loads if extra[key] in x["items"]]
            if len(loads) != 1:
                raise ValueError("Reconcile the frame and finishing resources")
        rate = rates["rates"][key]
        hours = (
            sum(
                sum(
                    (
                        cam["cars"]
                        if k == "onboard_contact_sets"
                        else shop["opening_drivers"][k]
                    )
                    for k in load["items"]
                )
                * load["hours"]
                * load.get("multiplier", 1)
                for load in loads
            )
            * cars
            / cam["cars"]
        )
        # The frame comparison already books the complete tracker setup.
        setup = (
            0
            if key == "vehicle-metrology"
            else sum(load.get("setup_hours", 0) for load in loads)
        )
        days = years * LAND["workdays"]
        count = max(
            row.get("minimum", 1),
            ceil(hours / (days * row["usable_hours_per_day"] - setup)),
        )
        lanes[key] = count
        booked = hours + setup * count
        bookings[key] = dict(
            hours=hours,
            setup=setup * count,
            booked=booked,
            shifts=ceil(booked / row["usable_hours_per_day"]),
        )
        usd = rate["usd"][i]
        if rate["basis"] == "units":
            purchases += usd * count
        elif rate["basis"] == "hours":
            hires += usd * booked
        elif rate["basis"] == "shift":
            hires += usd * ceil(booked / row["usable_hours_per_day"])
        else:
            raise ValueError(key)
    if len(lanes) != 14:
        raise ValueError("Reconcile assembly scope with the current shop")
    return purchases, hires, lanes, bookings


def rail_rates(i):
    track = BENCH["beam"]
    rate = BENCH["unit_rates"][SHARED_RATE]
    process = BENCH["process_assumptions"]
    return dict(
        rail_kg_m=track["running_rail_kg"] / track["span_m"],
        fasteners_m=track["direct_fastener_sets"] / track["span_m"],
        rail=rate["rail_factory_iqd_kg"] / FX,
        fastening=rate["complete_8kg_fastener_factory_iqd_set"] / FX,
        installation=rate["rail_field_install_iqd_track_m"] / FX,
        weld=process["butt_weld_complete_iqd_each"][i] / FX,
        access=process["protected_walkway_iqd_per_track_m"][i] / FX,
    )


def depot(dim, i):
    c = CAP
    r = LOCAL["route"]
    t = rail_rates(i)
    centres = dim["centres"]
    bays = dim["maintenance_bays"]
    length = dim["storage_m"] + bays * c["depot_bay_length_m"]
    ways = (
        length
        * (
            t["rail_kg_m"] * t["rail"]
            + t["fasteners_m"] * t["fastening"]
            + t["installation"]
        )
        + ceil(length / 20) * 2 * t["weld"]
    )
    return dict(
        ground=dim["depot_m2"] * c["depot_earthworks_iqd_per_m2"][i] / FX,
        workshops=dim["workshop_m2"] * c["depot_building_iqd_per_m2"][i] / FX,
        stabling=length * c["depot_trackbed_iqd_per_track_m"][i] / FX + ways,
        turnouts=dim["turnouts"] * LOCAL["yard"]["turnout"],
        yard_access=dim["approach_length_m"] * LOCAL["yard"]["approach_usd_metre"]
        + dim["approaches"] * LOCAL["yard"]["connection_signals"],
        workshop_kit=bays * c["depot_workshop_equipment_iqd_per_bay"][i] / FX,
        services=dim["depots"] * c["depot_services_iqd"][i] / FX,
        control=centres
        * (
            r["control_area_m2"] * c["depot_building_iqd_per_m2"][i] / FX
            + r["control_backup"]
            + ELECTRONICS["occ_equipment_set"]
        ),
    )


@lru_cache(maxsize=512)
def order(sets, lines):
    shop, cam, rates, tubes, labour, gross, bought = article()
    sizes_ = sizes(sets, lines)
    years, cars = sizes_["production_years"], sizes_["cars"]
    n, remainder = divmod(cars, V["max_frame_batch"])
    lots = [frames(V["max_frame_batch"])] * n + (
        [frames(remainder)] if remainder else []
    )
    frame_hours = sum(t["crew_hours"] for t in lots)
    direct = labour["direct_assembly_labour"]
    total_hours = direct["hours_per_car"] * cars
    if frame_hours >= total_hours:
        raise ValueError("Shop hours outside train budget")
    window = years * LAND["workdays"] * V["shifts"]
    longest = max(x["days"] for x in lots) + V["tail_shift_days"]
    if longest > window:
        raise ValueError("Revise production sequence")
    drivers = shop["opening_drivers"]
    quantities = {
        k: round(cars * v / cam["cars"])
        for k, v in drivers.items()
        if k
        in [
            "Wheelset",
            "Removable powered bogie",
            "Axlebox bearing positions",
            "Door opening and controller",
            "Roof HVAC module",
            "Axle drive module",
            "Primary spring interface",
            "Secondary spring interface",
            "Brake controller",
            "atp_channels",
            "radio_links",
            "tcms_nodes",
            "inverter_control_units",
            "train_service_power_units",
        ]
    }
    quantities.update(
        socket_monitors=cars,
        station_sockets=cars,
        traction_modules=cars,
        emergency_packs=sets,
    )
    if (
        quantities["Wheelset"] != quantities["Axle drive module"]
        or quantities["Axle drive module"] != sets * CAR["axles_per_train"]
        or quantities["Door opening and controller"]
        != 2 * cars * CAR["door_openings_per_car_each_side"]
    ):
        raise ValueError("Unexpected gear or doorway count")
    prices = {}
    for i, key in enumerate(CASES):
        kit, hire, lanes, bookings = fitout(cars, years, i)
        frame = [f["price"][key] for f in lots]
        setup = sum(t["setup_tooling_usd"] for t in frame)
        labour_rate = (
            direct["cases"][SHARED_RATE]["usd_per_car"] / direct["hours_per_car"]
        )
        # Credit all local frame labour before loading the remaining assembly
        # hours. Hired operations and the full powered fit-out stay separate.
        vehicle = dict(
            steel=bought
            * cars
            * BASKET["materials"]["reinforcing_steel_iqd_t"]
            / 1000
            / FX
            * V["stock_multiplier"],
            frame_work=sum(t["total_usd"] - t["setup_tooling_usd"] for t in frame),
            assembly=(total_hours - frame_hours) * labour_rate + hire,
            trial_checks=V["final_test_hours"] * cars * labour_rate,
        )
        for driver, item in [
            ("Wheelset", "wheelset"),
            ("Axlebox bearing positions", "axlebox"),
            ("Primary spring interface", "primary"),
            ("Secondary spring interface", "secondary"),
            ("Removable powered bogie", "brake_per_bogie"),
            ("Door opening and controller", "door"),
            ("Roof HVAC module", "hvac"),
        ]:
            vehicle[item] = quantities[driver] * V[item]
        for k in (
            "enclosure_interior",
            "couplers_gangways_recovery",
            "harness_cooling_auxiliaries",
        ):
            vehicle[k] = cars * V[k]
        for k in ("motor_gear", "drive_module", "mounting_protection"):
            vehicle[k] = quantities["Axle drive module"] * V[k]
        vehicle["control"] = sum(
            quantities[field] * ELECTRONICS[name]
            for field, name in [
                ("atp_channels", "atp_channel"),
                ("radio_links", "radio_link"),
                ("tcms_nodes", "tcms_node"),
                ("Door opening and controller", "door_controller"),
                ("Brake controller", "brake_controller"),
                ("train_service_power_units", "train_service_power_unit"),
                ("socket_monitors", "socket_monitor"),
                ("inverter_control_units", "inverter_control_unit"),
            ]
        )
        vehicle["emergency"] = sets * BAT["service_kwh"] * BAT["emergency_per_kwh"]
        vehicle["traction_pack"] = cars * BAT["per_car_kwh"] * BAT["pack_per_kwh"]
        vehicle["thermal_and_fire"] = (
            cars * BAT["per_car_kwh"] * BAT["thermal_fire_enclosure_per_kwh"]
        )
        vehicle["sockets"] = cars * BAT["train_socket_per_car"]
        vehicle["spares"] = (
            sum(
                v
                for n, v in vehicle.items()
                if n not in ("steel", "frame_work", "assembly", "trial_checks")
            )
            * V["spares_share"]
        )
        facilities = depot(sizes_, i)
        tooling = dict(
            frame_tools=setup,
            assembly_kit=kit,
            hall=sizes_["vehicle_floor_m2"]
            * CAP["factory_building_iqd_per_m2"][i]
            / FX,
            article=V["first_off"] * 1e6,
            recovery=sizes_["depots"] * LOCAL["route"]["rescue_vehicle"],
        )
        costs = dict(
            vehicles=vehicle, depots_control=facilities, tooling_recovery=tooling
        )
        prices[key] = dict(
            parts_usd=costs,
            direct_usd_m={k: sum(a.values()) / 1e6 for k, a in costs.items()},
        )
    return dict(
        **sizes_,
        article=shop["candidate_id"],
        frame_revision=shop["frame_revision"],
        configuration=identity(
            [
                shop["candidate_id"],
                shop["frame_revision"],
                V["motor_kw_per_axle"],
                V["converter_kva_per_axle"],
                ENERGY["revision"],
                BAT["per_car_kwh"],
                BAT["service_kwh"],
                sets,
                lines,
                sizes_,
                quantities,
            ]
        ),
        gross_car_kg=gross,
        stock_car_kg=bought,
        components=quantities,
        frame_orders=[{k: v for k, v in a.items() if k != "price"} for a in lots],
        fitout_lanes=lanes,
        fitout_bookings=bookings,
        frame_shift_days=longest - V["tail_shift_days"],
        shift_days_with_tail=longest,
        available_shift_days=window,
        direct_hours=total_hours,
        frame_hours=frame_hours,
        prices=prices,
        physical_acceptance=False,
        complete_supplier_offer=False
    )
