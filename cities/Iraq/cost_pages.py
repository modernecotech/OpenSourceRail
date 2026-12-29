"""Bidder's drawings and evidence checks in the delivery appendix."""

from .book import WHITE, INK, MIST, SEA, SLATE, GOLD, num
from .cost_reader import money, total, usd
from .delivery import SOURCES, MILLION
from . import factory as f
from .stage_chapter import BLUE, RUST

COUNT = 6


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


def range_chart(b, heading, rows, unit, limit=None):
    """Zero-based bars. Print values directly so colour is optional."""
    y = b.y
    height = 43 + len(rows) * 29
    b.box(43, y, 509, height, WHITE)
    b.txt(57, y + 18, heading.upper(), 9, SEA, True)
    maximum = max(v for _, v, _ in rows)
    for j, (caption, v, colour) in enumerate(rows):
        top = y + 31 + j * 29
        b.txt(57, top + 11, caption, 10.3, INK, True, width=183)
        b.box(246, top, 200, 13, MIST)
        b.box(246, top, 200 * v / maximum, 13, colour)
        b.txt(537, top + 11, unit(v), 10.5, INK, True, True)
    if limit is not None:
        b.box(246 + 200 * limit / maximum, y + 27, 1.2, height - 40, RUST)
    b.y += height + 13


def pages(b, page, link, one, two):
    a, other = (p["verification"] for p in (one, two))
    pier, beam, shafts = (a[k] for k in ("pier", "beam", "shafts"))
    works, trades, cash = (a[k] for k in ("works", "trades", "sensitivity"))
    e, field, kit, v = (
        SOURCES[k] for k in ("concrete", "site", "industrial", "vehicle")
    )
    baseline, weaker, soft = pier["route_trials"]
    lengths = beam["length_m"]
    materials = beam["material_usd"]
    area = one["hall_m2"]
    market = one["market"]
    p = one["components_usd"]
    count = b.n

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
    link(
        "Inspect the quantity calculations and individual unit prices", "unit-rates.csv"
    )

    page("What does one support cost?")
    b.p(
        f"Allow {usd(pier['usd_each'])} per shared support before bearings or additional shafts. The footing alone takes {pier['footing_m3']/baseline['concrete_m3']:.0%} of its concrete. Each position includes {pier['steel_t']/pier['count']:.2f} tonnes of reinforcement."
    )
    support(b, pier)
    b.table(
        ["Foundations and supports", "First order", "Additions"],
        [
            ["Shared route positions", num(pier["count"]), num(other["pier"]["count"])],
            [
                "Route ingredients and steel",
                total(pier["material_usd"]),
                total(other["pier"]["material_usd"]),
            ],
            [
                "Route site work",
                *[total(i["resources"]["decks_usd"]["supports"]) for i in (one, two)],
            ],
            [
                "Platform supports before drilling",
                *[total(i["shafts"]["platform_shallow_usd"]) for i in (a, other)],
            ],
            [
                "Extra shafts at pillars and platforms",
                *[
                    total(i["shafts"]["route_usd"] + i["shafts"]["platform_usd"])
                    for i in (a, other)
                ],
            ],
            [
                "Water crossing foundation premiums",
                *[
                    total(i["shafts"]["water_foundation_premium_usd"])
                    for i in (a, other)
                ],
            ],
            [
                "Identifiable support costs",
                *[total(i["shafts"]["identifiable_supports_usd"]) for i in (a, other)],
            ],
        ],
        [250, 134, 125],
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
    link(
        "Check the field allowances and shared deck material line", "package-costs.csv"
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
        f"If all {num(pier['count'])} supports needed the {weaker['kpa']} kPa footing, shared allowances would bring the increase to {money(outcome['installed_change_m'])}. That would put the order {money(-outcome['remaining_m'])} above its limit before extra field work. This test holds financing fixed. The map cannot tell how many sites would need the change.",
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
    link("Try the footing sensitivity in the offline quote checker", "Quote-check.html")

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

    page("Can the train factory open for $11 million?")
    hall = works["permit_hall_usd"]
    b.p(
        f"The first order provides {total(p['tooling_recovery']['hall'])} for a {num(area)} m² hall, {total(works['equipment_usd'])} for tools and jigs, and {total(p['tooling_recovery']['article'])} for prototype work. The resulting {money(one['factory_m'])} excludes rescue vehicles. Get a site price before asking investors to rely on it."
    )
    range_chart(
        b,
        "Hall alone at the same floor area    /    direct cost",
        [
            ("Railway building allowance", p["tooling_recovery"]["hall"], SEA),
            ("Baghdad factory permits", hall, BLUE),
            (
                "2024 completed estimates",
                area * market["completed_iqd_m2"] / f.FX,
                SLATE,
            ),
        ],
        total,
    )
    b.p(
        f"The {SOURCES['factories']} permitted factories combined are smaller than this hall. Their {market['factory_permit_iqd_m2']:,.0f} IQD/m² implies {total(works['permit_factory_usd'])} with our tools and prototype. Across {kit['factory_count']} factories in the reporting governorates the figure is {works['all_reporting_iqd_m2']:,.0f} IQD/m². Neither estimate prices a railway plant.",
        10.7,
    )
    b.p(
        f"For comparison a supplier lists steel and cladding for a workshop with crane provision at ${kit['kit_usd_m2'][0]} to ${kit['kit_usd_m2'][1]}/m² ex works. Ask separately about erection, freight, foundations, crane runways, power, fire systems and floor loading. The kit is only part of the building.",
        10.7,
    )
    b.h("The casting yards have a different job")
    duty = a["yard_duty"]
    peak = two["resources"]
    b.p(
        f"The first order includes {total(works['yard_direct_usd'])} for moulds and hardstand at {works['yards']} yards in civil works. Its {num(duty['shifts'])} paid shifts require {duty['mean_m3_h']:.1f} m³/h on average. One older {SOURCES['casting']['gross_m3_h']} m³/h placement service per yard would take at least {duty['at_reference_extra_shifts']} more shifts. Confirm sustained delivery into the moulds.",
        10.8,
    )
    b.p(
        f"The second order buys {other['works']['yards']} more yards. When work overlaps, reserve {peak['moulds_in_use']} moulds, {peak['casting_posts']} casting posts, {peak['drivers_day']} daytime drivers and {peak['drivers_afternoon']} afternoon drivers.",
        10.8,
    )
    b.call(
        f"If both factory and depot buildings follow Baghdad permit rates, funding rises by {money(market['building_allowance_change_m'])}. Only {money(market['remaining_room_m'])} remains at unchanged financing."
    )
    b.link(
        "Iraqi permit estimates  /  Table 16, new factories and workshops",
        SOURCES["building_permits"],
    )
    b.link("Compare the supply scope of a steel building kit for Iraq", kit["kit"])
    link("Review the equipment, labour and delivery checks")

    page("Power for the stations and cooling for trains")
    eq = a["equipment"]
    ac = a["cooling"]
    warm, hot = ac["summer"]
    b.p(
        f"The network power budget covers {one['pv_kw']/1000:.2f} MWp of solar and {eq['stationary_kwh']/1000:.3f} MWh of stationary batteries. Together they cost {money(one['build_m']['grid_charging_buffers'])}. Check the land, connections and standby supply for each site."
    )
    b.kpis(
        (f"{eq['pv_area_m2']/10000:.1f} ha", "Area allowed for solar"),
        (f"{eq['platform_m2']/10000:.1f} ha", "All platform footprints"),
        (f"{eq['platform_m2']/eq['pv_area_m2']:.1%}", "Share if fully covered"),
    )
    b.p(
        f"Even perfect use of the platform roofs would leave most of the array elsewhere. At each station the estimate uses {eq['station_design_load_kw']} kW during service. Obtain lighting, fire, lift rescue and local emergency power schedules. No dedicated station battery is specified.",
        10.7,
    )
    b.h("The roof units need a hot-weather test")
    range_chart(
        b,
        f"Cooling at {hot['ambient_c']}°C outdoors    /    {ac['occupants']} people    /    thermal kW",
        [
            ("Twelve 24 kW units", hot["trial_kw"], RUST),
            ("Required for a 26°C cabin", hot["required_kw"], INK),
            ("12 × 42 kW, projected", hot["electric_test_kw"], SEA),
        ],
        lambda x: f"{x:.1f} kW",
    )
    b.p(
        f"At {warm['ambient_c']}°C the {v['catalogue_kw_thermal']} kW catalogue example has only {warm['margin_kw']:.1f} kW to spare. At {hot['ambient_c']}°C it falls short by {-hot['margin_kw']:.1f} kW. Under the same heat reduction each unit needs at least {hot['min_rated_kw_per_unit']:.1f} kW nominal, before reserve. The {ac['hot_allowance_electric_kw']} kW battery allowance for electrical auxiliaries cannot establish thermal performance.",
        10.8,
    )
    b.p(
        f"The {usd(f.V['hvac'])} per unit is a purchasing target. The cited bus example needs a separate drive. Ask for an electric system with compressors, ducting, power conversion and filters. Check roof loads and access.",
        10.8,
    )
    b.call(
        "Obtain tested output in sun, dust and humidity at the actual door cycle. The larger bus unit is an example for an enquiry. Its fitted price is unknown."
    )
    b.link(
        "Inspect the Baghdad heat calculation and assumptions",
        "cities/Baghdad/engineering/simulation/passenger-guide.md",
    )
    b.link("Compare the TKT electric bus equipment data", v["electric_url"])
    link(
        "Check battery, air conditioning, interior and solar prices", "Quote-check.html"
    )
    if b.n - count != COUNT:
        raise ValueError("Check cost audit page count")
