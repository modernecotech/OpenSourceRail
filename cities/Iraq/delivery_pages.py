"""The delivery appendix also prints on its own. Figures come from the orders."""

from math import fsum
from reportlab.lib.utils import ImageReader

from .book import Book, SEA, WHITE, INK, GOLD, MIST, SLATE, num
from .delivery import FX, LAND, MILLION, SOURCES, TIMING
from .delivery_reader import money
from .inputs import ROOT
from .stage_chapter import swot, RUST, BLUE
from .stage_publication import URL
from .visuals import ASSET, BASE, bar_rows

from . import cost_pages

COUNT = 9 + cost_pages.COUNT


def amounts(b, p, key, rows):
    """Every line in this package appears once."""
    data = p["components_usd"][key]
    register = []
    used = []
    for label, quantity, keys in rows:
        selected = keys.split()
        used.extend(selected)
        register.append(
            [label, quantity, money(fsum(data[k] for k in selected) / MILLION)]
        )
    if sorted(used) != sorted(data):
        raise ValueError((key, "Check contents of package"))
    b.table(
        ["Included in the first order", "Quantity or scope", "Direct cost"],
        register,
        [208, 198, 103],
        22,
        10.1,
    )


def plate(b, files, path, title, stats):
    """Keep earlier illustrations labelled, alongside the current quantities."""
    source = ROOT / path
    files.add(source)
    art = ImageReader(str(source))
    b.box(43, b.y, 509, 151, INK)
    b.c.drawImage(
        art, 43, 842 - b.y - 151, 259, 151, preserveAspectRatio=True, anchor="c"
    )
    b.txt(316, b.y + 23, title.upper(), 9, GOLD, True, width=218)
    for i, (value, caption) in enumerate(stats):
        b.txt(316, b.y + 48 + i * 40, value, 16, WHITE, True, width=220)
        b.txt(316, b.y + 61 + i * 40, caption, 9.3, WHITE, width=220)
    b.y += 164


def dates(b, calendar, fast):
    x = 177
    y = b.y
    width = 358
    scale = width / max(r["end"] for r in calendar)
    b.box(43, y, 509, 278, WHITE)
    b.txt(54, y + 16, "Months from first close", 10, INK, True)
    for month in range(0, max(r["end"] for r in calendar) + 1, 12):
        b.txt(x + month * scale - 4, y + 16, str(month), 9, SLATE, True)
        b.box(x + month * scale, y + 21, 0.7, 221, MIST)
    for i, c in enumerate(calendar):
        row = y + 27 + 111 * i
        b.txt(54, row + 9, f"ORDER {i+1}", 10, SEA, True)
        b.txt(162, row + 9, f"M{c['end']}", 10, INK, True, True)
        for j, (name, start, end, colour) in enumerate(
            (
                ("Sites and deck", c["start"], c["deck"], SLATE),
                ("Stations", c["hall"], c["handover"]["stations"], SEA),
                ("Hall and depots", c["site"], c["full_depot"], BLUE),
                (
                    "Trains and proof",
                    c["series_start"],
                    c["handover"]["train proof"],
                    BLUE,
                ),
                (
                    "Track and controls",
                    c["earliest_track"],
                    c["handover"]["track and controls"],
                    SEA,
                ),
                ("System trials", c["trial_start"], c["end"], RUST),
            )
        ):
            t = row + 14 + j * 14.6
            b.txt(54, t + 8, name, 9.4, INK)
            b.box(x + scale * start, t, scale * (end - start), 9, colour)
        b.box(x + scale * fast[i]["end"] - 1.3, row, 2.6, 101, GOLD)
    b.box(55, y + 257, 10, 9, GOLD)
    b.txt(73, y + 265, "Earlier opening to price", 9.5, INK, True)
    b.txt(539, y + 265, "Bars show the original programme", 9.5, SLATE, False, True)
    b.y += 295


def section(b, g):
    """Looking down on the same track centres, before any transition design."""
    y = b.y
    b.box(43, y, 509, 157, WHITE)
    b.txt(57, y + 18, "STATION APPROACH    /    CONCEPT PLAN", 9, SEA, True)
    b.txt(537, y + 18, "Track centres", 9, SLATE, True, True)
    for dy in (-1, 1):
        points = [
            (15, 86 + dy * 11),
            (96, 86 + dy * 11),
            (202, 86 + dy * 38),
            (487, 86 + dy * 38),
        ]
        b.draw([("path", points, INK, 6, False), ("path", points, GOLD, 2, False)])
    b.box(248, y + 61, 278, 50, MIST)
    for x in (255, 499):
        b.box(x, y + 68, 19, 36, SEA)
        for k in range(7):
            b.box(x + 2, y + 71 + 4.5 * k, 15, 1, WHITE)
    b.txt(291, y + 83, f"{g['template_m']:g} m island platform", 13, INK, True)
    b.txt(291, y + 98, "Lift and stair access at both ends", 9.5, SLATE)
    b.txt(57, y + 90, f"{g['pitch_m']:.1f} m", 10, INK, True)
    b.txt(528, y + 42, f"{g['station_pitch_m']:.2f} m at station", 9, INK, True, True)
    b.txt(
        115,
        y + 145,
        "Survey the transition and support positions before fixing pier widths.",
        9.5,
        RUST,
        True,
    )
    b.y += 170


def depot_plan(b, p):
    y = b.y
    b.box(43, y, 509, 168, WHITE)
    b.txt(56, y + 17, "DEPOT MOVES    /    ONE POSSIBLE ARRANGEMENT", 9, SEA, True)
    b.txt(536, y + 17, "Schematic", 9, SLATE, False, True)
    for lane in range(4):
        pos = 45 + lane * 13
        b.draw(
            [
                (
                    "path",
                    [(12, 102), (63, 102), (148 - lane * 12, pos), (320, pos)],
                    SLATE,
                    2,
                    False,
                )
            ]
        )
        for j in range(6):
            b.box(204 + j * 18, y + pos - 4, 17, 8, SEA if lane < 3 else BLUE)
    b.box(370, y + 34, 165, 59, MIST)
    b.txt(382, y + 52, "Stabling", 11, SEA, True)
    b.txt(382, y + 69, "Charge, isolate and clean", 10, INK)
    b.txt(382, y + 82, "before the next service", 10, INK)
    b.draw([("path", [(63, 102), (197, 102), (224, 132), (485, 132)], INK, 2, False)])
    b.box(264, y + 113, 141, 38, BLUE)
    b.txt(278, y + 136, "Inspect and repair", 11, WHITE, True)
    b.txt(57, y + 121, "From the line", 10, INK, True)
    b.txt(57, y + 136, "Protected entry", 9.5, SLATE)
    b.txt(435, y + 122, "Test road", 10, INK, True)
    b.y += 181


def pages(b, stages, files, standalone=False):
    b.control = True
    audit = stages["delivery"]
    order = stages["order"][0]
    one, two = audit["packages"]
    pack = one["packages"]
    bill = one["build_m"]
    hardware = one["components_usd"]
    engine = one["resources"]
    prices = one["market"]
    check = one["enquiry"]
    target = audit["calendars"]["two closes"]
    fast = audit["calendars"]["earlier resized loans"]
    cash = audit["cash"]["two closes"]
    earlier = audit["cash"]["earlier resized loans"]
    first, second = target
    after, later = fast
    index = b.n

    def page(title):
        i = b.n - index
        b.page(
            "Baghdad    /    Delivery and costs" + (f"    /    {i+1:02}" if i else ""),
            title,
            (
                ("chapter0" if standalone and "review" not in stages else "chapter22")
                if not i
                else None
            ),
            i == 0,
        )

    def link(text, file="DELIVERY.md"):
        b.link(text, URL + file)

    page("What was in the earlier works estimate?")
    b.p(
        f"Invite bids for {order['km']:.1f} route km on M09, M15 and T03. Price all three lines as a working railway. The figures use 2026 US dollars and free use of the public land during a 35-year concession.",
        11.6,
    )
    b.kpis(
        (money(one["installed_per_km"]), "Installed per route km"),
        (money(one["funded_per_km"]), "Funded per route km"),
        (money(one["price_room_m"]), "Room left at opening"),
    )
    b.h("How the company would spend the money")
    b.table(
        ["First order", "USD millions"],
        [
            [
                "Stations, trains, depots, control, factory and rescue",
                money(one["direct_m"]),
            ],
            [
                "Viaducts, including supports and erection",
                money(bill["elevated_civil"]),
            ],
            [
                "Power, solar, storage and charging",
                money(bill["line_traction_supply"] + bill["grid_charging_buffers"]),
            ],
            [
                "Other works, track, systems and procurement",
                money(
                    one["installed_m"]
                    - one["direct_m"]
                    - fsum(
                        bill[k]
                        for k in (
                            "elevated_civil",
                            "line_traction_supply",
                            "grid_charging_buffers",
                            "design",
                            "testing",
                            "risk_and_freight",
                        )
                    )
                ),
            ],
            ["Design and testing", money(bill["design"] + bill["testing"])],
            [
                "Equipment logistics and duties, plus contingency",
                money(bill["risk_and_freight"]),
            ],
            ["Installed cost", money(one["installed_m"])],
            [
                "Finance, formation, reserves and working cash",
                money(check["funding_cost_m"]),
            ],
            ["Required through opening", money(one["financed_m"])],
        ],
        [380, 129],
        20.5,
        10.1,
    )
    b.h("Investment SWOT")
    swot(
        b,
        "Local production, common stations and parts. The cash test counts fares alone.",
        f"First build. A quarter of interest at full draw would use {money(one['full_draw_quarter_m'])}.",
        "Reopen the works for the next order. Test station shops and advertising separately.",
        "Utilities, land, heat, debt terms and exchange rates could change the decision.",
        9.7,
    )
    b.p(
        f"The total includes {money(one['contingency_m'])} for risk. The weaker ground test alone puts this order {money(-one['verification']['sensitivity']['weaker_ground']['remaining_m'])} over the limit. Check soils, factory bids and train cooling.",
        10.7,
    )
    link(
        "Review all installed costs and the cash needed through opening",
        "package-costs.csv",
    )

    page("Why allow six years and seven years?")
    b.p(
        f"These are overlapping allowances. Close the first order now and seek the second at month {second['start']}. After {first['duration']} and {second['duration']} months of work respectively, passengers could board in years {first['year_first_fare']} and {second['year_first_fare']}. The outer ring has its own crew.",
        11.5,
    )
    dates(b, target, fast)
    b.h("What could bring service forward by a year?")
    b.p(
        f"Allow {TIMING['site_months']} months to release land and utilities. The longest standard decks then need {first['deck']-first['site']:.1f} months on M09 and {second['deck']-second['site']:.1f} on M16. Hand over sections as work advances. Add a second M16 track crew. Keep the final six months for trials.",
        10.9,
    )
    b.p(
        f"The faster orders require {after['stations']['teams']} and {later['stations']['teams']} simultaneous station teams. After final track and control connections, only {after['track_margin']:.1f} and {later['track_margin']:.1f} months remain before trials. The last station in the second order has no spare time. Require a recovery plan.",
        10.9,
    )
    b.call(
        f"Pay {money(earlier['annual_equity_first_m'])} at formation. Bring month 12 equity up from {money(cash['annual_equity_second_m'])} to {money(earlier['annual_equity_second_m'])}. With resized debt, founder IRR could rise from {cash['lead_irr']:.2%} to {earlier['lead_irr']:.2%} before acceleration costs."
    )
    link(
        "Check the order dates and resources, including a later second close",
        "milestones.csv",
    )

    page("What does a station cost?")
    st = one["stations"]
    g = one["geometry"]
    b.p(
        f"Allow {money(pack['stations']['direct_m'])} for {one['site_count']} station sites. That averages {money(pack['stations']['average_usd']/MILLION)} each. Changes between lines need extra platforms. The order includes {st['elevated']} elevated and {st['platforms']-st['elevated']} ground-level platform packages.",
        11.5,
    )
    section(b, g)
    amounts(
        b,
        one,
        "stations_access",
        [
            (
                "Raised platforms and supports",
                f"{num(st['panels_before_opening_trim'])} panels before trimming",
                "island_and_supports",
            ),
            (
                "Surface platform structures",
                f"{st['platforms']-st['elevated']} platforms",
                "ground_structure",
            ),
            (
                "Canopies, finishes, lighting and fire",
                f"{st['platforms']} platform packages",
                "roof_finishes lighting_fire",
            ),
            (
                "Access and transfers",
                f"{st['accessible_lifts']} lifts and {st['staircases']} stairs",
                "access circulation",
            ),
            (
                "Platform doors",
                f"{st['platform_door_openings']:,} openings",
                "platform_doors",
            ),
            (
                "Local power and dispatch",
                "Distribution and controllers",
                "distribution dispatch",
            ),
        ],
    )
    b.h("The platform and the guideway have to fit")
    b.p(
        f"The route drawing reserves {g['reservation_m']:g} m while the platform estimate uses {g['template_m']:g} m. A wider shared support could take the cap from {g['standard_cap_m']:.2f} to {g['trial_cap_m']:.2f} m. Across {g['interior_positions']:,} positions, the extra concrete and steel alone could cost {money(g['extra_materials_m'])}. Check loads, foundations, track transitions and erection before accepting any detail.",
        10.8,
    )
    b.p(
        f"The panel allowance includes {money(first['stations']['included_panel_handling_m'])} for casting and lifting. Ask for {first['stations']['tables']} tables at one panel per day, or {after['stations']['tables']} on the faster order. Include cutting, transport, mobile cranes and safe storage in the return.",
        10.6,
    )
    b.call(
        f"Access includes {money(one['verification']['equipment']['lifts_usd']/MILLION)} for lifts and {money(one['verification']['equipment']['stairs_usd']/MILLION)} for fixed stairs. Escalators need a separate bid. Lighting and fire services share {money(hardware['stations_access']['lighting_fire']/MILLION)}. Prove accessibility, evacuation and backup power."
    )
    link("See the platform quantity check and cost exclusions")

    page("What comes with a six-car train?")
    train = pack["trains"]
    b.p(
        f"Order {one['fleet']} trains for the first three lines. The design target is {money(train['direct_m'])}, or ${one['per_car_usd']:,.0f} per car with spare components. This battery vehicle belongs to the Iraqi concession study.",
        11.4,
    )
    plate(
        b,
        files,
        ASSET + "train-exterior.jpg",
        "Baghdad assembly concept",
        [
            (money(train["average_usd"] / MILLION), "Per six-car train"),
            (f"{one['cars']} cars", "Powered axles and automatic control"),
            ("700 places", "Nominal capacity per train"),
        ],
    )
    amounts(
        b,
        one,
        "vehicles",
        [
            (
                "Raw stock, frames and assembly",
                f"{one['cars']} cars, including inspection",
                "steel frame_work assembly trial_checks",
            ),
            (
                "Wheelsets, suspension and brakes",
                f"{one['components']['Removable powered bogie']:,} bogies",
                "wheelset axlebox primary secondary brake_per_bogie",
            ),
            (
                "Drives and protection",
                f"{one['components']['Axle drive module']:,} powered axles",
                "motor_gear drive_module mounting_protection",
            ),
            (
                "Energy and charging",
                f"{one['pack_kwh']/1000:.1f} MWh plus service reserve",
                "traction_pack emergency thermal_and_fire sockets",
            ),
            (
                "Doors, controls and climate",
                f"{one['components']['Door opening and controller']:,} train door openings",
                "door control hvac",
            ),
            (
                "Shell, interior and connections",
                "Gangways, wiring and auxiliaries",
                "enclosure_interior couplers_gangways_recovery harness_cooling_auxiliaries",
            ),
            ("Spares", "First holding of components", "spares"),
        ],
    )
    b.p(
        f"Buy proven commercial parts where they meet the duty. Battery protection and cooling take the allowance to ${one['pack_usd_kwh']:,.0f}/kWh. The public lithium iron phosphate comparison of ${SOURCES['lfp_pack_usd_kwh']}/kWh covers packs across many applications.",
        10.7,
    )
    b.call(
        f"Each car includes two air conditioners for ${one['verification']['equipment']['hvac_usd_car']:,.0f} together. The example units fall short in the summer test. Obtain a fitted quotation before releasing the order."
    )
    b.p(
        f"Allow ${hardware['vehicles']['enclosure_interior']/one['cars']:,.0f} per car for skin, glazing, insulation, floor and fittings. Price {SOURCES['vehicle']['seats_per_car']} seats and two wheelchair places within that amount. Show how passengers board, move and evacuate.",
        10.7,
    )
    b.link("Read BloombergNEF’s 2026 battery price survey", SOURCES["packs"])
    link("Check equipment quantities and the basis of the battery allowance")

    page("Can the factory deliver in time?")
    m = one["manufacture"]
    n = two["manufacture"]
    peak = max(m["tools"], key=lambda t: t["workdays"])
    b.p(
        f"Reserve {one['hall_m2']:,} m² of production floor. Allow until month {first['hall']} to open the works, then {TIMING['ramp_months']} months to prepare for the first production run. Reserve {TIMING['prototype_checks_months']} months for witnessed checks before issuing any series release.",
        11.3,
    )
    plate(
        b,
        files,
        BASE + "assembly.webp",
        "Assembly concept illustration",
        [
            (money(one["factory_m"]), "Hall, tools and prototype"),
            (money(engine["machine_hire_m"]), "Hire within the train bill"),
            (f"{num(m['direct_hours'])} hours", "Assembly including frame labour"),
        ],
    )
    b.table(
        ["Production test", "Order 1", "Order 2 addition"],
        [
            ["Cars to complete", str(one["cars"]), str(two["cars"])],
            ["Assembly bays added", str(one["new_bays"]), str(two["new_bays"])],
            [
                "Whole cars in the new bays",
                str(m["incremental_capacity"]),
                str(n["incremental_capacity"]),
            ],
            [
                "Production and last tests, months",
                *[
                    f"{item['series_start']:.1f} to {item['series_end']:.1f}"
                    for item in target
                ],
            ],
            [
                "Vehicle proving ends",
                *[f"Month {item['handover']['train proof']:.1f}" for item in target],
            ],
            ["Final inspection hours", num(m["final_checks"]), num(n["final_checks"])],
            [
                "Purchased tools and jigs",
                money(engine["machinery_and_jigs_m"]),
                money(two["resources"]["machinery_and_jigs_m"]),
            ],
        ],
        [230, 130, 149],
        20.6,
        10.0,
    )
    b.h("Where the programme is tight")
    b.p(
        f"At {LAND['assembly_days_per_car']} productive days per car and {LAND['utilisation']:.0%} utilisation, allow {m['per_bay']} whole cars per bay over two years. Order 2 needs one earlier bay plus finishing equipment. The busiest first-order operation uses {peak['workdays']} of {m['days']} available days. Allow {m['extra_days']} more days for final inspections and train tests. Prove equipment release during the first proving run.",
        10.7,
    )
    b.call(
        f"At {prices['local_hall_iqd_m2']:,.0f} IQD/m² the hall is below the {prices['factory_permit_iqd_m2']:,.0f} IQD/m² implied by Baghdad factory permits. Ask for the floor, crane paths, services and test road in one quotation."
    )
    b.link(
        "See the Iraqi 2025 construction permit table for Baghdad",
        SOURCES["building_permits"],
    )
    b.link(
        "Cross-check against Iraqi estimates for completed buildings in 2024",
        SOURCES["completed"],
    )
    link("Compare the building allowances with Iraqi permit and completion records")

    page("Depots need more than parking space")
    b.p(
        f"Order 1 allows {money(one['depot_m'])} for {one['depots']} depots, plus {money(one['control_m'])} for control. Seek {num(one['depot_m2'])} m² of depot land and {one['approaches']} access tracks totalling {one['approach_m']/1000:.1f} km under the same concession.",
        11.5,
    )
    depot_plan(b, one)
    amounts(
        b,
        one,
        "depots_control",
        [
            (
                "Site preparation and services",
                f"{one['depots']} depot sites",
                "ground services",
            ),
            (
                "Workshops and equipment",
                f"{one['maintenance_bays']} bays in {num(one['workshop_m2'])} m²",
                "workshops workshop_kit",
            ),
            ("Stabling track", f"{one['sidings_m']/1000:.2f} km", "stabling"),
            (
                "Turnouts and approaches",
                f"{one['turnouts']} turnouts",
                "turnouts yard_access",
            ),
            ("Control and backup", f"{one['control_centres']} centre", "control"),
        ],
    )
    b.h("Where will the first trains be kept?")
    b.p(
        f"Secure the test road and safe access by month {first['starter_depot']}. Uniform deliveries could put {first['starter_sets']} sets on site before month {first['full_depot']}. Test the stabling layout, workshop shifts and isolation of damaged batteries. Confirm incident cover and the two rescue vehicles budgeted at {money(one['recovery_m'])} in the factory and recovery package.",
        10.8,
    )
    b.p(
        f"The workshops include {money(hardware['depots_control']['workshop_kit']/MILLION)} of equipment. Obtain priced lists for lifting jacks, wheel work, inspections, spares, fire response and maintenance vehicles.",
        10.7,
    )
    b.call(
        f"The workshop allows {prices['local_workshop_iqd_m2']:,.0f} IQD/m². Substituting local permit averages for just the hall and workshop uses {money(prices['building_allowance_change_m'])} more with allowances. That leaves {money(prices['remaining_room_m'])}."
    )
    link("Check the site assumptions and their limits against actual offers")

    page("Cranes, trucks and rail equipment")
    deck = engine["decks_usd"]
    q = one["quantities"]
    feed = order["delivery"]["feed"][0]
    b.p(
        f"For the first railway reserve {order['yards']} beam yards and {engine['moulds_in_use']} moulds. Two road teams work alongside a pair of launchers and flatbeds. Haulage and crane prices include operators. Check what the supplier will charge when a load has to wait.",
        11.1,
    )
    plate(
        b,
        files,
        ASSET + "viaduct-placement.jpg",
        "Earlier Baghdad lifting study",
        [
            (f"{q['loaded_beam_trips']:,}", "Loaded beam trips on public roads"),
            (f"{engine['haul_units']} low-loaders", "Concurrent transport allowance"),
            (
                f"{engine['launcher_machine_days']:,} days",
                "Days per equipment type, both fronts",
            ),
        ],
    )
    b.h("Inside the viaduct price")
    bar_rows(
        b,
        [
            ("Road cranes with shifts", deck["erection"] / MILLION),
            ("Road haul including return", deck["haul"] / MILLION),
            (
                "Launcher and flatbed hire",
                (deck["launcher_dry_use"] + deck["flatbed_dry_use"]) / MILLION,
            ),
            ("Launcher crews", deck["launcher_payroll"] / MILLION),
            ("Temporary track", deck["temporary_track"] / MILLION),
            (
                "Rail plant mobilisation",
                (deck["launcher_mobilisation"] + deck["flatbed_mobilisation"])
                / MILLION,
            ),
        ],
        fmt=money,
        step=22,
    )
    b.p(
        f"Check {num(q['ground_earth_m3'])} m³ of excavation and earthworks, {num(q['bored_m'])} m of additional boring and {q['held_m']/1000:.1f} km of held spans. Obtain cycle times for drills, concrete pumps and tipper trucks. Verify the four-hour local beam round trip, road closures, permits, rigging and insurance.",
        10.7,
    )
    b.p(
        f"Check who pays for road access. The bill allows {money((deck['road_occupation']+deck['terminal_street_access'])/MILLION)} for closures and terminal access. The {q['road_shift_bookings']:,} road shifts include work outside normal launch runs. Crane hire still uses a price per girder.",
        10.7,
    )
    b.call(
        f"Hold T03. The {feed['girder_width_m']:.1f} m load exceeds a {feed['clear_channel_m']:.1f} m clear channel. Mean transporter axle load is {feed['mean_axle_t']:.2f} t against a {feed['operating_max_axle_t']:.2f} t reference. Check a cradle and axle groups or reprice road delivery."
    )
    link("Check girder sections and equipment bookings", "construction.csv")

    page("How much labour is in the estimate?")
    h = engine["hours"]
    tr = engine["track"]
    op = engine["operating"]
    wage = engine["rates_usd_h"]
    b.p(
        f"Trace {engine['identified_hours']/1e6:.2f} million hours in construction and trains. Bought rails and fasteners contain another {(tr['rail_hours']+tr['fastener_hours'])/1e6:.2f} million processing hours. Several suppliers still need to show how many people they will use.",
        11.2,
    )
    b.table(
        ["Order 1", "Person-hours", "Where the cost sits"],
        [
            ["Casting", num(h["casting"]), "Beam fabrication"],
            [
                "Launcher shifts",
                num(h["launch"]),
                money(deck["launcher_payroll"] / MILLION) + " crew pay",
            ],
            ["Road erection and haul", num(h["road_and_haul"]), "Operated plant"],
            ["Standard supports", num(h["support"]), "Site works"],
            ["Ground works and crossings", num(h["ground"]), "Civil work rates"],
            ["Track installation", num(h["permanent_track"]), "Rate per track metre"],
            [
                "Frame and remaining assembly",
                num(h["frame"] + h["finishing"]),
                "Train price",
            ],
            ["Final vehicle inspection", num(h["final_test"]), "Separate test hours"],
        ],
        [203, 111, 195],
        21.8,
        10.1,
    )
    b.h("Test pay and cover before committing")
    b.p(
        f"The bill identifies {money(engine['explicit_payroll_m'])} in launcher, track and train production pay. The full wage bill is unknown. At {FX:,} IQD per dollar, Baghdad skilled day pay converts to ${wage['skilled']:.2f}/h over eight hours. Frames allow ${wage['frame']:.2f}/h and finishing ${wage['finishing']:.2f}/h. Confirm overtime, leave and employer costs.",
        10.7,
    )
    b.p(
        f"A ten-person civil crew for {check['days_per_front']} shifts per platform implies {money(check['stations_m'])} in basic wages across Order 1. Check site labour, lifts and electrical trades inside each installed price. Separate training and trial duties from regular payroll.",
        10.7,
    )
    b.h("Who keeps a driverless railway running?")
    b.p(
        f"Cover every shift with {op['security_fte']} security, {op['controller_fte']} control, {op['response_fte']} response and {op['admin_fte']} administration full-time equivalents. Add {num(op['car_hours']+op['station_hours'])} hours of vehicle and station support. Identifiable annual pay is {money(op['identifiable_pay_m'])} inside {money(op['annual_m'])} of operations before renewals. Shop staff belong to a separate trading account.",
        10.7,
    )
    b.call(
        f"Each extra dollar an hour across the recorded construction and train hours costs {money(engine['one_dollar_hour_change_m'])} at unchanged productivity. Reprice only the work affected."
    )
    b.link(
        "See Baghdad daily wages in the October 2026 Iraqi statistics",
        SOURCES["market"],
    )
    link("Trace hours by order and distinguish annual operations", "labour.csv")

    cost_pages.pages(b, page, link, one, two)
    page("What to agree before a construction order")
    b.p(
        f"Keep the first order viable even if the second investor never joins. The first subscriber proposes $200m. Other investors must commit {money(stages['full']['facilities'][0]['partner'])} for that order, with two lenders covering the balance.",
        11.4,
    )
    b.h("What each partner must return")
    for label, message in [
        (
            "The Iraqi authorities",
            "Confirm the alignment, rights for 35 years, factory and depot titles, stations, utilities and commercial boundaries. Agree who funds each diversion and how the assets return.",
        ),
        (
            "The contractors",
            f"Quote stations, junctions, roads, lifting crews, test equipment, site insurance and commissioning. The {money(bill['testing'])} test allowance must cover defined trials. Six months of the initial operating roster alone would take {money(check['trial_pay_m'])}.",
        ),
        (
            "The vehicle and equipment suppliers",
            f"Price standby, fuel and service vehicles. One pickup for each station front, track crew, yard, depot and assembly campus implies {first['site_pickups']} vehicles or {money(first['field_vehicle_test_m'])} at one Baghdad asking price. Deduct anything already supplied.",
        ),
        (
            "The UK partner and lenders",
            "Document UK content and eligibility line by line. Request terms for buyer credit on eligible exports and separate local lending. Obtain actual premiums, security, draw dates and foreign exchange arrangements.",
        ),
    ]:
        b.txt(43, b.y + 11, label, 10.9, INK, True)
        b.y += 16
        b.p(message, 10.6)
    b.h("Test the price against the cash available")
    b.p(
        f"At 3% annual construction escalation, the orders rise to {money(audit['cash']['build inflation']['orders'][0]['total'])} and {money(audit['cash']['build inflation']['orders'][1]['total'])}. The shorter programme also exceeds both limits under that test. Fix the price, adjust the scope or raise the difference before starting work.",
        10.6,
    )
    b.call(
        "Authorise surveys and matching bids. Withhold construction until the price, access, independent safety case and full financing are in place."
    )
    link("Open the quantity checks, sources and returns required from suppliers")
    link("Download the interactive quote check for offline use", "Quote-check.html")
    link("See the financing scenarios and rejected options", "tests.csv")
    b.link(
        "Check the example pickup advertisement, a single asking price",
        SOURCES["pickup"],
    )
    if b.n - index != COUNT or b.y > 784:
        raise ValueError(("Delivery guide", b.n - index, b.y))
    b.control = False


def standalone(path, stages, files):
    b = Book(path, "Baghdad delivery and costs")
    if "review" in stages:
        from .reserve_pages import pages as current

        current(b, stages["review"], "chapter0")
    pages(b, stages, files, True)
    b.c.save()
