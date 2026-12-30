"""Commercial release, contractor scope and engineering limits on the Iraq study."""

from math import fsum, ceil
from . import factory, industrial, installation, reserve_system as rs
from .book import Book, INK, SEA, MIST, GOLD, WHITE, SLATE, money, price, num
from .stage_chapter import (
    BLUE,
    RUST,
    bar,
    pct,
    contrast,
    factory_page,
    timeline,
    wages_page,
)

URL = "cities/Iraq/Baghdad-stages/"
COUNT = 8


def load(review):
    a = review["pair"][0]
    return (
        a,
        a["delivery"]["vehicle"]["works"],
        review["tables"],
        review["cases"]["Order1"][rs.PREFERRED],
    )


def lifetime(b, review):
    plan = review["alone"]
    cash = plan["annual"]
    b.p(
        "The concession runs from financial close. Use these milestones to check what remains for shareholders after train operations, equipment replacement and loans.",
        11.6,
    )
    keys = ("receipts", "operating", "provision", "service", "paid_out")
    b.table(
        ["Year", "Fares", "Running", "Renewal¹", "Debt due", "Dividends"],
        [
            [str(q["year"]), *[money(q[k]) for k in keys]]
            for q in cash
            if q["year"] in (4, 5, 6, 7, 8, 9, 10, 15, 19, 20, 24, 25, 30, 35)
        ],
        [48, 95, 92, 89, 86, 99],
        19,
        9.8,
    )
    b.p(
        "¹ Nominal US dollars in millions. The renewal column shows deposits set aside each year. Withdrawals pay for actual replacements, so the same bill is never deducted twice. Dividends cover all shareholders.",
        10.7,
    )
    initial = next(q for q in cash if q["renewal_bill"] > 0)
    b.h("Renewal and handback")
    b.p(
        f"The first replacement bill is {money(initial['renewal_bill'])} in year {initial['year']}. Keep reserves available even when loans fall away. Agree the asset condition at handback and who pays if equipment wears out sooner.",
        10.9,
    )
    b.p(
        f"The export loan is scheduled to finish in year {max(q['year'] for q in cash if q['buyer_principal']>0)}. The local loan ends in year {max(q['year'] for q in cash if q['bank_principal']>0)}. The final dividend includes released reserves. There is no assumed sale of the railway.",
        10.9,
    )
    b.link("All receipts and payments by year", URL + "annual.csv")
    b.link("Founder’s quarterly cash flow", URL + "quarterly.csv")


def access_page(b, review):
    a = review["pair"][0]
    p = a["programme_bid"]
    access = p["depot_access"]
    leads = access["sites"]
    b.p(
        "Three outer depots would serve four lines. Each through route needs its own ground-level lead. M09 would share two of the depots using separate connecting curves. A passenger interchange alone cannot transfer a train.",
        11.4,
    )
    top = b.y
    b.box(43, top, 509, 143, MIST)
    for x, title in [(54, "YARD"), (157, "THROUGH SERVICE"), (325, "ADDITIONAL DUTY")]:
        b.txt(x, top + 17, title, 9, INK, True)
    for j, s in enumerate(leads):
        y = top + 27 + 36 * j
        group = [x for x in access["movements"] if x["depot"] == s["id"]]
        (home,) = [x for x in group if not x["station"]]
        b.box(55, y, 81, 26, INK)
        b.txt(64, y + 17, f"{s['id']}   {s['assigned']} trains", 10, WHITE, True)
        b.box(136, y + 12, 20, 3, BLUE)
        b.box(156, y, 149, 26, BLUE)
        b.txt(
            166,
            y + 17,
            f"{home['line']}    {home['assigned']} incl. spares",
            10.6,
            WHITE,
            True,
        )
        path = next((x for x in group if x["station"]), None)
        if path:
            where = access["contacts"][path["station"]]
            b.box(305, y + 12, 20, 3, SEA)
            b.box(325, y, 217, 26, SEA)
            b.txt(
                335,
                y + 17,
                f"M09    {path['assigned']} via curve at km {where['trunk_km']:.2f}",
                10.6,
                WHITE,
                True,
            )
        else:
            b.txt(335, y + 17, "Dedicated to T02", 10.5, SLATE, True)
    b.y += 151
    b.p(
        "Proposed fleet allocation. Distances refer to the through line serving each yard. Neither the track layout nor permission to use these sites is established.",
        10.3,
    )
    b.table(
        ["Lead", "Turnout", "Plot centre to inspect", "Plot size", "Bays", "Road"],
        [
            [
                x["id"] + "   " + x["trunk"],
                f"km {x['turnout_km']:.2f}",
                f"{x['latitude']:.4f}° N, {x['longitude']:.4f}° E",
                f"{x['length_m']} × {x['width_m']} m",
                str(x["bays"]),
                f"{x['road_m']} m",
            ]
            for x in leads
        ],
        [65, 68, 175, 94, 49, 58],
        21,
        10.3,
    )
    b.p(
        f"Allow {money(access['direct_m'])} for {access['approach_m']/1000:.1f} km of leads and curves with {access['connection_points']} turnouts including {access['crossovers']} crossovers and signalling, plus {money(access['road_cost_m'])} for roads before project allowances. Seek {access['enquiry_m2']/10000:.2f} ha including plot margins and access. Check title, occupation, water and soil.",
        10.9,
    )
    b.h("Getting trains into position each morning")
    b.p(
        f"One return trip per working train adds {num(access['empty_km_year'])} empty train-km a year. Start half the through trains from each end and run 21 each way on M09. Allow for the run along T01 or T03 to reach M09. Budget {money(a['rates']['optimised']['upkeep']['depot_movements'])} a year for power, running costs and upkeep.",
        10.8,
    )
    b.call(
        "Time the departures, returns, charging and rescue movements. Prove each depot can clear its trains before the first fare and receive them after the last service."
    )
    b.link("Access assumptions and route dates", URL + "README.md")


def site_page(b, review):
    a, works, data, r = load(review)
    p = a["programme_bid"]
    b.p(
        "Prove the production route in the pilot works. Open the construction fronts together. Track, electrical and signalling teams enter each protected section as soon as its foundations, supports and deck are released.",
        11.1,
    )
    b.h("From the factory to a clear street")
    b.table(
        ["Identify the handover", "Who is responsible"],
        [
            ["Survey foundations, utilities and traffic", "City and civil contractor"],
            ["Cast beams, cure and inspect each batch", "Precast yard"],
            ["Move the load and close the lifting area", "Transport and lifting team"],
            ["Release the finished deck for track", "Independent site inspector"],
        ],
        [302, 207],
        24,
        10.5,
    )
    b.h("Construction resources included")
    b.table(
        ["Equipment or space", "Phase 1"],
        [
            [name, fmt(p[key])]
            for name, key, fmt in (
                ("Independent road work fronts", "fronts", num),
                ("Casting yards", "yards", num),
                ("Casting moulds and beds", "forms", num),
                ("Released storage slots", "slots", num),
                ("Yard land in hectares", "land_m2", lambda v: f"{v/1e4:.2f}"),
                (
                    "Cost of parallel construction after allowances",
                    "installed_addition_m",
                    money,
                ),
            )
        ],
        [359, 150],
        22.8,
        10.5,
    )
    b.p(
        f"Each yard needs up to {p['peak_m3_h']:.1f} m³/h on the long-girder test. Ask for 60 m³/h nameplate and verify {p['available_m3_h']:.0f} m³/h sustained. Confirm steel cages, curing, dispatch, protected slots and late shifts before committing.",
        10.7,
    )
    b.p(
        f"Secure {p['plant_kw']/1000:.1f} MW for the first yards independently of the train works. Recheck the entire programme if a terminal yard or supply route is unavailable.",
        10.4,
    )
    b.link("Every work front and unresolved bay count", URL + "crews.csv")


def plant_page(b, review):
    a, works, data, r = load(review)
    s = works["site"]
    p = works["plan"]
    v = works["bill"]
    b.p(
        f"Check whether the factory can deliver on time with equipment unavailable. The order separates installation, frame handover, assembly, car inspection and full-train checks.",
        11.5,
    )
    b.table(
        ["Resource", "Original¹", "Now", "Outage", "Busy²"],
        [
            [
                x["resource"].removeprefix("vehicle-").replace("-", " ").title(),
                x["initial"],
                x["ordered"],
                x["unavailable"],
                pct(x["utilisation"]),
            ]
            for x in p["lanes"]
        ],
        [183, 88, 73, 81, 84],
        18.3,
        9.5,
    )
    b.p(
        "¹ Original equipment at the higher production target before testing the schedule. ² Occupancy of the lanes still working. The step from daily hours to a reliable production line needs a pilot shift, attendance records and a rework log.",
        10.1,
    )
    b.p(
        f"Order {s['body_jigs']} body and {s['bogie_jigs']} bogie jigs. Reserve {s['crane_cells']} frame crane lanes separately from HVAC rigging. Seek {s['suppliers_cnc']} machining and {s['suppliers_coat']} coating lanes. Hired shifts are paid on actual cars. Secure a second integration road and calibrated test rigs before release.",
        10.6,
    )
    b.call(
        f"At peak, cover {num(s['direct_shifts_day'])} direct and {num(s['support_shifts_day'])} support shifts daily. Plan on {num(s['roster'])} roster positions across the two shifts. The work order allows {num(s['support_hours'])} hours of dedicated support."
    )
    bid = a["programme_bid"]
    b.p(
        f"Reserve the proving strip for one train at a time. The queue reaches {bid['max_dispatch']} trains for {s['storage_sets']} spaces. Complete protected stabling by month {bid['stabling_ready']:g} for {bid['stabled_before_workshop']} deliveries before the full depot opens.",
        10,
    )
    b.link("Production occupancy by tool and trade", URL + "factory-lanes.csv")


def plant_costs(b, review):
    a, works, data, r = load(review)
    p, z, v = works["plan"], works["site"], works["bill"]
    from .delivery import SOURCES

    groups = dict(
        Building="building",
        Site="access perimeter",
        Equipment="frame_tools assembly_kit article standby",
        Services="air protection high_voltage emergency",
        Handling="handler forklift racks routes",
        Quality="battery qa repairs welfare run_in",
        Tracks="trial_track trial_checks dispatch points roads",
        Production="production_power indirect",
    )
    labels = [
        "Enclosed works",
        "Access and perimeter",
        "Tools and first article",
        "Special services and power",
        "Handling, racks and runways",
        "Battery, inspection and training",
        "Test, shunting and dispatch",
        "Power and logistics labour",
    ]
    parts = {x["item"]: x for x in v["items"]}
    values = [
        fsum(parts[k]["usd"] for k in detail.split()) / 1e6
        for detail in groups.values()
    ]
    if abs(fsum(values) - v["direct_m"]) > 1e-6:
        raise ValueError("Factory order did not reconcile")
    b.kpis(
        (money(v["direct_m"]), "Direct plant and setup"),
        (price(v["building_rate"]), "Building / m²"),
        (money(v["add_m"]), "Above original bill"),
    )
    bar(
        b,
        [
            (label, x, SEA if j % 2 else BLUE)
            for j, (label, x) in enumerate(zip(labels, values, strict=True))
        ],
        23,
    )
    b.p(
        f"Credit {money(v['original_m'])} already in the manufacturing order. This works budget excludes rescue vehicles, depot workshops, the separately funded pay supplement and wider project allowances. Check supplier scope before increasing it.",
        10.6,
    )
    b.p(
        "Index the 2025 permit and 2024 completed-building figures at 3% a year and take the higher estimate. Ask for a fixed-price hall with the actual slab, foundations, load paths, air, cooling, exits and fire arrangements. Industrial process equipment is separately identified.",
        10.6,
    )
    b.p(
        "Comparing scale only, Alstom reports 62 six-car trains a year on a 53,000 m² South African site. Site and floor areas differ. Verify the Iraqi ramp and schedule before using any published peak as sustained output.",
        10.2,
    )
    b.link(
        "Iraqi statistics   /   Completed private buildings, Table 8",
        SOURCES["completed"],
    )
    b.link(
        "Alstom   /   Dunnottar production context",
        industrial.T["references"]["dunnottar"],
    )
    b.link("Request prices on a matched equipment schedule", URL + "plant-order.csv")


def invoice_page(b, review):
    a, works, data, r = load(review)
    f = a["delivery"]["installation"]
    rows = {x["job"]: x for x in f["jobs"]}
    b.p(
        "Each supplier must say who unloads the delivery, places the equipment, fixes it, makes the final connections and signs the handover. Retain the allowance until a matched quotation covers the same work.",
        11.4,
    )
    lines = []
    for label, keys in (
        ("Piers, form, fix and pour", "pier supports"),
        ("Casting and placing spans", "casting road launcher"),
        ("Surface sections and rails", "ground route_track depot_track"),
        ("General station trades", "station"),
        ("Lifts and doors", "lifts doors"),
        ("Electrical distribution", "panels cabling grid"),
        ("Dispatch and control", "dispatch control"),
        ("Charging interfaces", "chargers couplers"),
        ("Stationary batteries and solar", "storage solar"),
        ("Train works", "train_frame train_finish train_logistics"),
        ("Machines and workshop fit", "machines depot"),
        ("Car handover and transfer", "cars"),
    ):
        selected = [rows.pop(k) for k in keys.split()]
        total = lambda k: fsum(x[k] for x in selected)
        lines.append(
            [
                label,
                num(total("person_hours")),
                money(total("loaded_m")),
                money(total("inside_rate_m")),
                money(total("extra_m")),
            ]
        )
    if rows:
        raise ValueError("Omitted wages")
    b.table(
        ["Work", "Hours", "Loaded", "Credit", "Add¹"],
        lines,
        [172, 88, 85, 79, 85],
        21,
        9.3,
    )
    b.p(
        f"¹ Add the net difference, plus {money(f['transport_m'])} for two lifts and one local haul per finished car in the last row. Solar installation and general station work are already in installed rates. Only the premium is added for those trades.",
        10.2,
    )
    c = installation.supports()
    b.p(
        f"The {price(c['field_usd'])} support allowance leaves {price(c['left_usd'])} after steel fixing, formwork and batch delivery at the comparison rates. Credit the balance against the survey, excavation, placement and reinstatement team. Do not reuse the old 11-hour schedule.",
        10.5,
    )
    b.p(
        "Obtain a bill for special crossings, unknown ground, large lifts and diversions. These planning hours do not count everyone in an overseas supplier or subcontractor workforce.",
        10.3,
    )
    b.link(
        "Follow every labour credit by trade, quantity and shift",
        URL + "installation.csv",
    )


def sunshine(b, review):
    a, works, data, r = load(review)
    p = a["programme_bid"]
    extra = p["depot_access"]["grid_gwh"]
    ratio = r["load_gwh"] / (r["load_gwh"] + extra)
    b.p(
        f"Allow {r['load_gwh']:.1f} GWh a year for passenger trains and fixed sites, plus {extra:.1f} GWh for empty movements. Buying all additional electricity from the grid gives a solar share of {r['normal_share']*ratio:.1%}, falling to {r['degraded_share']*ratio:.1%} with 25% lower yield.",
        11.6,
    )
    b.h("How an average day uses the panels")
    z = data["hourly"]
    load_hour = [fsum(x["load_kwh"] for x in z[h::24]) / 365000 for h in range(24)]
    generation = [fsum(x["pv_kwh"] for x in z[h::24]) / 365000 for h in range(24)]
    b.box(43, b.y, 509, 134, WHITE)
    b.txt(
        54,
        b.y + 16,
        "MW    /    TEAL  RAILWAY LOAD      GOLD  SOLAR OUTPUT",
        9,
        INK,
        True,
    )
    peak = max(*load_hour, *generation)
    for hour, (rail, sun) in enumerate(zip(load_hour, generation, strict=True)):
        x = 55 + 20.2 * hour
        for j, v, c in ((0, rail, SEA), (1, sun, GOLD)):
            h = v / peak * 79
            b.box(x + j * 8, b.y + 108 - h, 7, h, c)
        if hour % 3 == 0:
            b.txt(x, b.y + 123, f"{hour:02}", 9, SLATE)
    b.txt(540, b.y + 16, f"Maximum {peak:.0f} MW", 9, SLATE, True, True)
    b.y += 147
    b.p(
        "The chart shows the passenger timetable and fixed sites. Empty trains still need an hourly path, a charger assignment and agreement with the grid operator on peak power.",
        10.65,
    )
    b.h("Rotate batteries across the fleet")
    b.table(
        ["Line", "In service", "Rotate at least", "Available", "Cycles¹"],
        [
            [
                x["line"],
                num(x["working"]),
                num(x["required_in_rotation"]),
                num(x["assigned"]),
                num(x["rotated_cycles"]),
            ]
            for x in p["battery_rotation"]
        ],
        [78, 98, 136, 95, 102],
        22.5,
        10.4,
    )
    rot = p["battery_rotation"][0]
    b.p(
        f"¹ Equivalent cycles per train if duty is shared by all assigned trains up to month {rot['first_renewal_month']}. This estimate uses loaded consumption for empty travel. Confirm a life of {num(rot['cycle_limit'])} cycles in local heat and dust.",
        10.8,
    )
    b.call(
        "A spare train needs to enter regular use to share wear. Prove that the rotation leaves enough working sets during faults and scheduled maintenance."
    )
    b.link("Battery rotations", URL + "rotation.csv")
    b.link("Hourly power balance", URL + "hourly.csv")


def tag(x):
    return f"{x:,.1f}"


def continuity(b, review):
    a, works, data, r = load(review)
    standby = {
        x["configuration"]: x for x in data["standby"] if x["network"] == "Order1"
    }
    trial = standby[rs.PREFERRED]
    b.p(
        "Keep power for train movements, protection and safe evacuation first. An annual solar percentage says little about the electricity available at the start of an unplanned outage.",
        12,
    )
    b.kpis(
        (f"{num(r['covered'])}", "Outages covered"),
        (num(r["trials"]), "Two-hour windows"),
        (f"{r['covered']/r['trials']:.1%}", "Share covered"),
    )
    b.table(
        ["At the start of a two-hour outage", "Phase 1"],
        [
            ["Stationary batteries", f"{r['stationary_mwh']:.1f} MWh"],
            ["Converter capacity", f"{r['converter_mw']:.1f} MW"],
            ["Worst energy shortfall", f"{r['worst_shortfall_mwh']:.1f} MWh"],
            ["Spare charging modules", num(r["spare_modules"])],
        ],
        [371, 138],
        22.5,
        10.5,
    )
    b.p(
        f"Each of the {num(r['trials'])} two-hour windows combines 48°C, heavy trains, 25% lower solar yield, 10% unavailable storage, a lost charging module and {r['delayed_sets']} unavailable sets. Passenger loads rise 20%. The frequency of these conditions is unknown.",
        10.7,
    )
    b.call(
        f"A pre-charged reserve for the toughest two hours requires about {trial['required_nameplate_mwh']:.1f} MWh and {trial['required_converter_mw']:.1f} MW. The budget falls short. A routine reserve cuts solar coverage for the passenger timetable and sites from {r['normal_share']:.1%} to {trial['routine_reserve_share']:.1%}. Agree a safe reduced service."
    )
    b.h("Use surplus only after the railway")
    items = data["secondary"]
    b.p(
        "Offer interruptible capacity in this sequence. "
        + ", ".join(
            f"{v['use'].replace('_',' ')} ({v['delivered_gwh']:.1f} GWh)" for v in items
        )
        + ".",
        10.6,
    )
    b.p(
        "These are example calls on residual electricity after normal operation. Credit zero sales. A protected reserve changes dispatch and can reduce these volumes. Verify grid permission, isolation and metering.",
        10.4,
    )
    b.link("Check the protected reserve across all proposals", URL + "standby.csv")


def vehicles(b, review):
    a, works, data, r = load(review)
    rows = data["battery-service"]
    b.p(
        "The Iraqi train uses powered bogies, 300 kW per axle, onboard batteries and station charging. Equipment for a longer stop or a heavier train affects the timetable, fleet and concrete.",
        11.6,
    )
    b.table(
        ["Phase 1 stop pattern", "Pack¹", "Extra kg²", "Margin³", "Sets", "Add (4)"],
        [
            [
                x["timetable"].title(),
                x["per_car_kwh"],
                x["extra_hvac_kg_car"],
                f"{x['minimum_margin_kwh']:.2f}",
                x["fleet"],
                money(x["installed_increment_m"]),
            ]
            for x in rows
        ],
        [143, 62, 85, 76, 57, 86],
        21,
        9.7,
    )
    b.p(
        "¹ Traction kWh per car. Use 96 kWh emergency supply per train in the first two rows and 150 kWh thereafter. ² Cooling mass per car tested above the current allowance. ³ Lowest charging margin in kWh.  (4) Priced battery, fleet and service increments only.",
        10.2,
    )
    b.h("Where the train needs more time")
    b.p(
        "The heavier options can miss a charge on the present stop pattern. Try 42 seconds on M09 and T01 and 45 on T02 and T03. Allow a second lost at the interface. This timetable needs three extra trains. Loss of regenerative braking remains unresolved.",
        10.8,
    )
    line = data["mechanical"][-1]
    b.p(
        f"At the heaviest trial, mass increases by {line['mass_change_kg']/1000:.2f} t per train. The maximum estimated axle is {line['max_axle_t']:.2f} t. A 72 km/h stopping test on a 2% descent gives {line['stop_m']:.1f} m. Check brake force, wheel adhesion, heat, axle distribution and recovery before any change.",
        10.8,
    )
    b.link(
        "Follow every line through the heavier train and charging tests",
        URL + "battery-lines.csv",
    )


def heat(b, review):
    a, works, data, r = load(review)
    samples = [
        x
        for x in data["cooling"]
        if x["network"] == "Order1" and x["weather"] == "design"
    ]
    b.kpis(
        (f"{samples[0]['ambient_c']:.0f}°C", "Outside air"),
        (f"{samples[0]['dwell_s']} seconds", "Door-open trial"),
        (f"{samples[0]['available_kw']:.0f} kW", "Current cooling available"),
    )
    b.p(
        "Compare delivered cooling at the test temperature with heat entering the cars. The humidity assumption materially changes the answer. Electrical input and heat removed are different quantities.",
        11.5,
    )
    b.table(
        ["Humidity", "Unit kW", "Need kW", "Margin", "One out", "Local¹"],
        [
            [
                f"{x['relative_humidity_pct']}%",
                x["rated_kw_thermal_per_unit"],
                *[
                    tag(x[k])
                    for k in (
                        "required_kw",
                        "normal_margin_kw",
                        "one_out_kw",
                        "failed_car_margin_kw",
                    )
                ],
            ]
            for x in samples
        ],
        [98, 82, 90, 79, 82, 78],
        23,
        10,
    )
    b.p(
        "¹ Remaining thermal margin in the car with one failed unit. A train-wide surplus cannot cool that car without an air path between cars. Test one compartment at a time, confirm electrical consumption and allow a safe degraded service.",
        10.7,
    )
    b.call(
        "Two 24 kW modules per car cannot cool the occupied train at the hottest stop. Obtain installed offers for the 45 and 50 kW alternatives. Verify mass, roof reactions, condensate, battery draw and evacuation. Release no fleet order on the present evidence."
    )
    b.p(
        "The cost account includes air conditioning. It does not establish the final equipment choice or cover every possible redesign. Require a witnessed full train test with solar load, passenger heat, door cycles and dusty filters.",
        10.6,
    )
    b.link("Review all 276 heat cases, including longer stops", URL + "cooling.csv")


def pages(b, review):
    """Only the supporting comparisons. The operating decision is in the brief."""
    start = b.n
    for heading, fn in (
        ("Cash over the concession", lifetime),
        ("How trains would reach the depots", access_page),
        ("Releasing the civil works", site_page),
        ("Can the factory deliver on time?", plant_page),
        ("How the train factory is priced", plant_costs),
        ("Who delivers and installs each item?", invoice_page),
        ("Solar generation and the grid", sunshine),
        ("Heavier batteries and longer stops", vehicles),
    ):
        b.page("Baghdad Phase 1   /   Delivery and operations", heading)
        fn(b, review)
    if b.n != start + COUNT or b.y > 784:
        raise ValueError(("Reserve pages", b.n, b.y))
