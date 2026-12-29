"""The preliminary enquiry for an Iraqi battery railway. Generated from the accounts."""

from math import isclose, ceil
from .book import Book, INK, WHITE, SLATE, GOLD, MIST, SEA, money, price, num
from .capital import write_csv
from .visuals import BLUE, RUST, bar_rows, split
from .energy import SUN, BAT, DRIVE, ENERGY, DAY, sun
from .factory import LOCAL
from .funding import FULL, HALF, DIRECT, BUYER, CEILING, ASSUMPTIONS
from .procurement import grouped, export
from .starter import case_for, COMPANY, FOLDER, cover, percent
from .finance import P

REQUEST = "OpenSourceRail   /   Supply enquiry"
CASH = "Iraqi Railway Company   /   Finance"
LINKS = ASSUMPTIONS["references"]
DOC = FOLDER + "Procurement-and-finance.pdf"


def train_diagram(b, p):
    """A section of six-car stock over the platform contacts, schematic only."""
    y = b.y
    b.box(43, y, 509, 147, MIST)
    b.txt(56, y + 19, "POWER AT THE STOP", 10, SEA, True)
    b.txt(538, y + 19, "CONCEPT    /    NOT TO SCALE", 8, SLATE, True, True)
    for j, (t, w) in enumerate(
        [
            ("Solar array", f"{p['pv_mwp']:.1f} MWp"),
            ("Station storage", f"{p['stationary_mwh']:.1f} MWh"),
            ("Grid backup", "Local feeder"),
            ("Static charger", f"{p['max_face_kw']/1000:.2f} MW per face"),
        ]
    ):
        x = 56 + j * 123
        b.box(x, y + 28, 110, 31, INK if j != 3 else SEA)
        b.txt(x + 6, y + 40, t, 9.3, WHITE, True)
        b.txt(x + 6, y + 52, w, 8.8, GOLD)
        if j < 3:
            b.box(x + 110, y + 43, 13, 2, SLATE)
    b.box(56, y + 70, 481, 2, SEA)
    b.box(500, y + 59, 2, 11, SEA)
    for j in range(6):
        x = 57 + j * 80
        b.box(x + 36, y + 70, 4, 11, SEA)
        b.box(x + 26, y + 77, 24, 3, GOLD)
        b.box(x, y + 81, 77, 29, INK)
        b.box(x + 2, y + 84, 73, 21, WHITE)
        for d in range(4):
            dx = x + 4 + d * 18
            b.box(dx, y + 87, 8, 14, SLATE)
            b.box(dx + 3.6, y + 87, 0.8, 14, WHITE)
            b.box(dx + 10, y + 87, 6, 8, SEA)
        b.box(x + 15, y + 103, 46, 6, GOLD)
        for w in [7, 14, 62, 69]:
            b.c.setFillColorRGB(0.07, 0.18, 0.25)
            b.c.circle(x + w, 842 - y - 112, 3.8, stroke=0, fill=1)
    b.box(55, y + 116, 484, 2, SLATE)
    b.txt(
        56,
        y + 136,
        "Six isolated interfaces    /    400 kWh per car    /    2.4 MWh on board",
        10,
        INK,
        True,
    )
    b.y += 159


def typical_day(c):
    """Independently meter grid, direct PV and buffered PV by local hour."""
    p = c["power"]
    maximum = p["stationary_mwh"] * 1000 * BAT["stationary_usable_share"]
    eta = SUN["roundtrip"] ** 0.5
    limit = p["storage_kw"]
    load = (p["auxiliary_gwh"] * 1e6 / 365 - (24 - len(DAY)) * p["standby_kw"]) / len(
        DAY
    )
    buffer = 0.0
    totals = [[0.0] * 5 for _ in range(24)]
    for i, power in enumerate(sun(p["name"]) * p["pv_mwp"] * 1000):
        h = i % 24
        band = 0 if h in SUN["peak_hours"] else 1 if h in SUN["shoulder_hours"] else 2
        demand = p["standby_kw"]
        if h in DAY:
            demand = load
            for k, r in p["lines"].items():
                delay = p["idle_seconds"][k][band] * r["circuits"]
                cool = (
                    BAT["auxiliary_kw"]
                    * delay
                    / 3600
                    / DRIVE["battery_discharge_efficiency"]
                )
                demand += p["frequencies"][k][band] * (
                    r["input_kwh_pair"] + cool / BAT["charger_efficiency"]
                )
        direct = min(power, demand)
        charge = min(power - direct, limit, max(0, maximum - buffer) / eta)
        release = min(demand - direct, limit, buffer * eta)
        buffer = max(0, buffer + charge * eta - release / eta)
        grid = demand - direct - release
        for col, value in enumerate(
            (direct, release, grid, power - direct - charge, charge)
        ):
            totals[h][col] += value / 365 / 1000
    for j, k in enumerate(
        ("buffer_out_gwh", "annual_grid_gwh", "spill_gwh", "buffer_in_gwh"), 1
    ):
        if not isclose(sum(row[j] for row in totals) * 0.365, p[k], abs_tol=1e-6):
            raise ValueError("Hourly energy drift " + k)
    return [
        dict(
            hour=i,
            direct_mw=x[0],
            stored_solar_mw=x[1],
            grid_mw=x[2],
            unused_mw=x[3],
            into_store_mw=x[4],
            demand_mw=sum(x[:3]),
        )
        for i, x in enumerate(totals)
    ]


def solar_chart(b, c):
    rows = typical_day(c)
    top = ceil(max(r["demand_mw"] for r in rows) / 5) * 5
    y = b.y
    colors = [SEA, GOLD, BLUE]
    for j, t in enumerate(("Direct solar", "Stored solar", "Grid")):
        b.box(44 + 147 * j, y, 10, 8, colors[j])
        b.txt(61 + 147 * j, y + 8, t, 9, INK, True)
    for m in range(0, top + 1, 5):
        level = y + 144 - m * 120 / top
        b.box(81, level, 468, 0.6, "#b1c5c7")
        b.txt(75, level + 3, str(m), 9, SLATE, False, True)
    for j, r in enumerate(rows):
        x = 82 + 19.5 * j
        baseline = y + 144
        for col, color in zip(("direct_mw", "stored_solar_mw", "grid_mw"), colors):
            delta = 120 * r[col] / top
            b.box(x, baseline - delta, 16, delta, color)
            baseline -= delta
        if not j % 2:
            b.txt(x, y + 158, f"{j:02}", 9.3, INK)
    b.txt(43, y + 25, "MW", 8.5, SLATE, True)
    b.txt(
        549,
        y + 175,
        "Baghdad local hour    /    mean across 365 days",
        9.3,
        SLATE,
        False,
        True,
    )
    b.y += 191


def electricity(b, c, section=REQUEST):
    p = c["power"]
    b.page(section, "Where would the electricity come from?")
    b.kpis(
        (f"{p['solar_fraction']:.1%}", "Use met by solar"),
        (f"{p['annual_grid_gwh']:.1f} GWh", "Annual grid purchase"),
        (f"{p['peak_hour_grid_mw']:.1f} MW", "Highest hourly grid load"),
    )
    b.p(
        "M09 and T03 would share a supply system. Model the sun, air temperature and rail demand in each hour of a year. Use solar first, store spare energy for later, then buy any shortfall.",
        10.9,
    )
    solar_chart(b, c)
    b.h("Power for night service and dusty days")
    b.p(
        f"The two lines use {p['annual_load_gwh']:.1f} GWh in a year. A {p['pv_mwp']:.1f} MWp array produces {p['solar_generated_gwh']:.1f} GWh. Use {p['solar_used_gwh']:.1f} GWh directly or via {p['stationary_mwh']:.1f} MWh of stationary storage. Give no sale value to {p['spill_gwh']:.1f} GWh left over. Storage losses account for the difference.",
        10.8,
    )
    b.p(
        f"With 25% less solar yield the share falls to {p['low_sun_fraction']:.1%}. Grid purchases rise to {p['low_sun_grid_gwh']:.1f} GWh. Locate {p['area_m2']/10000:.1f} ha of unshaded equivalent sites. Confirm roof capacity, grid access, dust, cleaning water, storage temperature and metering rights.",
        10.7,
    )
    b.call(
        "This chart shows hourly averages. Chargers need high power for seconds. Check coincident starts, faults, islanding and emergency grid supply with the utility."
    )
    b.link(
        "NASA POWER   /   2023 hourly all-sky irradiation and air temperature",
        ENERGY["leads"]["weather"],
    )
    b.link("Inspect the mean day and unused energy", FOLDER + "hourly-power.csv")


def charging(b, case, experiment, section=REQUEST):
    p = case["power"]
    b.page(section, "Charge at stations and run on batteries")
    train_diagram(b, p)
    b.p(
        "A six-car train charges through six isolated couplings at selected stops. Interlock movement with verified disconnection. No pantograph, continuous traction conductor or overhead supply is in this price. The illustration shows the functions. Coupling geometry is open.",
        10.8,
    )
    b.table(
        ["Two-line duty at 72 km/h", "M09", "T03"],
        [
            [text, *[fmt(l[key]) for l in p["lines"].values()]]
            for text, key, fmt in (
                ("Stations with charging", "stations", lambda r: str(len(r))),
                ("Power modules per face", "modules", num),
                ("Hot cycle margin, kWh", "hot_cycle_margin_kwh", lambda v: f"{v:.1f}"),
                (
                    "Reduced power margin, kWh",
                    "slower_margin_kwh",
                    lambda v: f"{v:.1f}",
                ),
                (
                    "One missed charge at reduced power, kWh",
                    "reduced_missed_bound_kwh",
                    lambda v: f"{v:.1f}",
                ),
                (
                    "Cheapest layout at reduced power, kWh",
                    "standard_slow_margin_kwh",
                    lambda v: f"{v:.1f}",
                ),
            )
        ],
        [281, 114, 114],
        22.5,
        10,
    )
    b.p(
        f"Allow 25 live seconds in 35 at a stop and 140 in 180 at reversal. Test 90% output, then 70% and six seconds lost. The selected extra sites add {money(p['incremental_charging_usd']/1e6)} before allowances. The two lines share protection at one station. One missed charge must fit {p['train']['working_kwh']:,.0f} kWh of working energy.",
        10.6,
    )
    b.call(
        f"Less than 1 kWh remains at reduced power. Test moving {experiment['M09']['extra_stop_s']} seconds of recovery to each intermediate stop. At {experiment['M09']['dwell_s']} seconds the margin could reach {experiment['M09']['margin_kwh']:.1f} and {experiment['T03']['margin_kwh']:.1f} kWh. Prove isolation, heat removal and failure recovery."
    )
    b.link("Station register and charging interfaces", FOLDER + "charging.csv")
    b.link(
        "IEC 62928   /   Onboard lithium-ion traction storage",
        ENERGY["leads"]["rail_ess"],
    )


def development(b, c):
    f = c["factory"]
    q = c["quantities"]
    s = c["station_templates"]
    w = c["programme"]
    b.page(REQUEST, "What can be built in Iraq?")
    b.p(
        "Make the first order a programme for Iraqi workshops. Cut steel from nested bars and plates, weld the carbody and bogie frames in controlled fixtures, then install and test purchased drives, batteries and controls.",
        11.2,
    )
    b.kpis(
        (num(f["cars"]), "Cars to complete"),
        (f"{f['stock_car_kg']/1000:.2f} t", "Steel ordered per car"),
        (num(f["assembly_bays"]), "Parallel assembly bays"),
    )
    b.h("Quantity checks for the joint opening")
    b.table(
        ["Work package", "Quantity", "What the contractor must return"],
        [
            [
                "All girders",
                num(q["budget_girders"]),
                "Concrete, steel, spans and lift plan",
            ],
            [
                "Pending design (pairs)",
                num(q["held_bays"]),
                "Design and test both end details",
            ],
            [
                "Bearings, both tracks",
                num(q["bearings"]),
                "Load, rotation and replacement",
            ],
            [
                "Island platforms",
                num(s["platforms"]),
                "Openings, clearing time and lifts",
            ],
            [
                "Panel blanks",
                num(s["panels_before_opening_trim"]),
                "Final trim, reinforcement and lifting",
            ],
            [
                "Bogie frames",
                num(f["components"]["Removable powered bogie"]),
                "Weld inspection and running tests",
            ],
            [
                "Powered axles",
                num(f["components"]["Axle drive module"]),
                "Gear, torque and heat at speed",
            ],
            [
                "Assembly labour",
                num(f["direct_hours"]) + " h",
                "Check crew, yields and rework",
            ],
        ],
        [151, 92, 266],
        22.5,
        10,
    )
    b.p(
        f"Test a four-year delivery from a 2027 start. Prepare the sites and prototypes in year one, assemble the series in two years and reserve a year for integration and trials. The frame line needs {ceil(f['shift_days_with_tail'])} shifts including finishing allowance. Prove the actual shop throughput.",
        10.7,
    )
    b.p(
        f"The deck calculation reaches its last standard span on day {ceil(w['last_standard_deck_day'])}. Acquire the depot and factory sites in the same grant. Survey {f['approach_length_m']/1000:.1f} km of depot approaches and the separate distribution network.",
        10.7,
    )
    b.call(
        "Order the series only after an independently checked prototype, an approved duty and evidence of safe lifting, repair and recovery."
    )
    b.link(
        "Steel frame shop and revised cut schedules",
        "cities/Baghdad/engineering/prototype/rapid-production/README.md",
    )


def car_cost(b, c):
    f = c["factory"]
    b.page(REQUEST, "A car priced from its parts")
    b.p(
        "The train price starts with the Iraqi steel design and the pieces a workshop must buy. Obtain competing delivered quotes for electric bus components where the duty matches. Budget for drives, isolation, mounts, cooling and safety assessment separately.",
        10.9,
    )
    parts = f["prices"]["optimised"]["parts_usd"]["vehicles"]
    groups = [
        (
            "Steel, frame work, fit and test",
            ("steel", "frame_work", "assembly", "trial_checks"),
        ),
        (
            "Wheelsets, bearings and springs",
            ("wheelset", "axlebox", "primary", "secondary"),
        ),
        (
            "Drive, converter and installation",
            ("motor_gear", "drive_module", "mounting_protection"),
        ),
        ("Brakes, doors and air conditioning", ("brake_per_bogie", "door", "hvac")),
        (
            "Body finish, coupling and services",
            (
                "enclosure_interior",
                "couplers_gangways_recovery",
                "harness_cooling_auxiliaries",
            ),
        ),
        ("Control and emergency power", ("control", "emergency")),
        (
            "Pack, thermal protection and ports",
            ("traction_pack", "thermal_and_fire", "sockets"),
        ),
        ("Spare parts", ("spares",)),
        ("Direct manufacturing total", tuple(parts)),
    ]
    if sorted(k for _, ks in groups[:-1] for k in ks) != sorted(parts):
        raise ValueError("Car breakdown")
    b.table(
        ["Included manufacturing cost", "Per car", "Six-car train", "Full order"],
        [
            [
                label,
                "$" + num(value / f["cars"]),
                "$" + num(value / f["fleet"]),
                money(value / 1e6),
            ]
            for label, keys in groups
            for value in (sum(parts[k] for k in keys),)
        ],
        [223, 94, 95, 97],
        23.5,
        10,
    )
    b.h("What the price includes")
    b.p(
        f"Each 17 m car has two bogies, four driven axles, eight powered doors and a 400 kWh pack. Fabrication labour is credited against the assembly hours once. The price includes trial inspection and spares. Book the tools, factory hall, depot and system testing in the project account.",
        10.7,
    )
    b.p(
        "Use commercial embedded hardware for monitoring, diagnostics and customer information where suitable. Get independent approval for train protection, door locks, braking and charging interlocks. A low board price says little about the cost of an assured system.",
        10.7,
    )
    b.call(
        "Request bills of material with model numbers, quantities, origin, voltage, continuous duty, software rights, failure response, lead time, warranty and local repair terms."
    )
    b.link(
        "Quantity and cost inputs for each component",
        "cities/Iraq/local-production.toml",
    )


def market(b):
    b.page(REQUEST, "What prices should buyers challenge?")
    b.p(
        "Check these order-of-magnitude prices against competitive bids. The references span different volumes, years and delivery terms. No seller has priced the proposed railway. Figures are US dollars, checked on 28 December 2026.",
        11.1,
    )
    v = LOCAL["vehicle"]
    table = [
        ("Traction pack per kWh", "China average 84", BAT["pack_per_kwh"]),
        (
            "Fire and cooling per kWh",
            "Separate design",
            BAT["thermal_fire_enclosure_per_kwh"],
        ),
        ("Solar plant per kW", "China average 533", SUN["pv_per_kw"]),
        ("Fixed storage per kWh", "2-hour study 125", SUN["storage_per_kwh"]),
        ("DC charging per kW", "Bare 35 to 37", BAT["charger_per_kw"]),
        ("Motor with gearing", "Bus unit 22,999", v["motor_gear"]),
        ("Air conditioning", "Bus 3,999 to 4,704", v["hvac"]),
        ("Embedded train node", "Computer 69", LOCAL["electronics"]["tcms_node"]),
        ("Guarded saw cell", "Sample 6,800", LOCAL["workshop"]["vehicle-saw"]),
        (
            "Welding and extraction",
            "Welder 643 to 677",
            LOCAL["workshop"]["vehicle-arc-set"],
        ),
        ("Installed depot turnout", "Listed 25,000", LOCAL["yard"]["turnout"]),
    ]
    b.table(
        ["Item", "Supplier lead or study", "OSR unit estimate"],
        [[k, source, "$" + num(value)] for k, source, value in table],
        [196, 166, 147],
        21,
        9.9,
    )
    b.p(
        "Bus prices are leads for volume purchasing. Check continuous rating, ambient temperature, protection and cooling. The 270 kW drive lead differs from the 300 kW request. A computer board still needs isolation, enclosure, connectors, software and tests.",
        10.6,
    )
    b.h("Sources to take to a supplier meeting")
    for label, url in [
        (
            "BloombergNEF   /   2025 Chinese battery pack market",
            ENERGY["leads"]["pack"],
        ),
        (
            "IRENA   /   Renewable generation and storage costs in 2025",
            ENERGY["leads"]["generation"],
        ),
        ("Juhang   /   240 kW DC vehicle charger", ENERGY["leads"]["charger"]),
        ("Enca   /   Bus drive assemblies", ENERGY["leads"]["drive"]),
        ("Jingyi   /   24 kW bus air conditioner", ENERGY["leads"]["air"]),
        (
            "Workshop machines, embedded computer and switch price links",
            "cities/Iraq/local-production.toml",
        ),
    ]:
        b.link(label, url)


def scope(b, c):
    z = c["terms"]
    b.page(CASH, "What could the UK company supply?")
    b.p(
        "OpenSourceRail UK would coordinate exported equipment, engineering, tests and training. The Iraqi company would own the concession, assemble the trains and run the service. Identify origin by audited value added, including imported inputs.",
        11.1,
    )
    labels = [
        "Train components",
        "Charging and feed",
        "Solar and storage",
        "Protection and recovery",
        "Signals and radio",
        "Factory equipment",
        "Engineering",
    ]
    rows = export(c, "optimised")
    b.table(
        ["Two-line scope", "Before split", "Share asked", "Outside", "Enquiry*"],
        [
            [
                k,
                money(r["price_usd_m"]),
                f"{r['enquiry_share']:.0%}",
                money(r["excluded_usd_m"]),
                money(r["request_usd_m"]),
            ]
            for k, r in zip(labels, rows, strict=True)
        ],
        [150, 92, 89, 89, 89],
        25,
        10,
    )
    b.p(
        f"*The enquiry already includes {money(sum(r['uplift_usd_m'] for r in rows))} for sourcing. Keep at least the unrequested share, all civil works and other local costs outside the enquiry. Check the actual supply chain line by line. The screen sets aside {money(z['contract'])} of {money(z['installed'])}.",
        10.7,
    )
    b.h("Invite two costed supply packages")
    split(
        b,
        [("UK work", z["uk_target"]), ("Other supply", z["contract"] - z["uk_target"])],
    )
    b.p(
        f"Target {money(z['uk_target'])} of UK work, including converters, protection, diagnostics, fixtures, design and training. Seek competition for the other 80%. Deduct direct Iraqi purchases from the export claim unless explicitly accepted.",
        10.6,
    )
    b.call(
        "Ask the export bank to confirm contract eligibility and UKEF to confirm origin. Review local costs separately. A UK invoice cannot establish origin by itself."
    )
    b.link("UK Export Finance   /   Foreign content guidance", LINKS["origin"])
    b.link(
        "Review all component exclusions and sourcing allowances",
        FOLDER + "export-scope.csv",
    )


def loans(b, first):
    q = first["funding"]["Together"]
    t = q[FULL]
    a = case_for(first)
    b.page(CASH, "Who pays the first 15%?")
    b.p(
        f"On an indicative {money(t['export'])} contract the buyer pays {money(t['down_payment'])} directly. Request written guidance on using an ordinary Iraqi bank loan for {money(t['iraqi_down'])} of that payment. Keep it outside any export-backed facility. Both lenders must agree the security and payment priority.",
        11,
    )
    b.table(
        [
            "Two-line alternatives",
            "Export loan",
            "Iraqi bank",
            "Works equity",
            "All cash*",
        ],
        [
            [
                label,
                *[
                    money(v[k])
                    for k in [
                        "eligible_loan",
                        "bank",
                        "equity_works",
                        "through_opening",
                    ]
                ],
            ]
            for label, v in (
                ("Buyer loan alone", q[BUYER]),
                ("Bank lends 10% only", q[DIRECT]),
                ("15% works equity", q[HALF]),
                ("5% works equity", t),
                ("$200m limit", a),
                ("All works eligible**", q[CEILING]),
            )
        ],
        [145, 90, 89, 99, 86],
        24,
        9.9,
    )
    b.p(
        "*All investor cash through opening, before any later shortfall. **Arithmetic limit only. Whole-project eligibility is unsupported. A bank guarantee covers lender risk under an agreed facility. It does not pay the buyer’s contribution or remove the debt.",
        10.4,
    )
    b.h("What the $200m subscription changes")
    x = q["five per cent at 2.00"]
    quiet = q["five per cent at 2.00 75%"]
    b.p(
        f"With $200m of investor cash by opening, pay the full buyer deposit from equity. Borrow {money(a['bank'])} locally for other works. At $2 a trip, cash covers debt payments at least {a['cover']:.2f} times in the demand test.",
        10.8,
    )
    b.call(
        f"With 5% equity in the works, seek {money(x['bank'])} of Iraqi bank debt. Investors still need {money(x['through_opening'])} by opening. At $2, cover is {x['cover']:.2f} times, or {quiet['cover']:.2f} with 25% fewer journeys. Confirm all loan terms."
    )
    b.link("Buyer Credit Facility   /   Lender and buyer roles", LINKS["buyer"])
    b.link("Credit terms   /   Direct payment and dates", LINKS["repayment"])
    b.link("Iraq market appetite and conditions", LINKS["country"])


def ledger(b, first):
    x = case_for(first)
    series = first["flows"]["Together", x["case"]]
    b.page(CASH, "When would the founders put money in?")
    b.p(
        "Both lines, USD millions. At signing pay the deposit, 2% lender fees and a 5% buyer loan premium. Draw debt at four year-ends. Pay interest on drawn loans and 0.5% a year on undrawn amounts.",
        10.8,
    )
    b.table(
        ["Year", "Works", "Loan draws", "Interest", "Fees", "Liquidity", "Equity paid"],
        [
            [
                str(y),
                *[
                    f"{v:.2f}"
                    for v in (
                        r["capital"],
                        r["export_draw"] + r["bank_draw"],
                        r["bank_interest"] + r["export_interest"],
                        r["fee"],
                        r["liquidity"],
                        -r["equity_cash"],
                    )
                ],
            ]
            for y, r in enumerate(series[:5])
        ],
        [50, 68, 91, 75, 62, 76, 87],
        23,
        9.7,
    )
    b.p(
        f"Year zero equity also pays {money(x['seed'])} for development. Liquidity includes {money(x['working'])} working cash and a {money(x['debt_reserve'])} debt reserve, returned at handback if unspent. The first full operating year would be 2031 on this timetable.",
        10.4,
    )
    b.h("Cash left after trains start running")
    b.table(
        ["Year", "Sales", "Operate", "Renewals*", "Debt paid", "Investors"],
        [
            [
                str(y),
                *[
                    f"{v:.2f}"
                    for v in (
                        r["receipts"],
                        r["opex"],
                        r["reserve"],
                        r["debt_payment"],
                        r["equity_cash"],
                    )
                ],
            ]
            for y in (5, 6, 7, 8, 14, 19, 24, 35)
            for r in (series[y],)
        ],
        [53, 84, 89, 99, 88, 96],
        21,
        9.7,
    )
    b.p(
        "*Pay deposits into a fund for battery packs, repairs, replacements and handback. The last distribution includes any remaining balance. No property sales, grants, tax or terminal asset sale. The 2% fee allowance needs a separate premium quote.",
        10.4,
    )
    b.call(
        "Use 7.5% on buyer credit over 15 years with equal principal. Ask for 9% on local debt over 20 years with equal total payments. All balances run down from opening."
    )
    b.link("Check the complete ledgers", COMPANY + "loan-cash.csv")


def thresholds(b, first):
    b.page(CASH, "How much sponsor cash is needed?")
    b.p(
        "Use the same production rates and a collected $2 fare. Limit works debt to 95%, pay the entire export deposit directly in cash and increase commercial borrowing only to the point where every repayment still has 1.30 times cover.",
        10.9,
    )
    b.table(
        ["Option", "Sales", "Daily paid", "Sponsor cash", "Iraqi bank", "IRR"],
        [
            [
                label,
                f"{v}%",
                num(r["paid"]),
                money(r["through_opening"]),
                money(r["bank"]),
                percent(r["irr"]),
            ]
            for k, label in (("M09", "M09"), ("Together", "Both"))
            for v in (100, 90, 75)
            for r in (
                first["funding"]["First" if k == "M09" else k][f"minimum cash {v}%"],
            )
        ],
        [71, 58, 96, 110, 99, 75],
        24,
    )
    b.p(
        "In all six cases the assumed 95% ceiling on total works debt limits the loan. Lenders may require more equity. The minimum cash includes the full buyer deposit. Returns are nominal and pre-tax on all investor contributions.",
        10.6,
    )
    b.h("What to request in the first 90 days")
    b.p(
        "Agree the route survey and passenger counts with Baghdad. Ask Iraqi lenders, export lenders and other suppliers for comparable written terms. Price interest during construction, guarantee premiums, taxes, foreign exchange and the effect of a late opening. Secure an independent safety and accessibility review.",
        10.8,
    )
    b.p(
        "Ask whether the proposed battery railway qualifies under the climate provisions for zero direct emission rail and essential infrastructure. A 22-year repayment test is available for discussion. Obtain a formal determination on the project, eligible scope and start date.",
        10.7,
    )
    b.call(
        "If quotes, passenger counts, the right of way or the funding package disappoint, return with a smaller service. Survey both lines before releasing any construction funds."
    )
    b.link(
        "OECD Arrangement   /   Articles 11 to 13 and Annex I, class H",
        LINKS["arrangement"],
    )
    b.link(
        "Fieldwork, access, risk allocation and the next decision",
        FOLDER + "Field-book.pdf",
    )


def pages(path, first):
    c = first["candidate"]["Together"]
    b = Book(path, "Supply and finance")
    b.control = True
    b.page(
        "Iraqi Railway Company    /    Baghdad",
        "Building the first two lines",
        "chapter0",
        True,
    )
    b.p(
        "A buying plan for M09 and T03. Compare a locally made railway with what passengers can support and what the founders can invest.",
        14,
    )
    bill = grouped(c, "optimised")
    q = case_for(first)
    b.kpis(
        (money(bill["Installed total"]), "Installed works"),
        (price(c["cost"]["usd_m_per_km"]) + "m", "Per route kilometre"),
        (money(q["through_opening"]), "Investor cash to open"),
    )
    b.h("What the two-line order includes")
    bar_rows(b, list(bill.items())[:-1], step=24)
    b.p(
        f"Each test uses {c['cost']['km']:.2f} km, {c['cost']['sites']} station sites, {c['cost']['trains']} trains and {c['cost']['headway_s']}-second peak departures. Confirm prices with suppliers. Verify the timetable and operating limits before ordering.",
        10.8,
    )
    quiet = case_for(first, suffix="three quarters")
    b.call(
        f"With 25% fewer journeys at $2, the same railway would have {num(quiet['paid'])} daily sales against a minimum of {num(quiet['minimum'])}. Check the demand and the quantities before committing funds."
    )
    b.link("Review the opening routes and maps", FOLDER + "Field-book.pdf")
    b.link("Inspect all prices and quantities", FOLDER + "buy-list.csv")
    development(b, c)
    car_cost(b, c)
    market(b)
    charging(b, c, first["cost_basis"]["recovery_trial"])
    electricity(b, c)
    write_csv(path.with_name("hourly-power.csv"), typical_day(c))
    scope(b, c)
    loans(b, first)
    ledger(b, first)
    thresholds(b, first)
    if b.n != 10 or b.y > 784:
        raise ValueError("Supply booklet overflow")
    if "review" in first:
        from .reserve_pages import short_options

        b.control = False
        b.page("Commercial revision", "Current short-route and finance tests")
        short_options(b, first["review"])
    b.c.save()
