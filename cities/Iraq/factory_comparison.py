"""Baghdad first contracts, local production and import enquiries in 2026 USD.

Use complete, priced resilient orders and matched service. The same scope
must remain in both bids. Costs ending in _m are USD millions, areas in m².
No imported price or technical approval is inferred.
"""

from math import ceil, fsum, isclose, isfinite

M = 1_000_000
# All four belong in the industrial bill but do not attract fixed upkeep.
RUN = {"run_in", "standby", "production_power", "indirect"}
SITE = {"building", "access", "perimeter"}
TRACK = {"trial_track", "trial_checks", "dispatch", "points"}
# Keep the locally required independent proof, protected dispatch, QA and
# service equipment in the central comparison. Check site adequacy separately.
RETAIN = TRACK | {"qa", "battery", "handler", "forklift", "roads", "repairs"}
EQUIPMENT = {
    "vehicles",
    "tooling_recovery",
    "line_traction_supply",
    "grid_charging_buffers",
    "signalling_comms",
    "brake_protection_recovery",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(a, b, key):
    require(
        isfinite(a) and isfinite(b) and isclose(a, b, rel_tol=1e-10, abs_tol=1e-8), key
    )


def index(rows, key):
    result = {r[key]: r for r in rows}
    require(len(result) == len(rows), "Duplicate " + key)
    return result


def budget(spec, direct, vehicles=0.0, tools=0.0):
    """direct includes vehicles and tools. Only those two slices attract duty.

    A delivered quote already includes the vendor's sourcing and delivery
    costs. It enters as direct only. Owner integration and design still apply.
    """
    k = spec["local-production"]["capital"]
    p, content = spec["plan"], spec["funding"]["package"]
    design, test = direct * k["design"], direct * k["test"]
    duty = (vehicles + tools) * k["logistics_and_duty_on_equipment"]
    risk = (direct + design + test + duty) * k["contingency"]
    request = (
        content["vehicles"] * vehicles
        + content["tooling_recovery"] * tools
        + content["design"] * design
    )
    uk = request * p["uk_share"] * p["uk_uplift"]
    return dict(
        direct_m=direct,
        design_m=design,
        testing_m=test,
        duty_m=duty,
        risk_m=risk,
        uk_premium_m=uk,
        installed_m=direct + design + test + duty + risk + uk,
    )


def _production(o, spec):
    d, bid = o["delivery"], o["programme_bid"]
    v, power = d["vehicle"], d["supply"]
    n, cars = o["fleet"], o["cars"]
    w = v["works"]
    t, site = w["plan"], w["site"]
    target = t["capacity_sets"]
    require(
        all(
            o[k] and o[k] == d[k]
            for k in ("candidate", "assembly", "evaluation", "reserve_id")
        )
        and o["reserve_evaluation"]
        and o["provision"] == "resilient"
        and bid["stage"] == 1
        and bid["start"] == 0,
        "Need one matched resilient first order",
    )
    require(
        type(n) is int
        and 0 < n == v["fleet"] == bid["order_sets"] <= target
        and cars == v["cars"] == 6 * n
        and power["name"] == "Baghdad"
        and spec["system"]["vehicle"]["cars_per_train"] == 6
        and n >= power["active_fleet"] > 0
        and len(o["codes"]) == len(set(o["codes"]))
        and set(o["codes"]) == set(power["lines"]) == set(d["stock"])
        and o["interval"] == 300,
        "Different service or car count",
    )
    routes = index(bid["routes"], "line")
    require(
        set(routes) == set(o["codes"])
        and sum(x["new_sets"] for x in routes.values()) == n,
        "Route fleet",
    )
    for line, item in power["lines"].items():
        require(
            routes[line]["working"]
            == item["circuits"] * ceil(item["circulation_s"] / o["interval"])
            and power["frequencies"][line][0] * o["interval"] == 3600,
            "Working duty",
        )
    require(
        sum(x["working"] for x in routes.values()) == power["active_fleet"],
        "Peak fleet",
    )
    require(
        t == v["throughput_trial"]
        and t["production_order"] == v["production_order"]
        and target == v["capacity_sets"] == len(t["set_days"])
        and o["bays"] == v["assembly_bays"] == t["assembly_bays"]
        and site["floor_m2"] == t["vehicle_floor_m2"] == v["vehicle_floor_m2"]
        and t["passes_queue"]
        and t["set_days"] == sorted(t["set_days"]),
        "Workshop identity or queue",
    )
    same(t["set_days"][n - 1], t["order_day"], "Purchased set release")
    same(t["set_days"][-1], t["final_day"], "Capacity trial")
    land = spec["mandate"]["industrial_land"]
    same(t["days"], v["production_years"] * land["workdays"], "Production window")
    same(
        bid["series_start"] + 12 * t["order_day"] / land["workdays"],
        bid["series_finish"],
        "Series date",
    )
    reserve_floor = ceil(
        power["active_fleet"] * spec["plan"]["mobility"]["baghdad_spares"] - 1e-10
    )
    require(n >= power["active_fleet"] + reserve_floor, "Live fleet reserve")
    require(
        t["fitout_lanes"] == v["fitout_lanes"]
        and {r["resource"]: r["ordered"] for r in t["lanes"]} == v["fitout_lanes"],
        "Inconsistent production lanes",
    )
    available = o["bays"] - t["lost_bays"]
    require(
        available > 0
        and t["final_day"] + spec["industrial"]["days_handover"] <= t["days"]
        and bid["max_dispatch"] <= site["storage_sets"],
        "Production or storage hold",
    )
    require(
        site["delay_fits"]
        and site["power_after_loss"]
        and site["required_firm_kw"] <= site["remaining_kw"]
        and all(x["utilisation"] <= x["max_share"] + 1e-8 for x in t["lanes"]),
        "Plant limit",
    )
    require(
        bid["crew_factor"] == 1 and len(bid["passes"]) == len(bid["deliveries"]) == n,
        "Normal crew and series proof only",
    )
    for i, month in enumerate(bid["deliveries"]):
        same(
            month,
            bid["series_start"] + 12 * t["set_days"][i] / land["workdays"],
            "Delivered set",
        )
        require(bid["passes"][i] >= month, "Acceptance before release")
    released = running = 0
    for row in routes.values():
        released += row["new_sets"]
        running += row["working"]
        require(
            0
            < released
            == row["sets_required"]
            == ceil(running * n / power["active_fleet"] - 1e-10)
            <= n,
            "Pooled fleet allocation",
        )
        same(row["stock"], bid["passes"][released - 1], "Route stock release")
    return dict(
        sets=n,
        cars=cars,
        working=power["active_fleet"],
        capacity_sets=target,
        share=n / target,
        held_sets=target - n,
        physical_bays=o["bays"],
        usable_bays=available,
        mean_bay_load=cars
        * land["assembly_days_per_car"]
        / (available * t["days"] * land["utilisation"]),
        priced_cars_per_day=cars / t["days"],
        slot_cars_per_day=t["cars_day"],
        purchased_day=t["order_day"],
        capacity_day=t["final_day"],
        window_days=t["days"],
        floor_m2=site["floor_m2"],
        plot_m2=site["land_m2"],
        peak_kw=site["estimated_peak_kw"],
        main_plot_m2=site["plot_m2"],
        extra_land_m2=site["additional_plot_m2"],
        dispatch_peak=bid["max_dispatch"],
        sidings=site["storage_sets"],
        required_firm_kw=site["required_firm_kw"],
        post_fault_kw=site["remaining_kw"],
        roster=site["roster"],
        last_pass_month=bid["passes"][-1],
        route_months={k: r["earn_month"] for k, r in routes.items()},
        first_service_month=bid["first_service_month"],
        latest_month=bid["latest_month"],
        funded_completion_month=bid["completion"],
    )


def _money(o, spec):
    d, rates = o["delivery"], o["rates"]["optimised"]
    v, jobs = d["vehicle"], index(d["installation"]["jobs"], "job")
    b = rates["build"]
    parts = v["prices"]["optimised"]["parts_usd"]
    train, tools = parts["vehicles"], parts["tooling_recovery"]
    bill = v["works"]["bill"]
    rows = index(bill["items"], "item")
    require(RUN | SITE | TRACK | RETAIN <= rows.keys(), "Missing shop items")
    for k, x in rows.items():
        require(
            min(x["quantity"], x["usd_each"], x["addition_usd"]) >= 0,
            "Negative plant row",
        )
        same(x["quantity"] * x["usd_each"], x["usd"], k)
        same(x["addition_usd"] + x["already_in_order_usd"], x["usd"], k + " credit")
        credit = tools.get("hall" if k == "building" else k, 0)
        same(x["already_in_order_usd"], credit, k + " paid twice")
    gross = {k: x["usd"] / M for k, x in rows.items()}
    included = (fsum(tools.values()) - tools["recovery"]) / M
    same(included, bill["original_m"], "Original manufacturing tools")
    same(fsum(gross.values()), bill["direct_m"], "Gross works")
    same(bill["add_m"], b["factory_completion"], "Completion")
    same(included + bill["add_m"], bill["direct_m"], "Duplicate factory credit")
    fixed = included + bill["fixed_add_m"]
    same(fixed, fsum(x for k, x in gross.items() if k not in RUN), "Fixed works")
    same(gross["standby"] * M, v["works"]["plan"]["hire_reserve_usd"], "Booked standby")
    same(fsum(tools.values()) / M, b["tooling_recovery"], "Tool purchase")
    same(fsum(train.values()) / M, b["vehicles"], "Fleet")
    same(fsum(parts["depots_control"].values()) / M, b["depots_control"], "Depot")
    for x in jobs.values():
        same(
            x["loaded_m"] - x["inside_rate_m"] + x["local_operated_plant_m"],
            x["extra_m"],
            x["job"],
        )
    same(fsum(x["extra_m"] for x in jobs.values()), b["field_installation"], "Field")
    same(
        jobs["train_logistics"]["inside_rate_m"], gross["indirect"], "Logistics credit"
    )
    same(jobs["cars"]["quantity"], o["cars"], "Transfers")
    transfer = jobs["cars"]["local_operated_plant_m"]
    same(transfer, d["installation"]["transport_m"], "Local transfer")
    rigging = jobs["machines"]["extra_m"]
    premiums = {
        k: jobs[k]["extra_m"]
        for k in ("train_frame", "train_finish", "train_logistics")
    }
    power = rows["production_power"]
    prod = spec["industrial"]
    light = v["production_years"] * prod["kwh_m2_year"] * v["vehicle_floor_m2"]
    same(
        power["quantity"],
        light + prod["kwh_per_car"] * o["cars"],
        "Workshop electricity",
    )
    standing = light * power["usd_each"] / M
    spare = train["spares"] / M
    # These disjoint rows together span the factory and the supplied trains.
    purchase = dict(
        works=budget(spec, fixed + rigging, tools=included),
        campaign=budget(spec, gross["run_in"] + gross["standby"] + standing),
        manufacture=budget(
            spec,
            b["vehicles"]
            - spare
            + fsum(premiums.values())
            + gross["indirect"]
            + gross["production_power"]
            - standing,
            vehicles=b["vehicles"] - spare,
        ),
        initial_spares=budget(spec, spare, vehicles=spare),
        transfer=budget(spec, transfer),
    )
    total = {k: fsum(g[k] for g in purchase.values()) for k in purchase["works"]}
    same(
        total["direct_m"],
        b["vehicles"] + bill["direct_m"] + rigging + fsum(premiums.values()) + transfer,
        "Local scope",
    )
    # Close the allocation against the whole railway so a new allowance cannot silently drift.
    same(fsum(b.values()), rates["installed"], "Railway capital")
    k = spec["local-production"]["capital"]
    direct = fsum(
        x
        for t, x in b.items()
        if t
        not in {
            "automation",
            "extra_yard",
            "additional_service",
            "design",
            "testing",
            "uk_premium",
            "risk_and_freight",
        }
    )
    same(b["design"], direct * k["design"], "Design")
    same(b["testing"], direct * k["test"], "Testing")
    duties = fsum(b[t] for t in EQUIPMENT) * k["logistics_and_duty_on_equipment"]
    same(duties, d["duties"], "Duty")
    same(
        b["risk_and_freight"],
        duties
        + k["contingency"]
        * (b["design"] / k["design"] + b["design"] + b["testing"] + duties),
        "Contingency",
    )
    for key, fraction in spec["funding"]["package"].items():
        same(rates["components"][key], fraction * b[key], "Proposed package " + key)
    content = fsum(rates["components"].values())
    same(
        content * spec["plan"]["uk_share"] * spec["plan"]["uk_uplift"],
        b["uk_premium"],
        "UK allowance",
    )
    same(content + b["uk_premium"], rates["contract"], "Purchase enquiry")
    detail = dict(
        gross_works_m=bill["direct_m"],
        credited_m=included,
        completion_m=bill["add_m"],
        fixed_factory_m=fixed,
        premises_m=fsum(gross[k] for k in SITE),
        trial_and_dispatch_m=fsum(gross[k] for k in TRACK),
        article_m=gross["article"],
        process_equipment_m=fsum(
            x for k, x in gross.items() if k not in SITE | TRACK | RUN | {"article"}
        ),
        machines=jobs["machines"]["quantity"],
        machine_install_m=rigging,
        frame_tools_m=gross["frame_tools"],
        fitout_kit_m=gross["assembly_kit"],
        recovery_excluded_m=tools["recovery"] / M,
        reception_excluded_m=jobs["cars"]["extra_m"] - transfer,
        net_pay_topups_m=premiums,
        lighting_m=standing,
        production_m=gross["production_power"] - standing,
        indirect_m=gross["indirect"],
        run_in_m=gross["run_in"],
        standby_m=gross["standby"],
    )
    return purchase, total, detail


def _interim(o, spec):
    """Replicate raises.programme's early cost shares (quarters numbered from zero)."""
    bid = o["programme_bid"]
    phases = index(bid["phase"], "line")
    require(
        {k: (3 * r["begin"], r["active"]) for k, r in phases.items()}
        == {r["line"]: (r["earn_month"], r["working"]) for r in bid["routes"]},
        "Phasing differs from handed-over trains",
    )
    require(
        bid["first_service_month"] == min(r["earn_month"] for r in bid["routes"])
        and bid["latest_month"] == max(r["earn_month"] for r in bid["routes"]),
        "Route service dates",
    )
    fixed = spec["commercial-delivery"]["early_fixed_share"]
    rows = []
    if bid["window_clear"]:
        for quarter in range(bid["fare_month"] // 3, bid["completion"] // 3):
            live = sum(x["active"] for x in phases.values() if x["begin"] <= quarter)
            if live:
                share = live / o["delivery"]["supply"]["active_fleet"]
                rows.append(dict(quarter=quarter + 1, cost=fixed + (1 - fixed) * share))
    return rows


def _lifetime(
    o, spec, purchase, total, detail, retained, extra_annual_usd, extra_renewals_usd
):
    v, rates = o["delivery"]["vehicle"], o["rates"]["optimised"]
    plan, system = spec["plan"], spec["system"]
    n = o["fleet"]
    month = o["programme_bid"]["completion"]
    require(
        month % 12 == 0 and o["programme_bid"]["latest_month"] <= month,
        "Funded opening",
    )
    years = plan["years"] - int(month // 12)
    rate = system["discount_rate_real"]
    require(years > 0 and 0 <= rate < 1 and isfinite(extra_annual_usd), "LIFE inputs")
    discount = [(1 + rate) ** (-age) for age in range(years + 1)]
    # Early service is paid before the funded opening. Use undiscounted
    # interim operating costs at that opening. Reserve deposits are transfers.
    partial = _interim(o, spec)
    early = fsum(row["cost"] for row in partial) / 4
    annuity = fsum(discount[1:]) + early
    handback = plan["handback_share"] * discount[-1]
    bill = v["works"]["bill"]
    items = index(bill["items"], "item")
    service = spec["local-production"]["operation"]["fixed_upkeep"]
    fixed = detail["fixed_factory_m"]
    same(
        rates["upkeep"]["works_and_control"],
        service
        * (fixed + rates["build"]["depots_control"] + detail["recovery_excluded_m"]),
        "Factory upkeep",
    )
    renewals = rates["renewals"]
    tools = "retained factory equipment"
    same(
        bill["replace_m"],
        fsum(i["usd"] / M for i in items.values() if i["renew"]),
        tools,
    )
    car = v["prices"]["optimised"]["parts_usd"]["vehicles"]
    pack = (car["thermal_and_fire"] + car["traction_pack"]) / M
    reserve = car["emergency"] / M
    other = (fsum(car.values()) - car["spares"]) / M - pack - reserve
    events = {}
    for label, step, amount in (
        (tools, spec["industrial"]["replacement_years"], bill["replace_m"]),
        (
            "major fleet renewal",
            25,
            other * system["operation_rates"]["year_25_fleet_replacement_fraction"],
        ),
        (
            "traction storage and thermal protection",
            o["delivery"]["supply"]["traction_years"],
            pack,
        ),
        ("emergency supply", spec["energy"]["storage"]["emergency_years"], reserve),
    ):
        same(renewals[label]["age"], step, label + " cycle")
        same(renewals[label]["amount"], amount, label + " amount")
        ages = list(range(step, years + 1, step))
        events[label] = dict(
            ages=ages, each_m=amount, pv_m=amount * fsum(discount[t] for t in ages)
        )
    # Keep common traction, emergency and ex-pack renewals the same on both sides.
    matched = fsum(e["pv_m"] for k, e in events.items() if k != tools)
    all_in = total["installed_m"]
    local = (
        all_in * (1 + handback)
        + fixed * service * annuity
        + events[tools]["pv_m"]
        + matched
    )
    require(
        all(
            type(y) is int and 1 <= y <= years and isfinite(value)
            for y, value in extra_renewals_usd.items()
        ),
        "Import cost corrections by operating year",
    )
    adjustment = (
        n
        / M
        * (
            extra_annual_usd * annuity
            + fsum(value * discount[y] for y, value in extra_renewals_usd.items())
        )
    )
    # X is a landed, offloaded, sourcing-inclusive supplier price. The owner
    # still pays the project's design, testing, contingency and design premium.
    factor = budget(spec, 1.0)["installed_m"]
    equipment = budget(spec, 1.0, vehicles=1.0)
    vehicle_factor = equipment["installed_m"]
    # If the offer is split into the existing equipment basis, freight/duty
    # and UK vehicle premium, owner charges still attach to the original bases.
    supplied_factor = (
        1
        + equipment["duty_m"]
        + (
            spec["funding"]["package"]["vehicles"]
            * plan["uk_share"]
            * plan["uk_uplift"]
        )
    )
    outcomes = {}
    for case, shared in retained.items():
        if case in ("works_already_sunk", "all_setup_committed"):
            kept = purchase["works"]["installed_m"]
            if case == "all_setup_committed":
                kept += purchase["campaign"]["installed_m"]
            up, replace = fixed, events[tools]["pv_m"]
        else:
            require(
                all(
                    k in items and k not in RUN and not items[k]["already_in_order_usd"]
                    for k in shared
                ),
                "Check common site scope",
            )
            up = fsum(items[k]["usd"] / M for k in shared)
            kept = budget(spec, up)["installed_m"]
            replace = fsum(
                items[k]["usd"] / M for k in shared if items[k]["renew"]
            ) * fsum(discount[t] for t in events[tools]["ages"])
        constant = (
            kept * (1 + handback)
            + up * service * annuity
            + replace
            + matched
            + adjustment
        )
        unit = (local - constant) * M / (n * factor * (1 + handback))
        interim = ((fixed - up) * service - extra_annual_usd * n / M) * early
        outcomes[case] = dict(
            retained_capital_m=kept,
            retained_annual_m=up * service,
            retained_tool_replacement_pv_m=replace,
            common_and_retained_pv_m=constant,
            capex_only_delivered_usd=(all_in - kept) * M / (n * factor),
            delivered_unit_usd=unit,
            owner_installed_unit_usd=unit * factor,
            before_equipment_allowances_usd=unit * factor / vehicle_factor,
            equipment_with_freight_and_source_usd=unit
            * factor
            * supplied_factor
            / vehicle_factor,
            delivered_without_interim_usd=unit
            - interim * M / (n * factor * (1 + handback)),
        )
    return dict(
        years_from_close=plan["years"],
        operating_years=years,
        real_discount=rate,
        interim_quarters=partial,
        interim_upkeep_m=fixed * service * early,
        annual_upkeep_m=fixed * service,
        upkeep_pv_m=fixed * service * annuity,
        handback_m=all_in * plan["handback_share"],
        handback_pv_m=all_in * handback,
        renewals=events,
        common_train_renewal_pv_m=matched,
        local_scope_pv_m=local,
        landed_owner_factor=factor,
        base_vehicle_owner_factor=vehicle_factor,
        equipment_invoice_factor=supplied_factor,
        supplier_extra_pv_m=adjustment,
        price_change_per_extra_annual_dollar=-annuity / (factor * (1 + handback)),
        prices=outcomes,
    )


def compare(order, spec, *, extra_annual_usd=0.0, extra_renewals_usd=None):
    """Compare one ordered fleet and same-duty, offloaded six-car imports.

    Optional real cost differences are per ordered set, paid at operating
    year end, with the same prorated interim costs as the order. Positive
    values mean importing costs more to maintain. Nothing
    in this routine changes the purchase enquiry, financing or design inputs.
    """
    production = _production(order, spec)
    purchase, total, detail = _money(order, spec)
    retained = dict(
        local_proof_and_service=RETAIN,
        vendor_replaces_all=set(),
        works_already_sunk=set(),
        all_setup_committed=set(),
    )
    lifetime = _lifetime(
        order,
        spec,
        purchase,
        total,
        detail,
        retained,
        extra_annual_usd,
        {} if extra_renewals_usd is None else extra_renewals_usd,
    )
    burden = {}
    n = production["sets"]
    maximum = production["capacity_sets"]
    for label, count in (
        ("ordered", n),
        ("half_order", n // 2),
        ("full_capacity", maximum),
        ("half_capacity", maximum // 2),
    ):
        require(count > 0, "Half order needs at least one whole set")
        per_car = M / (6 * count)
        burden[label] = dict(
            sets=count,
            cars=count * 6,
            equipment_usd_car=detail["process_equipment_m"] * per_car,
            frame_and_assembly_tools_usd_car=(
                detail["frame_tools_m"] + detail["fitout_kit_m"]
            )
            * per_car,
            fixed_setup_usd_car=purchase["works"]["installed_m"] * per_car,
            with_campaign_usd_car=(
                purchase["works"]["installed_m"] + purchase["campaign"]["installed_m"]
            )
            * per_car,
        )
    return dict(
        codes=order["codes"][:],
        candidate=order["candidate"],
        order=order["reserve_id"],
        evaluation=order["reserve_evaluation"],
        production=production,
        factory=detail,
        workshop_id=order["delivery"]["vehicle"]["production_order"],
        vehicle_order_id=order["delivery"]["vehicle"]["configuration"],
        items=purchase,
        local_total=total,
        per_car=burden,
        installed_railway_m=order["rates"]["optimised"]["installed"],
        normalised_enquiry_m=order["rates"]["optimised"]["contract"],
        manufacture_direct_usd_car=purchase["manufacture"]["direct_m"]
        * M
        / order["cars"],
        manufacture_installed_usd_car=purchase["manufacture"]["installed_m"]
        * M
        / order["cars"],
        retained_items=sorted(RETAIN),
        life=lifetime,
    )


def train_lot(sets):
    from . import factory as f, installation as inst, reserve_system as rs

    v = rs.stock(sets, 1, rs.PREFERRED)
    frame = fsum(
        f.frames(lot["cars"])["price"][f.BASIS]["direct_local_labour_usd"]
        for lot in v["frame_orders"]
    )
    direct = f.article()[4]["direct_assembly_labour"]
    fit = v["direct_hours"] - v["frame_hours"]
    rate = direct["cases"][f.SHARED_RATE]["usd_per_car"] / direct["hours_per_car"]
    s = v["prices"][f.BASIS]["parts_usd"]["vehicles"]
    finish = fit * rate + s["trial_checks"]
    (handling,) = [
        x["usd"] for x in v["works"]["bill"]["items"] if x["item"] == "indirect"
    ]
    quantities = dict(
        train_frame=(v["frame_hours"], frame),
        train_finish=(fit + v["cars"] * f.V["final_test_hours"], finish),
        train_logistics=(v["works"]["site"]["support_hours"], handling),
    )
    hr = {}
    t = inst.TERMS
    scale = (
        t["guarantee"]
        * (1 + t["retention"] + t["unsocial_share"] * t["extra_shift_premium"])
        * (1 + t["site"] + t["employer"])
    )
    for key, (hours, inside) in quantities.items():
        people, wages = inst.crews(t["retention_work"][key][1])
        hr[key] = dict(
            hours=hours,
            inside_usd=inside,
            loaded_usd_h=wages * scale / (people * inst.SHIFT),
        )
    transfer = (
        t["car_lifts"] * inst.lc.MIX["lift_usd_each"][0]
        + t["car_trips"] * inst.gd.SHOP["civil-haul"]["usd"][0]
    )
    return dict(
        mode=rs.PREFERRED,
        vehicle=v,
        pay=hr,
        transfer_usd_car=transfer,
        capacity_frames=f.order(v["capacity_sets"], 1)["frame_orders"],
    )


def parallel_allowances(order, spec):
    """Display identifiable additional and credited field plant separately."""
    bid = order["programme_bid"]
    rows = index(bid["items"], "item")
    for k, row in rows.items():
        same(row["quantity"] * row["usd_each"] / M, row["identified_m"], k)
        same(
            row["additional_m"], 0 if row["inside_existing"] else row["identified_m"], k
        )
    extra = fsum(r["additional_m"] for r in rows.values())
    same(extra, order["rates"]["optimised"]["build"]["parallel_delivery"], "Site order")
    same(extra, bid["extra_m"], "Site add")
    same(budget(spec, extra)["installed_m"], bid["installed_addition_m"], "Site price")
    return dict(
        direct_m=extra,
        installed_m=bid["installed_addition_m"],
        already_in_civil_m=fsum(
            x["identified_m"] for x in rows.values() if x["inside_existing"]
        ),
        rows={k: x["additional_m"] for k, x in rows.items()},
    )


def _scope(a, b, spec):
    require(
        set(a["codes"]) == {"T03", "M09"} and set(b["codes"]) == {*a["codes"], "M15"},
        "Need the matched two- and three-line first orders",
    )
    A, B = a["delivery"], b["delivery"]
    require(
        A["sections"] == [s for s in B["sections"] if s["line"] in a["codes"]]
        and all(
            A["stock"][k] == B["stock"][k]
            and all(
                A["supply"][part][k] == B["supply"][part][k]
                for part in ("lines", "frequencies")
            )
            for k in a["codes"]
        ),
        "Changed shared line or duty",
    )
    left, right = (o["programme_bid"]["depot_access"] for o in (a, b))
    require(
        all("id" in site for obj in (left, right) for site in obj["sites"]),
        "Rebase dated depot links and roads before comparing",
    )
    c, d = (index(y["sites"], "id") for y in (left, right))
    require(
        c.keys() == d.keys()
        and left["contacts"].items() <= right["contacts"].items()
        and all(
            c[k][f] == d[k][f]
            for k in c
            for f in (
                "turnout_km",
                "latitude",
                "longitude",
                "length_m",
                "width_m",
                "road_way",
                "road_m",
            )
        )
        and all(
            c[k]["bays"] <= d[k]["bays"] and c[k]["assigned"] <= d[k]["assigned"]
            for k in c
        )
        and right["connection_points"] - left["connection_points"] == 6,
        "Mismatched depots, curves or treatment of crossovers",
    )
    x, y = (parallel_allowances(o, spec)["rows"] for o in (a, b))
    require(
        x.keys() == y.keys() and all(y[k] >= v for k, v in x.items()),
        "Unmatched site credits",
    )
    added = {k: y[k] - v for k, v in x.items() if y[k] != v}
    # These fronts are charged once inside the difference. Only the separate
    # per-order early stabling allowance cancels and may need reinstatement.
    policy = spec["commercial-delivery"]
    for key, rate in (
        ("Independent crane and haul fronts", "road_mobilisation_usd"),
        ("Site controls and lab", "site_office_usd"),
        ("Utility connections", "connections_usd"),
        ("Isolated route interfaces", "switch_over_usd"),
    ):
        same(added[key] * M, policy[rate], key)
    fence = "Early fenced stabling and connections"
    same(x[fence] * M, policy["early_depot_usd"], fence)
    same(y[fence], x[fence], fence)
    return added, budget(spec, x[fence])


def _repeat(start, final, lot, spec):
    """Isolate paid new output. Leave the lot's illustrative depot and factory out."""
    a, b = (o["delivery"]["vehicle"] for o in (start, final))
    v = lot["vehicle"]
    t, site = v["works"]["plan"], v["works"]["site"]
    require(
        lot["mode"] == start["provision"]
        and v["fleet"] == b["fleet"] - a["fleet"]
        and v["cars"] == b["cars"] - a["cars"] == v["fleet"] * 6
        and all(
            a[k] == b[k] == v[k]
            for k in (
                "article",
                "frame_revision",
                "production_years",
                "gross_car_kg",
                "stock_car_kg",
            )
        )
        and v["components"]
        == {k: q - a["components"][k] for k, q in b["components"].items()},
        "Mismatched repeat order",
    )
    # Necessary resource checks only. No other order may occupy this capacity.
    require(
        t["passes_queue"]
        and t["assembly_bays"] == v["assembly_bays"] <= a["assembly_bays"]
        and site["power_after_loss"]
        and site["delay_fits"]
        and t["order_day"] == t["set_days"][v["fleet"] - 1]
        and t["final_day"] + spec["industrial"]["days_handover"] <= t["days"]
        and t["production_order"] == v["production_order"]
        and t == v["throughput_trial"]
        and sum(x["cars"] for x in lot["capacity_frames"]) == 6 * t["capacity_sets"]
        and all(q <= a["fitout_lanes"][k] for k, q in t["fitout_lanes"].items())
        and all(
            site[k] <= a["works"]["site"][k]
            for k in (
                "floor_m2",
                "body_jigs",
                "bogie_jigs",
                "crane_cells",
                "pack_docks",
                "carriers",
                "required_firm_kw",
                "storage_sets",
                "roster",
                "suppliers_coat",
                "suppliers_cnc",
            )
        ),
        "Detached lot does not screen within retained works",
    )
    costs = [x["prices"]["optimised"]["parts_usd"]["vehicles"] for x in (a, b, v)]
    old, new, quotes = costs
    require(old.keys() == new.keys() == quotes.keys(), "Vehicle basis")
    mix = {k: quotes[k] - (new[k] - old[k]) for k in quotes}
    for k, x in mix.items():
        if k not in ("assembly", "frame_work"):
            same(x, 0, "Different bought scope " + k)
    rows = index(v["works"]["bill"]["items"], "item")
    h = lot["pay"]
    require(set(h) == {"train_frame", "train_finish", "train_logistics"}, "Crew scope")
    jobs = index(start["delivery"]["installation"]["jobs"], "job")
    same(
        lot["transfer_usd_car"] * a["cars"] / M,
        jobs["cars"]["local_operated_plant_m"],
        "Local transfer",
    )
    same(h["train_logistics"]["inside_usd"], rows["indirect"]["usd"], "Handling")
    same(h["train_frame"]["hours"], v["frame_hours"], "Frame labour")
    same(
        h["train_finish"]["hours"] + v["frame_hours"],
        v["direct_hours"]
        + spec["local-production"]["vehicle"]["final_test_hours"] * v["cars"],
        "Finish labour",
    )
    same(h["train_logistics"]["hours"], site["support_hours"], "Indirect labour")
    top = {}
    for k, x in h.items():
        same(x["loaded_usd_h"] * jobs[k]["quantity"] / M, jobs[k]["loaded_m"], k)
        top[k] = max(0, x["hours"] * x["loaded_usd_h"] - x["inside_usd"]) / M
    same(
        rows["production_power"]["quantity"],
        spec["industrial"]["kwh_per_car"] * v["cars"]
        + spec["industrial"]["kwh_m2_year"] * site["floor_m2"] * v["production_years"],
        "Lot energy",
    )
    same(
        rows["run_in"]["usd"],
        len(lot["capacity_frames"]) * spec["industrial"]["extra"]["run_in"][0],
        "Run-in lots",
    )
    same(rows["standby"]["usd"], t["hire_reserve_usd"], "Reserve hire")
    price = rows["production_power"]["usd_each"]
    for source in (a, b):
        same(
            index(source["works"]["bill"]["items"], "item")["production_power"][
                "usd_each"
            ],
            price,
            "Electricity price",
        )
    movement = v["cars"] * lot["transfer_usd_car"] / M
    energy = spec["industrial"]["kwh_per_car"] * v["cars"] * price / M
    stock = fsum(quotes.values()) / M
    direct = (
        stock + fsum(top.values()) + movement + energy + rows["indirect"]["usd"] / M
    )
    return dict(
        sets=v["fleet"],
        cars=v["cars"],
        target_sets=t["capacity_sets"],
        bays=t["assembly_bays"],
        ordered_day=t["order_day"],
        full_day=t["final_day"],
        release_id=v["configuration"],
        stock_m=stock,
        spares_within_stock_m=quotes["spares"] / M,
        changed_frame_usd=mix["frame_work"],
        changed_assembly_usd=mix["assembly"],
        net_pay_m=top,
        transfer_m=movement,
        energy_m=energy,
        support_m=rows["indirect"]["usd"] / M,
        run_in_m=rows["run_in"]["usd"] / M,
        standby_m=rows["standby"]["usd"] / M,
        light_m_per_m2=price
        * spec["industrial"]["kwh_m2_year"]
        * v["production_years"]
        / M,
        output=budget(spec, direct, vehicles=stock),
    )


def return_to_m15(before, after, lot, spec):
    """Reconcile an immediate enlargement and a separately mobilised M15.

    Pass current like-priced orders and a detached fleet lot from train_lot.
    Full-floor lighting uses the normal production window. No second first-off
    article, depot campus, fleet-wide standby, test strip or launcher is bought.
    """
    a, b = (compare(order, spec) for order in (before, after))
    field, fence = _scope(before, after, spec)
    batch = _repeat(before, after, lot, spec)
    delta = b["installed_railway_m"] - a["installed_railway_m"]
    x, y = (o["rates"]["optimised"] for o in (before, after))
    bridge = {k: y["build"][k] - p for k, p in x["build"].items()}
    same(fsum(bridge.values()), delta, "Total change")
    same(fsum(field.values()), bridge["parallel_delivery"], "Field changes")
    change = {
        k: b["items"][k]["installed_m"] - v["installed_m"]
        for k, v in a["items"].items()
    }
    remainder = delta - fsum(change.values())
    current_output = fsum(
        change[k] for k in ("manufacture", "initial_spares", "transfer")
    )
    new_output = batch["output"]["installed_m"]
    # Identical assets can move between tooling (duty + package) and local
    # completion. Keep the pricing bridge, distinguish it from new purchases.
    old, new = (
        index(o["delivery"]["vehicle"]["works"]["bill"]["items"], "item")
        for o in (before, after)
    )
    require(
        old.keys() == new.keys() and all(old[k]["unit"] == new[k]["unit"] for k in old),
        "Reconcile shop inventory",
    )
    hardware = {
        k: (new[k]["usd"] - v["usd"]) / M for k, v in old.items() if k not in RUN
    }
    require(min(hardware.values()) >= 0, "No resale credits")
    rigging = b["factory"]["machine_install_m"] - a["factory"]["machine_install_m"]
    # Hold purchased trains constant when pricing extra bays. Ready minus
    # Two isolates the local completion and rigging cost. The 135-set
    # tooling credit affects sourcing separately in the joint-order ledger.
    kit = budget(spec, fsum(hardware.values()) + rigging)
    allocation = change["works"] - kit["installed_m"]
    require(allocation >= -1e-8 and rigging >= 0, "Unmatched fixed cost")
    # A separately retained civil asset can only displace its matching
    # additional row after inspection and relocation. Grant no credit here.
    check_for_reuse = {
        k: field[k]
        for k in (
            "Additional yard forms",
            "Extra casting plant",
            "Parallel track equipment",
            "Station access and tooling",
            "Site vehicles",
        )
    }
    annual_fixed = b["life"]["annual_upkeep_m"] - a["life"]["annual_upkeep_m"]
    cases = {}
    for label, shop, expansion in (
        ("retain", a, 0.0),
        ("match_larger", b, kit["installed_m"]),
    ):
        floor = shop["production"]["floor_m2"]
        light = floor * batch["light_m_per_m2"]
        campaign = budget(spec, light + batch["run_in_m"] + batch["standby_m"])
        added = (
            new_output - current_output + campaign["installed_m"] - change["campaign"]
        )
        subtotal = remainder + new_output + campaign["installed_m"] + expansion
        same(
            subtotal,
            delta - change["works"] + expansion + added,
            "Extension reconciliation",
        )
        final_scope = (
            label == "match_larger" or not any(hardware.values()) and not rigging
        )
        normalised = (
            subtotal + fence["installed_m"] + allocation if final_scope else None
        )
        recurring = y["opex"] - x["opex"] - (annual_fixed if label == "retain" else 0.0)
        cases[label] = dict(
            bays=shop["production"]["physical_bays"],
            lighting_m=light,
            annual_rail_change_m=recurring,
            full_plot_growth_m2=shop["production"]["plot_m2"]
            - a["production"]["plot_m2"],
            campaign=campaign,
            setup_purchase_m=expansion,
            extra_batch_vs_common_m=added,
            using_existing_stabling_m=subtotal,
            with_new_early_stabling_m=subtotal + fence["installed_m"],
            with_normalised_reallocation_m=normalised,
            combined_with_first_m=a["installed_railway_m"]
            + subtotal
            + fence["installed_m"],
        )
    # If fixed works remain open on both sides, common maintenance,
    # replacements and proportional handback cancel for this marginal lot.
    import_later = (
        (new_output + cases["retain"]["campaign"]["installed_m"])
        * M
        / (batch["sets"] * a["life"]["landed_owner_factor"])
    )
    return dict(
        from_order=a["order"],
        to_order=b["order"],
        km=after["km"] - before["km"],
        added_sites=after["sites"] - before["sites"],
        added_platforms=after["programme_bid"]["platforms"]
        - before["programme_bid"]["platforms"],
        additional_working=b["production"]["working"] - a["production"]["working"],
        immediate_difference_m=delta,
        annual_rail_difference_m=y["opex"] - x["opex"],
        ledger_change_m=bridge,
        local_change_m=change,
        nonfactory_nonfleet_m=remainder,
        repeat_lot_import_threshold_usd=import_later,
        field_plant_to_inspect_m=check_for_reuse,
        field_plant_within_remainder=budget(spec, fsum(check_for_reuse.values())),
        field_change_direct_m=field,
        field_within_remainder=budget(spec, fsum(field.values())),
        additional_early_stabling=fence,
        fixed_direct_m={k: v for k, v in hardware.items() if v},
        rigging_change_m=rigging,
        new_works=kit,
        reallocation_only_m=allocation,
        common_order_output_m=current_output,
        output_difference_m=new_output - current_output,
        separate_lot=batch,
        cases=cases,
    )


def policy():
    from . import factory, funding, raises, industrial, parallel

    return {
        "plan": raises.P,
        "mandate": raises.REQUEST,
        "local-production": factory.LOCAL,
        "system": factory.SYSTEM,
        "energy": factory.ENERGY,
        "industrial": industrial.T,
        "commercial-delivery": parallel.T,
        "funding": funding.ASSUMPTIONS,
    }


def account(orders):
    """Remove the same train scope from each installed price, once per alternative."""
    spec = policy()
    offers = {k: compare(o, spec) for k, o in orders.items()}
    two, fast, three = [orders[k] for k in ("TwoLines", "Ready", "ThreeLines")]
    first = offers["Ready"]
    small = offers["TwoLines"]
    change = {
        k: first["items"][k]["installed_m"] - x["installed_m"]
        for k, x in small["items"].items()
    }
    same(
        fsum(change.values()),
        first["installed_railway_m"] - small["installed_railway_m"],
        "Larger works increment",
    )
    lot = train_lot(three["fleet"] - fast["fleet"])
    extension = return_to_m15(fast, three, lot, spec)
    expand = return_to_m15(two, three, lot, spec)
    upgraded = expand["cases"]["match_larger"]
    same(
        upgraded["setup_purchase_m"], change["works"], "Upgrade at constant train count"
    )
    same(
        expand["reallocation_only_m"],
        extension["reallocation_only_m"],
        "Tooling on the joint order",
    )
    same(
        upgraded["with_new_early_stabling_m"]
        - extension["cases"]["retain"]["with_new_early_stabling_m"],
        change["works"],
        "Price the extension once",
    )
    return dict(
        contracts=offers,
        larger_factory_m=change,
        return_m15=extension,
        upgrade_m15=expand,
        quotes_received=False,
        approval=False,
    )
