"""Bidder's drawings and evidence checks in the delivery appendix."""

from .book import WHITE, INK, MIST, SEA, SLATE, GOLD, num
from .cost_reader import money, total, usd
from .delivery import SOURCES, MILLION
from . import factory as f
from .stage_chapter import BLUE, RUST

from math import fsum, isclose
from reportlab.lib.utils import ImageReader

from .inputs import ROOT
from .stage_publication import URL
from .visuals import ASSET

COUNT = 7


def girder(b, beam):
    """Show the shape and the two stages of stressing, without a strand layout."""
    y = b.y
    b.box(43, y, 509, 141, WHITE)
    b.txt(58, y + 20, "ONE TRACK    /    U SECTION", 9, SEA, True)
    x = 61
    b.box(x, y + 38, 176, 68, INK)
    b.box(x + 8.8, y + 38, 158.4, 57.44, WHITE)
    for centre in (x + 56, x + 120):
        b.box(centre - 9, y + 91, 18, 5, GOLD)
        b.box(centre - 2, y + 78, 4, 14, SLATE)
        b.box(centre - 6, y + 76, 12, 5, SLATE)
    b.txt(x + 117, y + 57, "3.60 m clear", 10, SLATE, True, True)
    b.txt(x, y + 126, "4.00 m wide   /   1.55 m deep", 10, INK, True)
    b.box(255, y + 12, 1, 116, MIST)
    b.txt(270, y + 20, "ONE PIECE    /    TWO OPERATIONS", 9, SEA, True)
    for row, (count, label, desc) in enumerate(
        (
            (beam["straight"], "straight strands", "Allow for lifting and transport"),
            (beam["profiled"], "profiled strands", "Stress and grout after placement"),
        )
    ):
        top = y + 34 + row * 49
        b.box(270, top, 38, 36, SEA if not row else BLUE)
        b.txt(278, top + 24, str(count), 18, WHITE, True)
        b.txt(320, top + 13, label, 12, INK, True)
        b.txt(320, top + 29, desc, 10, SLATE)
    b.y += 155


def support(b, pier):
    """Transverse view with a common scale below the bearing seats."""
    y = b.y
    trial = pier["route_trials"][0]
    b.box(43, y, 509, 215, WHITE)
    b.txt(56, y + 18, "TWO TRACKS    /    ONE SHARED SUPPORT", 9, SEA, True)
    x = 155
    scale = 15
    top = y + 58
    grade = top + scale * (pier["height_m"] + pier["cap_depth_m"])
    b.box(55, grade, 209, scale * trial["depth_m"] + 7, MIST)
    for dx in (-2.25, 2.25):
        u = x + dx * scale
        b.box(u - 30, top - 28, 60, 23, SLATE)
        b.box(u - 27, top - 28, 54, 19, WHITE)
        for side in (-1, 1):
            b.box(u + side * 21 - 4, top - 5, 8, 5, GOLD)
    sections = [
        (
            "Head",
            pier["cap_length_m"],
            pier["cap_depth_m"],
            pier["cap_m3"],
            SEA,
            f"{pier['cap_length_m']:.2f} × {pier['cap_width_m']:.2f} × {pier['cap_depth_m']:.2f} m",
        ),
        (
            "Pillar",
            pier["column_m"],
            pier["height_m"],
            pier["column_m3"],
            BLUE,
            f"{pier['column_m']:.2f} m square, {pier['height_m']:g} m tall",
        ),
        (
            "Footing",
            trial["width_m"],
            trial["depth_m"],
            pier["footing_m3"],
            INK,
            f"{trial['width_m']:.2f} m square, {trial['depth_m']:.2f} m deep",
        ),
    ]
    for name, width, depth, volume, colour, subtitle in sections:
        b.box(x - scale * width / 2, top, scale * width, scale * depth, colour)
        centre = top + scale * depth / 2
        start = x + scale * width / 2
        b.box(start, centre, 270 - start, 0.85, colour)
        b.txt(281, centre + 1, name, 12, colour, True)
        b.txt(537, centre + 1, f"{volume:.2f} m³", 12, colour, True, True)
        b.txt(281, centre + 15, subtitle, 10, SLATE)
        top += scale * depth
    b.y += 229


def ground_plan(b, p):
    """Show transverse intersection of footprints at one common chainage."""
    pier = p["verification"]["pier"]
    geometry = p["geometry"]
    base = pier["route_trials"][0]
    y = b.y
    b.box(43, y, 509, 172, WHITE)
    b.txt(
        56,
        y + 17,
        "LOOKING DOWN    /    IF THE FOUNDATIONS SHARE A LEVEL AND CHAINAGE",
        9,
        SEA,
        True,
    )
    x, cy, scale = 169, y + 91, 16
    base_half = base["width_m"] * scale / 2
    offset = pier["platform_column_offset_m"] * scale
    platform_half = scale * pier["platform_footing_width_m"] / 2
    b.box(x - base_half, cy - base_half, 2 * base_half, 2 * base_half, MIST)
    for sign in (-1, 1):
        rail = x + sign * geometry["station_pitch_m"] * scale / 2
        b.box(rail, cy - 52, 1.8, 104, SLATE)
        b.txt(rail - 11, cy + 66, "Track", 9, SLATE)
        mid = x + sign * offset
        b.box(
            mid - platform_half,
            cy - platform_half,
            platform_half * 2,
            platform_half * 2,
            GOLD,
        )
        b.box(
            x - base_half if sign < 0 else mid - platform_half,
            cy - platform_half,
            pier["transverse_overlap_m"] * scale,
            platform_half * 2,
            RUST,
        )
    b.box(x - 11, cy - 11, 22, 22, INK)
    for i, (label, colour) in enumerate(
        (
            ("Shared guideway pillar", INK),
            (f"{base['width_m']:.2f} m square route footing", MIST),
            ("Separate platform footings", GOLD),
            (f"{pier['transverse_overlap_m']:.3f} m overlap on each side", RUST),
        )
    ):
        b.box(290, y + 39 + i * 29, 14, 14, colour)
        b.txt(315, y + 50 + i * 29, label, 11, INK, True)
    b.y += 186


def civil(b, page, one):
    """Construction details inherited only where geometry and scope match."""
    a = one["verification"]
    pier, beam, shafts = (a[k] for k in ("pier", "beam", "shafts"))
    trades, cash = a["trades"], a["sensitivity"]
    e, field = SOURCES["concrete"], SOURCES["site"]
    baseline, weaker, soft = pier["route_trials"]
    lengths = beam["length_m"]
    materials = beam["material_usd"]
    page("What goes into a prestressed girder?")
    b.p(
        f"Allow {total(beam['subtotal_usd'])} for {num(beam['count'])} girders on the first three lines, including final stressing. That averages {usd(beam['mean_usd'])} per piece. Keep transport, lifting, bearings and casting beds separate."
    )
    girder(b, beam)
    b.table(
        ["First order", "Quantity or method", "Direct cost"],
        [
            [
                "Concrete ingredients",
                f"{num(beam['concrete_m3'])} m³ at {usd(a['mix']['usd_m3'])}",
                total(materials["concrete"]),
            ],
            [
                "Rebar and links",
                f"{num(beam['bar_t'])} tonnes",
                total(materials["bar"]),
            ],
            [
                "Prestressing strand",
                f"{num(beam['strand_t'])} tonnes",
                total(materials["strand"]),
            ],
            [
                "Fabrication",
                "Piece and volume allowance",
                total(beam["fabrication_usd"]),
            ],
            [
                "Final stressing",
                f"{beam['profiled_strand_m']/MILLION:.2f} million strand metres",
                total(beam["fixed_post_usd"] + beam["variable_post_usd"]),
            ],
        ],
        [182, 211, 116],
        22.5,
        10.2,
    )
    b.h("Is the concrete rate too low?")
    b.p(
        f"The {usd(a['mix']['usd_m3'])} pays for cement, sand and gravel. The full girder subtotal averages {usd(beam['usd_m3'])} per m³. It covers {num(lengths)} metres of stock including reserved spans, with an average length of {beam['mean_m']:.2f} m. A 20 m piece still governs lifting.",
        10.9,
    )
    b.p(
        f"The {usd(beam['strand_usd_t'])} strand allowance per tonne exceeds a Chinese port indication of ${e['strand_fob_usd_t'][0]} to ${e['strand_fob_usd_t'][1]}. Obtain delivered terms, certified steel and actual lengths with stressing tails. Several strands can share one duct.",
        10.8,
    )
    b.call(
        "The largest cost is fabrication. It scales from a 10 m box. Price a full U girder with a qualified mix, mould release, anchors, ducts, grout, testing and rejected casts."
    )
    b.link(
        "Iraqi market prices for cement, aggregates and bar",
        SOURCES["market"].split("#")[0] + "#page=1",
    )
    b.link("CINOVA  /  15.2 mm strand at the port of export", e["strand"])
    b.link(
        "Inspect the quantity calculations and individual unit prices",
        URL + "unit-rates.csv",
    )

    page("What does one support cost?")
    b.p(
        f"Allow {usd(pier['usd_each'])} per shared support before bearings or additional shafts. The footing alone takes {pier['footing_m3']/baseline['concrete_m3']:.0%} of its concrete. Each position includes {pier['steel_t']/pier['count']:.2f} tonnes of reinforcement."
    )
    support(b, pier)
    b.table(
        ["Foundations and supports", "Stage 1 direct costs"],
        [
            ["Shared route positions", num(pier["count"])],
            ["Route ingredients and steel", total(pier["material_usd"])],
            ["Route site work", total(one["resources"]["decks_usd"]["supports"])],
            [
                "Platform supports before drilling",
                total(shafts["platform_shallow_usd"]),
            ],
            [
                "Extra shafts at pillars and platforms",
                total(shafts["route_usd"] + shafts["platform_usd"]),
            ],
            [
                "Water crossing foundation premiums",
                total(shafts["water_foundation_premium_usd"]),
            ],
            ["Identifiable support costs", total(shafts["identifiable_supports_usd"])],
        ],
        [322, 187],
        22,
        10.4,
    )
    b.p(
        f"The first order also allows for {num(shafts['platform_columns'])} platform columns on their own footings and {num(shafts['platform_heads'])} platform heads. Across route supports, platform supports and shafts, the estimate carries {num(shafts['support_concrete_m3'])} m³ of concrete and {num(shafts['support_bar_t'])} tonnes of steel.",
        10.7,
    )
    b.call(
        "Count these amounts once. The material sits in the viaduct, platform and crossing accounts. The route works line alone leaves out most of the cost."
    )
    b.link(
        "Check the field allowances and shared deck material line",
        URL + "package-costs.csv",
    )

    page("Which ground can take that footing?")
    outcome = cash["weaker_ground"]
    b.p(
        f"The standard footing reaches {baseline['peak_kpa']:.1f} kPa against an assumed ground capacity of {baseline['kpa']} kPa. A 2024 mapping study reports {min(field['central_kpa'])} to {max(field['central_kpa'])} kPa in parts of central Baghdad. Take boreholes along the actual alignment and check settlement, groundwater, footing depth and load basis."
    )
    b.table(
        ["Ground trial", "Square side", "Depth", "Effect on first order"],
        [
            [
                f"{baseline['kpa']} kPa",
                f"{baseline['width_m']:.2f} m",
                f"{baseline['depth_m']:.2f} m",
                "Current allowance",
            ],
            [
                f"{weaker['kpa']} kPa",
                f"{weaker['width_m']:.2f} m",
                f"{weaker['depth_m']:.2f} m",
                f"+{total(weaker['material_change_usd'])} materials",
            ],
            [f"{soft['kpa']} kPa", "No fit", "Open", "New design and quote"],
        ],
        [124, 109, 73, 203],
        23,
        10.6,
    )
    b.p(
        f"If all {num(pier['count'])} supports needed the {weaker['kpa']} kPa footing, shared allowances would bring the increase to {money(outcome['installed_change_m'])}. This is an engineering sensitivity before extra field work, delivery premiums or financing. The map cannot tell how many sites would need the change.",
        10.9,
    )
    b.h("The station needs a coordinated foundation")
    ground_plan(b, one)
    issue = pier["wider_cap"]
    test = pier["wider_footing"]
    b.p(
        f"At {one['geometry']['station_pitch_m']:.2f} m track centres, widening only the head puts one edge in uplift and the other at {issue['peak_kpa']:.1f} kPa. A {test['width_m']:.2f} m footing meets the pressure test alone. Across {test['count']} positions this adds {total(test['material_change_usd'])} for the larger head and footing together. This replaces the earlier head-only estimate.",
        10.8,
    )
    b.call(
        "Check column locations, vertical levels and foundation spacing together. Price a combined foundation or relocate the supports before accepting an installed cost."
    )
    b.link("Read the Baghdad ground study and mapping limitations", field["ground"])
    b.link(
        "Test a footing price on the original component allowances",
        URL + "Quote-check.html",
    )

    page(f"What can a ${pier['field_usd_each']:,.0f} site allowance buy?")
    b.p(
        f"That is the site allowance per route position after {usd(pier['material_usd_each'])} for concrete ingredients and bar. Test what is left after three tasks. These local examples help define the bid. They carry different production methods from the railway."
    )
    b.table(
        ["Inside one field allowance", "Comparison", "Amount"],
        [
            [
                "Fix the reinforcing steel",
                f"{field['bar_iqd_t']:,} IQD/t",
                usd(trades["fixing_usd"]),
            ],
            [
                "Formwork for exposed faces",
                f"{num(pier['contact_m2'])} m² at {field['form_iqd_m2']:,} IQD/m²",
                usd(trades["forming_usd"]),
            ],
            [
                "Water, mix additions, plant and haul",
                f"{usd(trades['extra_mix_usd_m3'])}/m³",
                usd(trades["batch_and_delivery_usd"]),
            ],
            [
                "Left for all other site work",
                f"{usd(trades['remainder_usd_m3'])}/m³",
                usd(trades["remainder_each_usd"]),
            ],
        ],
        [214, 192, 103],
        24,
        10.1,
    )
    b.p(
        "The first two checks use housing interviews in central Iraq, including a roof formwork rate. The last uses selected costs from a C25 batching example. Obtain separate prices for excavation, water control, spoil, blinding, pumping, curing, reinstatement, supervision and profit.",
        10.7,
    )
    b.h("Count people on site and in the cage shop")
    b.p(
        f"At {field['bar_t_day']:g} tonnes a day for {field['crew']} people, steel fixing alone takes {trades['fixing_h']:.0f} person-hours. The schedule identifies {trades['listed_h']:.1f} paid hours per support. Prefabricated cages can move the work into the shop. Measure a complete cycle including handling before adding wages.",
        10.9,
    )
    b.h("What if deeper foundations are needed?")
    b.p(
        f"The allowance adds {shafts['route_shafts']} shafts along the route and {shafts['platform_shafts']} at stations. Each is {shafts['diameter_m']:g} m across and {shafts['length_m']} m long. Only about {f.LOCAL['civil_quantities']['affected_support_share']:.0%} of route supports get two shafts. The estimate keeps the original footing allowance too.",
        10.8,
    )
    b.p(
        f"An international contractor indication of ${field['pile_usd_m']}/m against {usd(shafts['usd_m'])}/m adds {money(cash['drilling']['installed_change_m'])} with project allowances at the same length. Another pair costs {usd(cash['per_extra_pair_usd'])} at that rate. Confirm casing, tax, testing and measured depth from working platform to toe.",
        10.8,
    )
    b.call(
        "The number of affected sites matters more than the quoted drilling rate. Test piles, design caps and deduct any replaced shallow work before setting a price."
    )
    b.link(
        "Open Civil Engineering Journal  /  Table 4, interview rates", field["study"]
    )
    b.link("IBAR  /  Iraqi batching and truck example", e["batch"])
    b.link("Fen Zemin  /  Indicative drilling rates outside Türkiye", field["piles"])


def amounts(b, data, direct, rows):
    """Every line in this package appears once."""
    if not isclose(fsum(data.values()) / MILLION, direct, abs_tol=1e-7):
        raise ValueError(
            ("Cost groups and direct price differ", direct, fsum(data.values()))
        )
    register = []
    used = []
    for label, quantity, keys in rows:
        selected = keys.split()
        used.extend(selected)
        register.append(
            [label, quantity, money(fsum(data[k] for k in selected) / MILLION)]
        )
    if sorted(used) != sorted(data):
        raise ValueError(("Check contents of package", used, sorted(data)))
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


def depot_plan(b):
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
    b.txt(435, y + 122, "Proving track", 10, INK, True)
    b.y += 181


def pages(b, stages, files, key):
    review = stages["review"]
    order = review["pair"][0]
    d = order["delivery"]
    works = order["rates"]["optimised"]["build"]
    base = stages["delivery"]["packages"][0]
    v = d["vehicle"]
    parts = v["prices"]["optimised"]["parts_usd"]
    st = d["stations"]
    support = base["verification"]
    if (
        any(order[k] != base[k] for k in ("assembly", "candidate", "evaluation"))
        or base["stations"] != st
        or base["components_usd"]["stations_access"] != d["station_usd"]
        or support["beam"]["count"] != d["quantities"]["budget_girders"]
        or support["pier"]["count"] != d["foundation"]["route_supports"]
        or v["fleet"] != order["fleet"]
        or v["cars"] != order["cars"]
        or not isclose(base["build_m"]["elevated_civil"], works["elevated_civil"])
    ):
        raise ValueError("Check Stage 1 civil, station, fleet and equipment quantities")
    start = b.n

    def page(title):
        b.page("Baghdad Stage 1   /   Construction and equipment", title)

    b.group("Delivery evidence", key)
    civil(b, page, base)
    g = base["geometry"]
    plan = order["programme_bid"]["station_plan"]
    page("What does a station cost?")
    b.p(
        f"Allow {money(works['stations_access'])} for {order['sites']} station sites. Each averages {money(works['stations_access']/order['sites'])} before shared systems, installation premiums and project allowances. Interchanges need several platforms.",
        11.4,
    )
    section(b, g)
    amounts(
        b,
        d["station_usd"],
        works["stations_access"],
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
        f"The platform panels include {money(plan['included_panel_handling_m'])} for casting and lifting. The parallel construction plan calls for {plan['tables']} casting tables. Verify transport, cutting, mobile cranes and safe storage.",
        10.6,
    )
    b.call(
        f"Include lifts, stairs, emergency lighting and fire systems. Escalators need a separate bid. Check access and evacuation during power cuts. Solar generation and batteries are priced in the shared power system."
    )
    b.link(
        "Cross-check the platform quantities and foundation allowances",
        URL + "DELIVERY.md",
    )
    page("What comes with a six-car train?")
    car = works["vehicles"] * MILLION / v["cars"]
    parts_cost = parts["vehicles"]
    kwh = d["supply"]["train"]["pack_kwh"] * v["fleet"]
    b.p(
        f"Order {v['fleet']} trains for the first three lines. The direct allowance is {money(works['vehicles'])}, or ${car:,.0f} per car including spare components. Site installation, factory equipment and testing have separate budgets.",
        11.4,
    )
    plate(
        b,
        files,
        ASSET + "train-exterior.jpg",
        "Baghdad assembly concept",
        [
            (money(works["vehicles"] / v["fleet"]), "Per six-car train"),
            (f"{v['cars']} cars", "Powered axles and automatic control"),
            ("700 places", "Nominal capacity per train"),
        ],
    )
    amounts(
        b,
        parts_cost,
        works["vehicles"],
        [
            (
                "Raw stock, frames and assembly",
                f"{v['cars']} cars, including inspection",
                "steel frame_work assembly trial_checks",
            ),
            (
                "Wheelsets, suspension and brakes",
                f"{v['components']['Removable powered bogie']:,} bogies",
                "wheelset axlebox primary secondary brake_per_bogie",
            ),
            (
                "Drives and protection",
                f"{v['components']['Axle drive module']:,} powered axles",
                "motor_gear drive_module mounting_protection",
            ),
            (
                "Energy and charging",
                f"{kwh/1000:.1f} MWh plus service reserve",
                "traction_pack emergency thermal_and_fire sockets",
            ),
            (
                "Doors, controls and climate",
                f"{v['components']['Door opening and controller']:,} train door openings",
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
        f"Allow ${parts_cost['enclosure_interior']/v['cars']:,.0f} per car for skin, glazing, insulation, floor and fittings. Include {SOURCES['vehicle']['seats_per_car']} seats and two wheelchair places. Check door opening, boarding and emergency escape.",
        10.7,
    )
    b.call(
        f"Two air conditioners share ${parts_cost['hvac']/v['cars']:,.0f} per car. The summer test on page 19 shows why a supplier must prove cooling performance and battery duty together."
    )
    b.p(
        f"Cells and pack protection, including cooling and fire systems, total {total(parts_cost['traction_pack']+parts_cost['thermal_and_fire'])}. Recheck supplier prices against the required cycle life, installation and safe isolation.",
        10.7,
    )
    b.link("Installed train costs and the other delivery packages", URL + "bills.csv")
    page("Where will trains be serviced?")
    r = review["cases"]["Order1"][review["preference"]]
    b.p(
        f"Plan {v['depots']} depots and one control centre. Allow {money(works['depots_control'])} before shared allowances. The depot and access routes need {(v['depot_m2']+v['approach_m2'])/10000:.2f} ha in total. Agree land and routes before placing orders.",
        11.2,
    )
    depot_plan(b)
    amounts(
        b,
        parts["depots_control"],
        works["depots_control"],
        [
            (
                "Ground and services",
                f"{num(v['depot_m2'])} m² before access",
                "ground services",
            ),
            ("Stabling", f"{v['storage_m']/1000:.2f} km of track", "stabling"),
            ("Junctions", f"{v['turnouts']} turnouts", "turnouts"),
            ("Depot access", f"{v['approaches']} connections", "yard_access"),
            ("Workshops", f"{num(v['workshop_m2'])} m²", "workshops"),
            (
                "Maintenance equipment",
                f"{v['maintenance_bays']} maintenance bays",
                "workshop_kit",
            ),
            ("Control centre", "Service supervision", "control"),
        ],
    )
    b.h("Reserve land for growth")
    b.p(
        f"Protect {(r['reserved_depot_m2']+r['reserved_access_m2'])/10000:.2f} ha including access for {r['land_sets']} trains. Later workshops and track would need a new order. Reassess the full Baghdad fleet separately. It would exceed this reservation.",
        11,
    )
    b.call(
        "Prove a safe route from each line to a working depot before taking fares. Simulate the morning departure sequence, failed trains, battery isolation, staff crossings, fire access and rescue moves."
    )
    b.link("Check land, equipment and expansion capacity", URL + "PRODUCTION.md")
    if b.n != start + COUNT:
        raise ValueError("Construction chapter length")
