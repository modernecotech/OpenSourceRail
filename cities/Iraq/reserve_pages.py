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

URL = "cities/Iraq/Reserves/"
COUNT = 13


def load(review):
    a = review["pair"][0]
    return (
        a,
        a["delivery"]["vehicle"]["works"],
        review["tables"],
        review["cases"]["Order1"][rs.PREFERRED],
    )


def option(b, review):
    a, works, data, r = load(review)
    group = list(review["cases"]["Order1"].values())
    b.p(
        "Standardise the interfaces. Size the foundations and platforms for the long term. Buy the reserve equipment that protects the first service. Keep land and connections for later additions.",
        12,
    )

    def row(label, key, fmt=num):
        return [label, *[fmt(x[key]) for x in group]]

    b.table(
        ["Same 152.9 km", "Minimum", "Preferred", "Expansion"],
        [
            row("Sets bought", "fleet"),
            row("Critical spares", "critical_fraction", pct),
            row("Factory capacity, sets", "series_capacity"),
            row("Charging spares", "spare_modules"),
            row("Depot land, sets", "land_sets"),
            row("PV, MWp", "pv_mwp", lambda x: f"{x:.1f}"),
            row("Stationary MWh", "stationary_mwh", lambda x: f"{x:.1f}"),
            row("Installed works", "installed_m", money),
            row("To completion", "funding_m", money),
            row("Life cost, present value", "discounted_cost_m", money),
            row("Passenger-km / dollar¹", "passenger_km_per_usd", lambda z: f"{z:.2f}"),
        ],
        [191, 101, 111, 106],
        23,
        10,
    )
    b.p(
        "¹ Conditional passenger distance and whole-life cost on a common discounted basis. This score screens the same timetable under the supply and demand stress. It is sensitive to the assumptions. No system has qualified for service.",
        10.2,
    )
    b.call(
        f"The preferred order costs {money(r['increment_m'])} more to install than the minimum. It provides extra equipment and storage. The smaller order still leads on modelled distance per dollar. Compare the value of disruption avoided before buying."
    )
    b.p(
        "The three columns change the equipment bought. All use one local price schedule. Ongoing work on the passive-wheel reference vehicle has a separate engineering and price basis.",
        10.3,
    )
    b.link(
        "Compare all 23 layouts and their three configurations",
        URL + "configurations.csv",
    )


def site_page(b, review):
    a, works, data, r = load(review)
    p, q = [v["programme_bid"] for v in review["pair"]]
    b.p(
        "Prove the production route in the pilot works. Open the construction fronts together. Track, electrical and signalling teams enter each protected section as soon as its foundations, supports and deck are released.",
        11.1,
    )
    timeline(b, review["pair"])
    b.table(
        ["Crew and yard reservation", "Stage 1", "Added in Stage 2"],
        [
            [name, *[fmt(x[k]) for x in (p, q)]]
            for name, k, fmt in (
                ("Independent road fronts", "fronts", num),
                ("Casting yards", "yards", num),
                ("Moulds / beds", "forms", num),
                ("Released stock slots", "slots", num),
                ("Yard land, hectares", "land_m2", lambda v: f"{v/1e4:.2f}"),
                ("Site and acceleration addition", "installed_addition_m", money),
            )
        ],
        [223, 135, 151],
        20.3,
        9.7,
    )
    b.p(
        f"Each yard needs up to {p['peak_m3_h']:.1f} m³/h on the long-girder test. Ask for 60 m³/h nameplate and verify {p['available_m3_h']:.0f} m³/h sustained. Confirm steel cages, curing, dispatch, protected slots and late shifts before committing.",
        10.7,
    )
    b.p(
        f"Secure {p['plant_kw']/1000:.1f} MW for the first yards independently of the train works. Recheck the entire programme if a terminal yard or supply route is unavailable. Stage 2 sites are additional.",
        10.4,
    )
    b.link("Every work front and unresolved bay count", URL + "crews.csv")


def plant_page(b, review):
    a, works, data, r = load(review)
    s = works["site"]
    p = works["plan"]
    v = works["bill"]
    b.p(
        f"The old factory calculation ended on day {p['original_day']:.1f} of {p['days']} at the capacity target. It allowed very little time to recover from an interruption. The revised order separates installation, frame handover, assembly, car inspection and full-train checks.",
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
    options = data["solar"]
    q = options[-2]
    b.p(
        "The five tests below change only the solar array and stationary battery in the original load study. They show what extra generation buys. The full investment also pays for workforce, trains, construction and charging reserves.",
        11.4,
    )
    b.table(
        ["Plant", "MWp", "MWh", "Normal", "Dust¹", "Extra²"],
        [
            [
                label,
                tag(x["pv_mwp"]),
                tag(x["stationary_mwh"]),
                pct(x["solar_fraction"]),
                pct(x["low_sun_fraction"]),
                money(x["installed_increment_m"]),
            ]
            for label, x in zip(
                (
                    "Starting point",
                    "Double storage",
                    "10% more PV",
                    "Preferred",
                    "Expansion",
                ),
                options,
                strict=True,
            )
        ],
        [126, 63, 70, 78, 79, 93],
        25,
        9.8,
    )
    b.p(
        "¹ Annual solar yield reduced by 25%. ² Extra installed generation and storage before the sourcing premium. The full order below uses the preferred plant once.",
        10.5,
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
        f"Stage 1 uses {r['load_gwh']:.1f} GWh annually. Secure {r['solar_area_ha']:.1f} ha of panels and spacing, subject to roof strength and shading. Retain grid access for nights, failed modules and dusty periods.",
        10.6,
    )
    b.p(
        f"The extra plant saves {money(q['saving_after_upkeep_m'])} per year after upkeep. On the isolated calculation it adds {money(q['whole_life_increment_m'])} in present cost after energy savings. Require a value for reliability or contracted surplus demand to justify the premium.",
        10.5,
    )
    b.link("Inspect all 8,760 hourly balances", URL + "hourly.csv")


def tag(x):
    return f"{x:,.1f}"


def continuity(b, review):
    a, works, data, r = load(review)
    options = review["cases"]["Order1"]
    standby = {
        x["configuration"]: x for x in data["standby"] if x["network"] == "Order1"
    }
    trial = standby[rs.PREFERRED]
    b.p(
        "Keep power for train movements, protection and safe evacuation first. An annual solar percentage says little about the electricity available at the start of an unplanned outage.",
        12,
    )
    b.table(
        ["Two hours without grid", "Minimum", "Preferred", "Expansion"],
        [
            [label, *[fmt(v[key]) for v in options.values()]]
            for label, key, fmt in (
                ("Storage, MWh", "stationary_mwh", tag),
                ("Converter, MW", "converter_mw", tag),
                ("Outage starts covered", "covered", num),
                ("Worst energy gap, MWh", "worst_shortfall_mwh", tag),
                ("Solar share in dust", "degraded_share", pct),
                ("Spare charge modules", "spare_modules", num),
            )
        ],
        [199, 101, 105, 104],
        23,
        10,
    )
    b.p(
        f"Test every one of {num(r['trials'])} adjacent hour pairs. Combine 48°C, heavy trains, 25% lower solar yield, 10% unavailable storage, a lost charging module and {r['delayed_sets']} unavailable sets. Route loading also rises 20%. This stress is a test case, with no probability assigned.",
        10.7,
    )
    b.call(
        f"A pre-charged reserve for the toughest two hours requires about {trial['required_nameplate_mwh']:.1f} MWh and {trial['required_converter_mw']:.1f} MW. Four hours at the annual average load falls short. Six hours clears this limited test only if the energy is kept available."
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
        ["Stage 1 stop pattern", "Pack¹", "Extra kg²", "Margin³", "Sets", "Add⁴"],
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
        "¹ Traction kWh per car. Use 96 kWh emergency supply per train in the first two rows and 150 kWh thereafter. ² Cooling mass per car tested above the current allowance. ³ Lowest charging margin in kWh. ⁴ Priced battery, fleet and service increments only.",
        10.2,
    )
    b.h("Where the train needs more time")
    b.p(
        "The heavier options can miss a charge on the present stop pattern. The longer trial uses 42 seconds on both rings and 45 on T03, with an additional second lost at the interface. Buy one extra train if that timetable is adopted. Loss of regenerative braking remains unresolved.",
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
        "The priced two 24 kW modules per car fail the hot-stop test. Obtain installed offers for the 45 and 50 kW alternatives. Verify mass, roof reactions, condensate, battery draw and evacuation. Release no fleet order on the present evidence."
    )
    b.p(
        "The cost account includes air conditioning. It does not establish the final equipment choice or cover every possible redesign. Require a witnessed full train test with solar load, passenger heat, door cycles and dusty filters.",
        10.6,
    )
    b.link("Review all 276 heat cases, including longer stops", URL + "cooling.csv")


def short_options(b, review):
    a, works, data, r = load(review)
    by_key = {
        (x["network"], x["rail_fare"]): x
        for x in data["opening-fares"]
        if x["configuration"] == rs.PREFERRED
    }
    x, y = [by_key[k, 2.0] for k in ("First", "Together")]
    b.p(
        "If a full Stage 1 cannot be financed, survey a section of M09 and an adjoining section of T03. Each alternative has its own depot, production allowance and funding account. These services overlap the longer routes.",
        11.6,
    )
    b.table(
        ["Four-minute service", "M09 only", "M09 and T03"],
        [
            [label, fmt(x[k]), fmt(y[k])]
            for label, k, fmt in (
                ("Stations", "sites", num),
                ("Station minibus duties", "duties", num),
                ("Paid journeys a day", "paid_total", num),
                ("Minimum demand test", "minimum", num),
                ("Installed works", "installed_m", money),
                ("Buyer credit requested", "buyer_m", money),
                ("Commercial debt", "bank_m", money),
                ("Investor cash through opening", "through_opening_m", money),
                ("Total through opening", "all_in_m", money),
                ("Conditional equity IRR", "irr", pct),
            )
        ],
        [241, 125, 143],
        22,
        10,
    )
    b.h("What if households need a lower fare?")
    b.table(
        ["Average receipt", "M09 cover", "Pair cover"],
        [
            [price(f), *[f"{by_key[k,f]['cover']:.3f}x" for k in ("First", "Together")]]
            for f in (2.0, 1.75, 1.5)
        ],
        [241, 125, 143],
        22,
        10,
    )
    b.call(
        "The short pair misses 1.30x debt cover at $2 with the revised works order. Do not rely on $1.75 for underwriting. Seek more equity, verified demand or a smaller first opening."
    )
    b.p(
        "Each fare holds paid demand constant to isolate the receipt. Survey discounts, school trips, transfers and household travel budgets. The same wage policy and train allowances apply.",
        10.4,
    )
    b.link(
        "Inspect the current loan tests and overlap limits", URL + "opening-fares.csv"
    )


def programme(b, review):
    a, _, data, r = load(review)
    s, t = review["pair"]
    b.kpis(
        (money(r["installed_m"]), "Stage 1 installed"),
        (money(r["funding_m"]), "Cash to completion"),
        (pct(r["irr"]), "Equity return trial"),
    )
    b.p(
        "Build the first three Baghdad lines as one order. Open approved routes in sequence. Keep a separate investment decision for the next three lines. Earlier completion brings fares forward but requires earlier equity and more sites.",
        11.6,
    )
    b.table(
        ["Conditional release", "Start¹", "Track", "Trains²", "Month³", "Held bays"],
        [
            [
                x["line"],
                x["site"],
                tag(x["rail"]),
                x["sets_required"],
                x["earn_month"],
                x["held_bays"],
            ]
            for v in (s, t)
            for x in v["programme_bid"]["routes"]
        ],
        [142, 64, 71, 78, 72, 82],
        23.5,
        10,
    )
    b.p(
        "¹ Site work after access release. ² Cumulative requirement within each order, with shared reserve. ³ Earliest route target after proving and six months of trials. Stage 2 revenue waits for all three additions. All dates run from the first close.",
        10.2,
    )
    early = contrast(review)
    risk = contrast(review, trial="joint cost delay")
    b.call(
        f"The $200m founding subscription needs another {money(early['partner_m'])} of equity commitments for Stage 1. With construction inflation, longer crew time and sequential proving, allow a funding test of {money(risk['funding_m'])}."
    )
    added = contrast(review, "Order2")
    b.p(
        f"The extension covers {added['incremental_cover']:.2f}x its own payments and relies on Stage 1. No loan, site, rate, demand or approval is secured. Resolve soil, traction, cooling and emergency operation before committing.",
        10.4,
    )
    b.link("Current costs, drawings and releases for the two orders", URL + "README.md")


def pages(b, review, key=None):
    start = b.n
    for i, (heading, fn) in enumerate(
        (
            ("Build in parallel. Open in stages.", programme),
            ("Where to provide spare capacity", option),
            ("Construction fronts and precast supply", site_page),
            ("The vehicle works and its power supply", factory_page),
            ("Will cars leave the works on time?", plant_page),
            ("How the train factory is priced", plant_costs),
            ("The pay and retention offer", wages_page),
            ("Who delivers and installs each item?", invoice_page),
            ("Solar generation and the grid", sunshine),
            ("Power when the grid goes down", continuity),
            ("Heavier batteries and longer stops", vehicles),
            ("The air conditioning needs a new test", heat),
            ("Two smaller openings to investigate", short_options),
        )
    ):
        b.page(
            "Iraq   /   Delivery and engineering reserves",
            heading,
            key=key if not i else None,
            chapter=i == 0,
        )
        fn(b, review)
    if b.n != start + COUNT or b.y > 784:
        raise ValueError(("Reserve pages", b.n, b.y))


def standalone(folder, review, sources):
    b = Book(folder / "Reserve-review.pdf", "Factory, labour and service reserves")
    pages(b, review, "chapter0")
    b.c.save()
