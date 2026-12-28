"""Trace Iraqi concession costs from priced items to the financing enquiry."""

from math import isclose
from .capital import write_csv
from .finance import P
from .inputs import export_lines
from .factory import CASES, LOCAL, BAT, CAR, ELECTRONICS


def purchases(factory, power, platforms, sites, km, level, group, item, cost):
    """Split measured or counted items. Keep any unseparated allowance as a lot."""
    i = CASES.index(level)
    car = factory["cars"]
    fleet = factory["fleet"]
    q = factory["components"]
    rows = []

    def quote(part, quantity, unit, rate=None):
        if quantity <= 0:
            raise ValueError("Empty purchase " + part)
        price = cost / quantity if rate is None else rate
        rows.append(
            dict(
                item=part,
                quantity=quantity,
                unit=unit,
                unit_usd=price,
                usd_m=price * quantity / 1e6,
            )
        )

    if group == "vehicles":
        if item == "control":
            for source, label in (
                ("atp_channels", "atp_channel"),
                ("radio_links", "radio_link"),
                ("tcms_nodes", "tcms_node"),
                ("Door opening and controller", "door_controller"),
                ("Brake controller", "brake_controller"),
                ("train_service_power_units", "train_service_power_unit"),
                ("socket_monitors", "socket_monitor"),
                ("inverter_control_units", "inverter_control_unit"),
            ):
                quote(label, q[source], "assembly", ELECTRONICS[label][i])
        else:
            quantity, unit = {
                "steel": (car * factory["stock_car_kg"], "kg purchased"),
                "wheelset": (q["Wheelset"], "wheelset"),
                "axlebox": (q["Axlebox bearing positions"], "position"),
                "primary": (q["Primary spring interface"], "interface"),
                "secondary": (q["Secondary spring interface"], "interface"),
                "brake_per_bogie": (q["Removable powered bogie"], "bogie"),
                "door": (q["Door opening and controller"], "opening"),
                "hvac": (q["Roof HVAC module"], "unit"),
                "motor_gear": (q["Axle drive module"], "drive"),
                "drive_module": (q["Axle drive module"], "converter"),
                "mounting_protection": (q["Axle drive module"], "axle"),
                "emergency": (fleet * BAT["service_kwh"], "kWh"),
                "traction_pack": (car * BAT["per_car_kwh"], "kWh"),
                "thermal_and_fire": (car * BAT["per_car_kwh"], "kWh"),
                "sockets": (q["station_sockets"], "socket"),
                "spares": (1, "fleet allowance"),
            }.get(item, (car, "car"))
            quote(item, quantity, unit)
    elif group == "line_traction_supply":
        depot = factory["maintenance_bays"] * BAT["isolated_depot_charger_kw"]
        kw = power["departure_kw"] + depot
        if item == "chargers":
            quote(
                "station_chargers",
                power["departure_kw"],
                "kW DC",
                BAT["charger_per_kw"][i],
            )
            quote("maintenance_chargers", depot, "kW DC", BAT["charger_per_kw"][i])
            quote(
                "coupling",
                power["nominal_protection_sections"],
                "face",
                BAT["station_coupling_per_face"][i],
            )
        else:
            quote(
                "grid_protection",
                power["nominal_supply_sites"],
                "site",
                BAT["grid_protection_per_site"][i],
            )
            quote(
                "network_feed",
                kw / BAT["charger_efficiency"],
                "kW AC",
                BAT["network_feed_per_kw"][i],
            )
            quote(
                "distribution", km * 1000, "route metre", BAT["distribution_per_m"][i]
            )
    elif group == "stations_access" and item == "access":
        for label, multiple in (("lift", 2), ("stairs", 2), ("covered_approach", 1)):
            quote(label, sites * multiple, "installation", LOCAL["station"][label][i])
    elif group == "depots_control" and item == "yard_access":
        quote(
            "approach",
            factory["approach_length_m"],
            "track metre",
            LOCAL["yard"]["approach_usd_metre"][i],
        )
        quote(
            "connection_signals",
            factory["approaches"],
            "approach",
            LOCAL["yard"]["connection_signals"][i],
        )
    elif not cost:
        quote(item, 1, "no work in this scope")
    else:
        quantity, unit = {
            ("grid_charging_buffers", "pv"): (power["pv_mwp"] * 1000, "kWp"),
            ("grid_charging_buffers", "stationary_storage"): (
                power["stationary_mwh"] * 1000,
                "kWh",
            ),
            ("depots_control", "ground"): (factory["depot_m2"], "m2"),
            ("depots_control", "workshops"): (factory["workshop_m2"], "m2"),
            ("depots_control", "turnouts"): (factory["turnouts"], "turnout"),
            ("depots_control", "workshop_kit"): (factory["maintenance_bays"], "bay"),
            ("depots_control", "services"): (factory["depots"], "depot"),
            ("depots_control", "control"): (factory["centres"], "centre"),
            ("tooling_recovery", "hall"): (factory["vehicle_floor_m2"], "m2"),
            ("tooling_recovery", "recovery"): (factory["depots"], "vehicle"),
            ("stations_access", "platform_doors"): (
                (platforms or 0)
                * 2
                * CAR["cars_per_train"]
                * CAR["door_openings_per_car_each_side"],
                "opening",
            ),
            ("stations_access", "dispatch"): (platforms, "line platform"),
            ("stations_access", "distribution"): (sites, "site"),
            ("brake_protection_recovery", "brake_protection_recovery"): (sites, "site"),
        }.get((group, item), (1, "lot"))
        quote(item, quantity, unit)
    if not isclose(sum(x["usd_m"] for x in rows) * 1e6, cost, abs_tol=1e-5):
        raise ValueError("Wrong purchased quantities for " + item)
    return rows


def orders(candidate, level):
    a = (
        candidate["terms"]
        if level == "base"
        else candidate["alternative_accounts"][level + " cost"]["terms"]
    )
    prices = candidate["components"][level]
    amounts = prices["direct_scope_usd_m"]
    ledger = []

    def line(group, part, usd_m):
        for row in purchases(
            candidate["factory"],
            candidate["power"],
            candidate["station_templates"]["platforms"],
            candidate["cost"]["sites"],
            candidate["cost"]["km"],
            level,
            group,
            part,
            usd_m * 1e6,
        ):
            ledger.append(
                dict(
                    opening=a["name"],
                    assembly=candidate["assembly_id"],
                    rates=level,
                    scope=group,
                    parent=part,
                    **row,
                    supplier_price_verified=False
                )
            )

    for item, value in amounts.items():
        parts = candidate["factory"]["prices"][level]["parts_usd"]
        if item in parts:
            items = parts[item]
        elif item == "stations_access":
            items = prices["station_items_usd"]
        elif item in ("line_traction_supply", "grid_charging_buffers"):
            labels = (
                ("feeders", "chargers")
                if item == "line_traction_supply"
                else ("pv", "stationary_storage")
            )
            items = {k: prices["plant_usd_m"][k] * 1e6 for k in labels}
        else:
            line(item, item, value)
            continue
        if not isclose(sum(items.values()) / 1e6, value):
            raise ValueError("Reconcile " + item)
        for k, amount in items.items():
            line(item, k, amount / 1e6)
    bridge = dict(
        design=prices["design_usd_m"],
        testing=prices["testing_usd_m"],
        freight_and_duty=prices["included_logistics_tax_usd_m"],
        contingency=prices["allowance_usd_m"] - prices["included_logistics_tax_usd_m"],
        sourcing=a["contract"] - a["contract"] / (1 + P["uk_share"] * P["uk_uplift"]),
        automation=a["automation_capex"],
    )
    # Feed the loaded price of circulation from the same service test.
    bridge["peak_circulation"] = candidate["peak_costs"][level]
    for k, v in bridge.items():
        line("completion", k, v)
    if not isclose(sum(x["usd_m"] for x in ledger), a["installed"]):
        raise ValueError("Items and investor terms differ")
    return ledger


def export(candidate, level):
    c = candidate["components"][level]
    a = (
        candidate["terms"]
        if level == "base"
        else candidate["alternative_accounts"][level + " cost"]["terms"]
    )
    rows = []
    for r in export_lines(c):
        before = r["included"]
        uplift = before * P["uk_share"] * P["uk_uplift"]
        rows.append(
            dict(
                opening=a["name"],
                rates=level,
                scope=r["item"],
                price_usd_m=r["gross"],
                enquiry_share=r["fraction"],
                excluded_usd_m=r["gross"] - before,
                uplift_usd_m=uplift,
                request_usd_m=before + uplift,
                eligibility_confirmed=False,
            )
        )
    if not isclose(sum(x["request_usd_m"] for x in rows), a["contract"]):
        raise ValueError("Export scope")
    return rows


def grouped(candidate, level):
    c = candidate["components"][level]
    a = c["direct_scope_usd_m"]
    groups = {
        "Structures, rail and site works": c["direct_total_usd_m"]
        - sum(
            a[k]
            for k in (
                "vehicles",
                "stations_access",
                "depots_control",
                "tooling_recovery",
                "line_traction_supply",
                "grid_charging_buffers",
                "brake_protection_recovery",
                "signalling_comms",
            )
        ),
        "Stations and step-free access": a["stations_access"],
        "Complete trains with batteries": a["vehicles"],
        "Depot, factory and control": a["depots_control"] + a["tooling_recovery"],
        "Charging, solar and storage": a["line_traction_supply"]
        + a["grid_charging_buffers"],
        "Signals and recovery": a["brake_protection_recovery"] + a["signalling_comms"],
        "Design, testing and delivery": c["design_usd_m"]
        + c["testing_usd_m"]
        + c["included_logistics_tax_usd_m"],
        "Contingency": c["allowance_usd_m"] - c["included_logistics_tax_usd_m"],
    }
    records = orders(candidate, level)
    groups["Peak, automation and UK sourcing"] = sum(
        r["usd_m"]
        for r in records
        if r["scope"] == "completion"
        and r["item"] in ("sourcing", "automation", "peak_circulation")
    )
    if not isclose(sum(groups.values()), sum(r["usd_m"] for r in records)):
        raise ValueError("Budget grouping")
    groups["Installed total"] = sum(groups.values())
    return groups


def publish(folder, options):
    for file, fn in (("buy-list", orders), ("export-scope", export)):
        write_csv(
            folder / (file + ".csv"),
            [r for c in options.values() for k in CASES for r in fn(c, k)],
        )
    write_csv(
        folder / "charging.csv",
        [
            dict(
                opening=n,
                line=k,
                station=stop,
                faces=2,
                modules_each=x["modules"],
                kw_each=x["kw_per_face"],
                shared_station=sum(
                    stop in l["stations"] for l in c["power"]["lines"].values()
                )
                > 1,
                slow_cycle_margin_kwh=x["slower_margin_kwh"],
                measured=False,
            )
            for n, c in options.items()
            for k, x in c["power"]["lines"].items()
            for stop in x["stations"]
        ],
    )


def fleet_enquiry(plan):
    """Average and low quotes for a single bid. Each row is part of the works."""
    factory = plan["series"]
    power = plan["supply"]
    weight = plan["mobility"]["capital_weight"]
    costs = plan["installed"]
    prices = {}
    for level in CASES:
        raw = costs[level]
        parts = factory["prices"][level]["parts_usd"]
        lots = parts | {
            "grid_charging_buffers": {
                k: raw["plant_usd_m"][k] * 1e6 for k in ["pv", "stationary_storage"]
            },
            "line_traction_supply": {
                k: raw["plant_usd_m"][k] * 1e6 for k in ["feeders", "chargers"]
            },
        }
        for group, items in lots.items():
            total = 0
            for item, usd in items.items():
                for row in purchases(
                    factory,
                    power,
                    None,
                    plan["sites"],
                    plan["km"],
                    level,
                    group,
                    item,
                    usd,
                ):
                    key = group, item, row["item"]
                    rec = prices.setdefault(
                        key,
                        dict(
                            network=plan["name"],
                            study=plan["evaluation"],
                            factory=factory["configuration"],
                            trains=factory["fleet"],
                            scope=group,
                            parent=item,
                            item=row["item"],
                            unit=row["unit"],
                            quantity=row["quantity"],
                        ),
                    )
                    if row["unit"] != rec["unit"] or not isclose(
                        row["quantity"], rec["quantity"]
                    ):
                        raise ValueError("Incompatible bid prices")
                    rec[level + "_usd"] = row["unit_usd"]
                    total += row["usd_m"]
            if not isclose(total, raw["direct_scope_usd_m"][group]):
                raise ValueError("Equipment differs from priced scope " + group)
    for row in prices.values():
        price = row["base_usd"] * weight + row["low_usd"] * (1 - weight)
        yield dict(
            row,
            bid_unit_usd=price,
            bid_total_usd_m=price * row["quantity"] / 1e6,
            supplier_price_verified=False,
        )
