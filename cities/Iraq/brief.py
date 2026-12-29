"""A single 30-page decision for Baghdad. These are also the first pages of the national book."""

from math import fsum, isclose

from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from .book import (
    Book,
    money,
    price,
    num,
    INK,
    SEA,
    SLATE,
    MIST,
    WHITE,
    GOLD,
    BRIEF_PAGES,
)
from . import (
    feeder_pages,
    reserve_pages,
    stage_chapter as work,
    starter as opening,
    raises,
)
from .visuals import image, BASE, bar_rows, station
from .stage_chapter import series_chart, BLUE, URL, contrast
from .stage_publication import view as stage_view
from .basemap import contexts
from .inputs import PROFILE
from .funding import ASSUMPTIONS
from .first_cash import D, O
from .capital import REQUEST, SEED
from .feeder_inputs import DUTY

COMPANY = "cities/Iraq/Iraqi-Railway-Company/"
DATA = "cities/Iraq/data/"
FIRST_RELEASE = REQUEST["development"]["Formation, legal advice and governance"]
EBRD = "https://www.ebrd.com/home/what-we-do/"
LOCAL_RULES = ASSUMPTIONS["references"]["local_costs"]


def links(b, *items):
    width = 509 / len(items)
    for j, (label, dest) in enumerate(items):
        left = 43 + j * width
        b.txt(left, b.y + 12, label, 10.2, SEA, True, width=width - 6)
        rect = (left, 824 - b.y, left + width - 2, 844 - b.y)
        if isinstance(dest, int):
            b.c.linkRect(label, f"page{dest}", rect, relative=0, thickness=0)
        else:
            from .book import REPO

            b.c.linkURL(
                dest if dest.startswith("https:") else REPO + dest, rect, thickness=0
            )
    b.y += 22


def bullet(b, n, heading, detail, fs=11):
    b.box(43, b.y, 30, 28, MIST)
    b.txt(50, b.y + 19, n, 12.2, SEA, True)
    b.txt(84, b.y + 12, heading, 12, INK, True, width=464)
    b.y += 18
    for line in simpleSplit(detail, "Helvetica", fs, 462):
        b.txt(84, b.y + fs, line, fs, INK)
        b.y += fs * 1.35
    b.y += 16


def brief(path, files, weights, first, view, stages):
    b = Book(path, "Baghdad Stage 1")
    pages(b, files, weights, first, view, stages)
    b.c.save()


def pages(b, files, weights, first, view, stages):
    review = stages["review"]
    a = review["pair"][0]
    s = a["programme_bid"]
    plan = review["alone"]
    (f,) = plan["facilities"]
    t = plan["terms"]
    yrs = plan["annual"]
    selected = review["cases"]["Order1"][review["preference"]]
    if not (
        first["cost_basis"]["stage"]["assembly"] == f["order"]
        and t["stages"] == 1
        and f["order"] == a["reserve_id"]
        and f["parent_assembly"] == a["assembly"]
        and isclose(f["installed"], fsum(a["rates"]["optimised"]["build"].values()))
        and isclose(
            f["total"],
            fsum(
                f[k]
                for k in (
                    "installed",
                    "seed",
                    "working",
                    "debt_reserve",
                    "interest",
                    "undrawn_fee",
                    "premium",
                    "fee",
                )
            ),
        )
        and isclose(
            f["total"], fsum(f[k] for k in ("anchor", "partner", "buyer", "bank"))
        )
        and t["subscriptions"] == "pro_rata"
        and isclose(yrs[0]["equity"], f["first_year_cash"])
        and isclose(f["first_year_cash"] + f["later_calls"], t["equity"])
        and isclose(plan["investors"]["all"]["paid"], t["equity"])
    ):
        raise ValueError(
            "The brief must match the first funded order and balance every source and use"
        )

    def group(title, key):
        b.group(title, key)
        b.navigation = "Baghdad   /   Stage 1   /   " + title

    def page(n, title):
        b.page("Baghdad Stage 1", title)
        if b.n != n:
            raise ValueError((b.n, n, title))

    group("Founding investment", "founding")
    page(1, "Iraqi Railway Company")
    b.p(
        "We invite investors to form a private Iraqi company to build and operate three connected rail lines in Baghdad under a 35-year concession.",
        13.2,
    )
    image(b, files, BASE + "hero-elevated-station.webp", 207)
    b.p("Proposed OpenSourceRail station in Baghdad. Concept illustration.", 9.5)
    b.kpis(
        (money(f["equity"]), "Equity to secure"),
        (money(f["first_year_cash"]), "First annual call"),
        (f"{t['irr']:.2%}", "Projected equity return"),
    )
    b.h("What investors would own")
    b.p(
        "Investors would buy shares in the Iraqi Railway Company. Passenger fares would pay for operations, future repairs and scheduled loan payments. Shareholders would receive their share of the cash left over.",
        11.7,
    )
    b.p(
        f"The railway needs {money(f['total'])} through opening. The plan seeks {money(f['bank']+f['buyer'])} in loans. Investors would commit the balance together and pay in four annual instalments. The projected annual return is before tax. Capital is at risk.",
        11.05,
    )
    b.call(
        f"The first decision is to authorise up to ${num(FIRST_RELEASE*1e6)} for legal and formation work within a {money(f['seed'])} development budget. The full investment depends on the concession, land, feasibility and signed finance agreements."
    )
    links(
        b,
        ("02    Buying shares", 2),
        ("03    Capital required", 3),
        ("30    First 90 days", 30),
    )

    stake(b, plan)
    page(3, "The investment at a glance")
    b.p(
        f"One company would operate {a['km']:.1f} km of railway, {a['sites']} stations and {selected['fleet']} trains. The proposed term includes construction. At expiry the railway would pass back to the authority under agreed conditions.",
        12.1,
    )
    b.h("What the company would buy")
    b.table(
        ["Through the opening of all three lines", "US$ millions"],
        [
            [
                "Installed railway, trains, depots, factory and power",
                money(f["installed"]),
            ],
            [
                "Formation, financing costs and cash reserves",
                money(f["total"] - f["installed"]),
            ],
            ["Total funding required", money(f["total"])],
        ],
        [360, 149],
        25.5,
        11.1,
    )
    b.h("How the company would raise the money")
    b.p(
        f"Seek {money(t['buyer'])} of UK-backed credit and {money(t['bank'])} from Iraqi lenders. That leaves {money(t['equity'])} for shareholders. Secure commitments before construction. No loan, concession or site is secured.",
        11.6,
    )
    b.h("Follow the investment")
    for j, (label, pg) in enumerate(
        (
            ("How shares and dividends work", 2),
            ("The route map, fares and passenger demand", 4),
            ("The concession, station businesses and train service", 9),
            ("Opening dates, depots and local manufacturing", 12),
            ("Costs, borrowing and yearly cash calls", 20),
            ("Debt repayments and shareholder dividends", 25),
            ("What could go wrong and the first 90 days", 27),
        )
    ):
        b.box(43, b.y, 509, 27, MIST if j % 2 else WHITE)
        b.txt(53, b.y + 18, label, 10.85, INK, True, width=421)
        b.txt(542, b.y + 18, f"{pg:02}", 11, SEA, True, True)
        b.c.linkRect(
            label,
            f"page{pg}",
            (43, 842 - b.y - 27, 552, 842 - b.y),
            relative=0,
            thickness=0,
        )
        b.y += 27
    b.y += 10
    b.link("Open the shareholder cash workbook", COMPANY + "Baghdad-capital.xlsx")

    group("Passengers and revenue", "public")
    page(4, "Three connected lines across Baghdad")
    b.p(
        f"T03 crosses both rings from Al Nasr Wal Salam to Khan Bani Saad. About {a['near']/1e6:.1f} million residents live within an 800 m walk of a proposed station.",
        11.4,
    )
    network = stage_view()
    net = network["geography"]["cases"]["extended"]["net"]
    if set(net["lines"]) != set(a["codes"]) or len(net["stations"]) != a["sites"]:
        raise ValueError("The Stage 1 map differs from the costed routes")
    b.map(network, list(contexts("Baghdad", files)))
    b.p(
        "Proposed routes. Streets and land uses © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.5,
    )
    b.table(
        ["Route", "Length", "Peak trains", "With spares", "First fares after"],
        [
            [
                r["line"],
                f"{r['km']:.1f} km",
                str(r["working"]),
                str(r["new_sets"]),
                f"Month {r['earn_month']}",
            ]
            for r in s["routes"]
        ]
        + [
            [
                "All three",
                f"{a['km']:.1f} km",
                str(selected["active"]),
                str(a["fleet"]),
                f"Month {max(r['earn_month'] for r in s['routes'])}",
            ]
        ],
        [105, 88, 96, 99, 121],
        20.4,
        10.25,
    )
    b.p(
        f"Plan {a['ground']:.1f} km at ground level, with protected crossings and no tunnels. Count months from financial close. Each opening depends on depot access and independent approval.",
        10.95,
    )
    b.p(
        f"At peak, {selected['active']} trains cover both directions and {selected['spare']} are kept in reserve. The three routes share stations. Count an interchange once, even when more than one service calls.",
        10.7,
    )

    links(
        b,
        ("05    Cost advantages", 5),
        ("11    Peak service", 11),
        ("12    Earliest opening dates", 12),
    )
    advantage(b, a, first, files)
    passenger_demand(b, a, plan, stages)
    feeder_pages.overview(b, *stages["feeders"], files)
    income(b, plan)
    group("Public agreement and operations", "concession")
    partnership(b, review)
    operation(b, review)
    capacity(b, a, review)
    group("Delivery and operations", "delivery")
    page(12, "When could fare collection begin?")
    b.p(
        "Open T03 and M09 together, then M15. Build the factory, track and stations in parallel. Both rings depend on T03 for access to the outer depots.",
        11.6,
    )
    work.timeline(b, s)
    b.h("What could delay the first passenger?")
    b.p(
        f"Before releasing a line, prove its power, signalling, stations and trains together for six months. Provide a working interchange, safe depot access and time to correct defects. Resolve {num(s['held'])} structural bays held for review across the three routes.",
        11.2,
    )
    b.p(
        f"The budget includes {money(s['installed_addition_m'])} for concurrent work. Mobilise {s['fronts']} road work fronts, {s['yards']} casting yards, {s['track_teams']} track crews and {s['station_plan']['teams']} station teams. The company would pay for rework unless suppliers accept that risk. Waiting until the last train arrives to qualify the fleet could push full opening to month {max(r['wait_for_last'] for r in s['routes'])}.",
        10.9,
    )
    b.call(
        f"Early service could bring in {money(yrs[3]['receipts'])} before all three routes open. After operating costs and renewal savings, {money(yrs[3]['cfads'])} remains. The construction budget requires the full financing commitment even if those fares arrive on time."
    )
    links(
        b,
        ("13   Depot access", 13),
        ("16   Skilled crews", 16),
        ("Construction milestones", URL + "concurrent.csv"),
    )

    depots(b, review)
    page(14, f"A local factory for {a['fleet']} trains")
    work.factory_page(b, review)
    public_value(b, a, plan)
    page(16, "Pay skilled workers to stay")
    work.wages_page(b, review)
    page(17, "Electric trains without overhead lines")
    power(b, a, selected)
    retail(b, a, files)
    readiness(b, review)

    group("Costs and finance", "funding")
    page(20, "What the installed cost includes")
    work.bill(b, review)
    funding(b, f, t, yrs)
    industry(b, review, weights)
    lending(b, review)
    equity(b, plan)
    fares(b, plan)
    returns(b, plan)
    group("Risk and next steps", "decisions")
    page(27, "What could reduce the return?")
    work.sensitivity(b, review)
    page(28, "Baghdad SWOT and partner responsibilities")
    work.risks(b, review)
    governance(b, review)
    decision(b, plan)
    if b.n != BRIEF_PAGES or b.y > 784:
        raise ValueError(("Brief pagination", b.n, b.y))
    b.navigation = None


def partnership(b, review):
    """Use the Stage 1 proposal for public land, production and staffing decisions."""
    a = review["pair"][0]
    land = review["cases"]["Order1"][review["preference"]]
    scope = review["alone"]["facilities"][0]
    plant = a["delivery"]["vehicle"]["works"]
    site = a["programme_bid"]
    power = a["delivery"]["supply"]
    b.page("Offer to the public authority", "What would Iraq grant and receive?")
    b.p(
        "Seek a 35-year concession with rent-free public sites for the term. Agree the parcels before ordering. Publish their public value, hear claims and compensate affected residents and traders. Return the railway and land in agreed condition.",
        11.2,
    )
    b.table(
        ["Stage 1 site search", "Provision to verify"],
        [
            [
                "Corridor, access and interchanges",
                f"{a['km']:.1f} km and {a['sites']} stations",
            ],
            [
                f"{land['depots']} depots and connections",
                f"{site['depot_access']['land_m2']/1e4:.2f} ha at opening",
            ],
            [
                "Depot land including expansion",
                f"{(land['reserved_depot_m2']+land['reserved_access_m2'])/1e4:.2f} ha for {land['land_sets']} trains",
            ],
            [
                "Train works and separate proving strip",
                f"{land['factory_land_m2']/1e4:.1f} ha including reserve",
            ],
            [
                f"{site['yards']} construction yards",
                f"{site['land_m2']/1e4:.1f} ha during construction",
            ],
            ["Solar collection", f"{land['solar_area_ha']:.1f} ha of panel area"],
        ],
        [254, 255],
        23,
        10,
    )
    b.p(
        "Solar area may overlap station roofs, the factory or railway land. Survey shade, access and cleaning before assigning extra sites. Protect accessible entrances, utilities, evacuation routes and public streets before allocating retail space.",
        10.7,
    )
    b.h("How the parties would share risk")
    b.p(
        "Government would settle title and coordinate utility diversions. It could tender crossings or other public works separately. Value any contribution once and deduct the same scope from the company’s bill. No such contribution funds the return shown here.",
        10.7,
    )
    b.p(
        "The company takes construction, maintenance and agreed demand risks. Give the authority access to operating data, passenger complaints and maintenance records. Set fare limits and service standards. Value any guarantees and cap public exposure.",
        10.7,
    )
    b.call(
        "Agree handback inspections, remedies, termination and lender intervention before a bid. Keep fare decisions and safety oversight independent of any public shareholding."
    )
    b.link(
        "World Bank   /   Financing a public-private partnership",
        "https://ppp.worldbank.org/finance-structures-ppp",
    )


def industry(b, review, weights):
    """Use the Stage 1 proposal for public land, production and staffing decisions."""
    a = review["pair"][0]
    land = review["cases"]["Order1"][review["preference"]]
    scope = review["alone"]["facilities"][0]
    plant = a["delivery"]["vehicle"]["works"]
    site = a["programme_bid"]
    power = a["delivery"]["supply"]
    b.page("Industry and skills", "What would Iraq make locally?")
    b.p(
        f"The Iraqi company would ask its UK OpenSourceRail partner to coordinate design, training and purchasing. Seek {money(scope['uk'])} of UK content and {money(scope['contract']-scope['uk'])} from other suppliers. Separate direct Iraqi purchases for UKEF review.",
        11,
    )
    opening.origin_table(b, scope["contract"], weights)
    b.h("Build a national skill base in stages")
    b.p(
        f"Start with civil components and on-site assembly. Train crews to inspect welds, install systems and diagnose batteries. Make the {a['cars']} first-order cars in repeat batches. Match each part to its drawing, test record, warranty and repair instructions.",
        10.7,
    )
    b.p(
        "Share the gauges, drawings, inspection records and repair specifications with other governorates. Require each new concession to pay for the capacity it uses. Give local suppliers a route to qualify parts and compete for overhaul work.",
        10.7,
    )
    b.call(
        f"Request an itemised factory offer. The estimate allows {money(plant['bill']['direct_m'])} for the works before the additional payroll and project allowances. Confirm foundations, installation, tools, test equipment and energy."
    )
    links(
        b,
        ("Equipment and installation", URL + "plant-order.csv"),
        ("UK sourcing rules", ASSUMPTIONS["references"]["origin"]),
        ("23   The loan request", 23),
    )


def operation(b, review):
    from .comparison import EXAMPLES

    b.page("Operating after 2030", "Who helps passengers at the station?")
    b.p(
        "The Iraqi operator would run trains without a driver on protected track. A control centre would supervise the service. Platform doors, gates and electronic monitoring would support station staff.",
        12,
    )
    station(b)
    b.h("Staff the service around the passenger")
    b.p(
        "Design driverless trains for protected track. Use gates and electronic supervision with one security officer on duty per station. Roster relief, passenger assistance, controllers, maintainers and mobile response separately. AI could prepare orders, payroll and defect reports. People approve safety decisions and recovery.",
        10.5,
    )
    b.h("Keep the trading margin and take the trading risk")
    b.p(
        "Operate a small shop with groceries, coffee and hot sandwiches at each station. Use automated checkout and one shop worker on duty. Extend opening only where safe. Operate suitable businesses under viaducts, let some units and sell advertising rights. Count stocking, staff, waste, utilities and security before margins.",
        10.5,
    )
    b.call(
        "Stage 1 relies on fare income alone. Start with a 24-hour store at a busy interchange and at a quieter stop. Deduct stock, waste, power, labour, security and maintenance before counting any trading profit."
    )
    b.p(
        "Set response times for medical help, a stalled train or loss of radio. Confirm that the duty roster includes breaks, leave and training. A single on-duty post can require several employees.",
        11,
    )
    b.link("Example of railway-run businesses at Tokyo Metro", EXAMPLES[-1][-1])


def passenger_demand(b, a, plan, stages):
    t = plan["terms"]
    lead = feeder_pages.find(
        stages["feeders"][0]["stages"],
        network="Order1",
        roads=feeder_pages.TRAVEL,
        plan="Single",
    )
    walk = a["boarding"]["paid"]
    near = a["near"]
    farther = a["reached"] - near
    weighted = near + farther * O["outer_walk_weight"]
    if not (
        isclose(
            walk,
            weighted
            * D["journeys"]
            * O["illustrative_capture"]
            * PROFILE["collection_fraction"],
            rel_tol=1e-6,
        )
        and isclose(walk + lead["new_paid"], t["daily"])
    ):
        raise ValueError("Walk and feeder figures differ from the fares account")
    b.page("Passenger demand", "Would people pay for the journey?")
    b.kpis(
        (num(t["daily"]), "Paid trips / mature day"),
        (price(t["ticket"]), "Average collected fare"),
        (str(raises.DAYS), "Equivalent days / year"),
    )
    b.p(
        "Count a return journey as two trips. A change of train during a single journey creates another boarding, but the passenger pays once. Check the estimate against ordinary weekdays, weekends and busy events.",
        11.6,
    )
    b.h("How the estimate was built")
    b.table(
        ["One daily market across the three routes", "Estimate"],
        [
            ["Residents within an 800 m walk", num(near)],
            ["Additional residents from 800 m to 1.3 km", num(farther)],
            [
                f"Potential users with the outer group weighted at {O['outer_walk_weight']:.0%}",
                num(weighted),
            ],
            [
                f"All travel at {D['journeys']:g} journeys per potential user",
                num(weighted * D["journeys"]),
            ],
            [
                f"Walk to rail at {O['illustrative_capture']:.0%} uptake and {PROFILE['collection_fraction']:.0%} collection",
                num(walk),
            ],
            ["Additional paid rail trips using minibuses", num(lead["new_paid"])],
            ["Total at maturity including feeder trips", num(t["daily"])],
        ],
        [369, 140],
        24,
        10.3,
    )
    b.p(
        "The map estimates access. The share choosing rail and the fare they will pay are assumptions. Count households once where station walks overlap. Check the most crowded hour separately on page 11.",
        10.9,
    )
    b.h("Compare a month of travel")
    b.p(
        f"At {price(t['ticket'])}, a commuter making two paid trips on 22 working days would spend {price(t['ticket']*44)} a month. Ask families to compare that with their actual bus, car and taxi costs including connections, waiting and walking.",
        11.2,
    )
    b.call(
        "Negotiate reduced fares for students and low-income riders. Identify who would pay the difference before relying on a discount or public payment."
    )
    links(b, ("07   Feeder assumptions", 7), ("25   Revenue and debt payments", 25))


def capacity(b, a, review):
    rows = [
        r
        for r in review["tables"]["lines"]
        if r["network"] == "Order1" and r["configuration"] == review["preference"]
    ]
    base = review["cases"]["Order1"][review["preference"]]
    busy = max(rows, key=lambda x: x["initial_peak"])
    if (
        sum(x["working"] for x in rows) != base["active"]
        or base["active"] + base["spare"] != a["fleet"]
    ):
        raise ValueError("Train assignments do not cover the service")
    b.page("Train service", "How often would a train arrive?")
    b.kpis(
        (f"{a['interval']/60:g} min", "Peak interval"),
        (str(base["active"]), "Trains working both ways"),
        (str(base["spare"]), "Additional trains"),
    )
    b.p(
        f"The two rings run clockwise and anticlockwise. On T03, trains turn and return. The working fleet includes both directions. The proposed {O['places']}-place train has six cars and allows standing. Confirm the layout, boarding time and accessible spaces with passengers.",
        11.5,
    )
    b.table(
        ["Peak hour", "Trains in use", "Departures¹", "Passengers¹", "Planning limit¹"],
        [
            [
                r["line"],
                r["working"],
                r["tph"],
                num(r["initial_peak"]),
                num(r["initial_usable"]),
            ]
            for r in rows
        ],
        [106, 95, 97, 101, 110],
        27,
        10.3,
    )
    b.p(
        f"¹ One direction on the busiest section of each route. The calculation allows {O['usage']:.0%} of nominal places and {O['availability']:.0%} availability. Daily journeys describe the whole day and both directions.",
        10.45,
    )
    b.h("The busiest section sets the limit")
    bar_rows(
        b,
        [
            ("Expected peak", busy["initial_peak"]),
            ("Usable places", busy["initial_usable"]),
            ("Demand up 20%", busy["stress_peak"]),
        ],
        num,
    )
    b.p(
        f"On {busy['line']}, projected demand is {busy['initial_fraction']:.0%} of usable capacity. With 20% growth, about {num(busy['capacity_shortfall'])} passengers an hour could be left waiting. Accommodating that demand could require {busy['growth_required_tph']} departures per hour, subject to charging and station capacity.",
        11,
    )
    b.call(
        "A spare train can replace a failed one. More trains per hour also require clear tracks, working chargers and enough platform space."
    )
    b.link("Capacity and missed-departure checks", URL + "lines.csv")


def power(b, a, selected):
    from .visuals import train_diagram

    supply = a["delivery"]["supply"]
    train = supply["train"]
    grid = a["programme_bid"]["depot_access"]["grid_gwh"]
    load = selected["load_gwh"]
    adjustment = load / (load + grid)
    train_diagram(
        b,
        dict(
            supply, max_face_kw=max(x["kw_per_face"] for x in supply["lines"].values())
        ),
    )
    b.p(
        f"Each six-car train carries {num(train['pack_kwh'])} kWh of traction batteries. Charge while the train stands and disconnect before movement. The Iraqi design avoids overhead wires and pantographs. Emergency power remains separate.",
        11.6,
    )
    b.table(
        ["Planned supply and storage", "Stage 1"],
        [
            ["Locations equipped to charge trains", num(selected["stations_charged"])],
            ["Charging positions with a standby module", num(selected["faces"])],
            ["Solar panel capacity", f"{selected['pv_mwp']:.1f} MWp"],
            ["Stationary batteries", f"{selected['stationary_mwh']:.1f} MWh"],
            [
                "Annual solar share in the model",
                f"{selected['normal_share']*adjustment:.1%}",
            ],
            [
                "Solar share if production falls by a quarter",
                f"{selected['degraded_share']*adjustment:.1%}",
            ],
        ],
        [337, 172],
        23.5,
        10.5,
    )
    b.p(
        "The grid supplies the balance. The estimate charges empty journeys to the grid. Confirm roof area, dust and cleaning costs, battery life and local electricity supply before ordering.",
        10.9,
    )
    b.call(
        f"The expected solar share is an annual average. The company must also prove that occupied trains can reach safety during a power cut. The operating conditions are on page 19."
    )
    b.link("Hourly electricity balance", URL + "hourly.csv")


def funding(b, f, t, yrs):
    b.page("Stage 1 funding", "How much money must be raised?")
    b.p(
        "Start with the cost of opening the railway. Add the financing costs and cash reserves. Subtract the loans the company could support. Shareholders must commit the balance.",
        11.9,
    )
    extra = f["total"] - f["installed"]
    b.kpis(
        (money(f["installed"]), "Installed railway"),
        (money(extra), "Finance, cash and setup"),
        (money(f["total"]), "Total to raise"),
    )
    b.h("Who would provide the money?")
    parts = [
        ("All shareholders", f["equity"], SEA),
        ("UK-backed bank loan", f["buyer"], BLUE),
        ("Iraqi bank group", f["bank"], INK),
    ]
    x = 43
    for k, v, c in parts:
        w = v / f["total"] * 509
        b.box(x, b.y, w, 27, c)
        label = f"{v/f['total']:.1%}"
        b.txt(
            x + w / 2 - stringWidth(label, "Helvetica-Bold", 10) / 2,
            b.y + 17.5,
            label,
            10,
            INK if c == GOLD else WHITE,
            True,
        )
        x += w
    b.y += 42
    for k, v, c in parts:
        b.box(48, b.y + 2, 8, 8, c)
        b.txt(66, b.y + 10, k, 10.65, INK, width=300)
        b.txt(542, b.y + 10, money(v), 10.9, INK, True, True)
        b.y += 19
    b.y += 6
    b.h("What sits above the construction estimate?")
    b.table(
        ["Additional funding", "Amount"],
        [
            ["Interest during construction", money(f["interest"])],
            [
                "Loan fees, guarantee premium and fees on undrawn loans",
                money(f["fee"] + f["premium"] + f["undrawn_fee"]),
            ],
            [
                "Debt reserve and working capital",
                money(f["debt_reserve"] + f["working"]),
            ],
            ["Formation and investigation", money(f["seed"])],
            ["Total above the installed cost", money(extra)],
        ],
        [383, 126],
        22.5,
        10.5,
    )
    b.p(
        f"The two loans would provide {money(f['buyer']+f['bank'])}. The difference is {money(f['equity'])} of equity, or {f['equity']/f['total']:.1%} of the amount required. All amounts are US dollars at the assumed dates.",
        11.25,
    )
    b.call(
        "Obtain lender offers before fixing the equity round. If the bank terms change, recalculate the borrowing, interest, reserve and share commitments together."
    )
    links(
        b,
        ("20   Installed costs", 20),
        ("24   Equity by year", 24),
        ("Sources and uses", URL + "facilities.csv"),
    )


def lending(b, review):
    from .reserve_funding import export_request

    plan = review["alone"]
    (f,) = plan["facilities"]
    scope = export_request(review["pair"][0], plan, contrast(review, trial="both"))
    share = raises.P["loan_share"]
    origin = ASSUMPTIONS["references"]
    b.page("Borrowing", f"What does the {share:.0%} loan cover?")
    b.p(
        f"A bank could lend {share:.0%} of the proposed {money(f['contract'])} export contract. That would cover {f['buyer']/f['installed']:.1%} of the installed railway. UK Export Finance (UKEF) could guarantee the lender. The Iraqi company would repay the loan.",
        11.8,
    )
    b.table(
        ["How we calculated the loan request", "Stage 1"],
        [
            ["Installed railway", money(f["installed"])],
            [
                "Less work outside this request, including civil works",
                money(f["local"]),
            ],
            ["Proposed export package for review", money(f["contract"])],
            [
                f"Buyer’s contribution from equity, {1-share:.0%} of the contract",
                money(f["deposit"]),
            ],
            [f"Bank loan, {share:.0%} of the contract", money(f["buyer"])],
        ],
        [373, 136],
        23.8,
        10.5,
    )
    b.p(
        f"We included parts of seven budgets, such as trains, power and design. Ask UKEF to review the list and any eligible Iraqi costs. The {money(f['deposit'])} buyer payment is already in the price.",
        11.1,
    )
    b.h(
        f"Together the loans cover {(f['buyer']+f['bank'])/f['installed']:.1%} of installed cost"
    )
    b.table(
        ["Proposed loan", "Principal", "Rate", "Repay over"],
        [
            [
                "UK-backed buyer credit",
                money(f["buyer"]),
                f"{raises.RATE:.1%}",
                f"{f['export_term']} years",
            ],
            [
                "Iraqi bank group",
                money(f["bank"]),
                f"{f['bank_rate']:.1%}",
                f"{raises.TERM} years",
            ],
        ],
        [216, 107, 86, 100],
        24,
        10.5,
    )
    b.p(
        "We assume payments start after all three lines open. Agree the dates, security and currency terms. Ask the European Bank for Reconstruction and Development (EBRD) to share the Iraqi loan. No lender has committed.",
        10.9,
    )
    b.call(
        f"One loan for {share:.0%} of the installed railway would mean borrowing {money(scope['principal'])}. On the UK terms, the first year’s payments would be {money(scope['service'])}. Fares after costs leave {money(scope['available'])}, or {money(scope['downside'])} with fewer passengers and less sun."
    )
    links(
        b,
        ("UK buyer credit", origin["buyer"]),
        ("Seven budgets", "cities/Iraq/FUNDING.md#which-purchases-count"),
        ("Local costs", LOCAL_RULES),
    )
    links(
        b,
        ("EBRD in Iraq", EBRD + "where-we-invest/iraq.html"),
        (
            "EBRD lending",
            EBRD + "products-and-services/ebrd-project-financing/loans.html",
        ),
        ("Iraq cover policy", origin["country"]),
    )


def equity(b, plan):
    (f,) = plan["facilities"]
    yrs = plan["annual"]
    b.page("Equity", "When do shareholders have to pay?")
    b.p(
        "Sign commitments for the entire equity amount at financial close. Pay only the following year’s requirement at each call. The plan reserves early fares for operation and dividends.",
        11.6,
    )
    schedule = [dict(r, debt=r["buyer_draw"] + r["bank_draw"]) for r in yrs[:4]]
    series_chart(
        b,
        schedule,
        ["equity", "debt"],
        ["Equity calls  /  USD millions", "Loans drawn  /  USD millions"],
        height=92,
    )
    b.table(
        ["Date", "Equity call", "For each 1%", "Cumulative equity"],
        [
            [
                "Close¹" if not i else f"Month {i*12}",
                money(row["equity"]),
                f"${row['equity']/100:,.2f}m",
                money(fsum(x["equity"] for x in yrs[: i + 1])),
            ]
            for i, row in enumerate(schedule)
        ],
        [121, 107, 129, 152],
        22.75,
        10.6,
    )
    b.p(
        f"¹ Year one includes the {money(f['seed'])} development budget. If already spent and credited to shares, the new cash due at close is {money(f['fresh_at_close'])}. Signing costs total {money(f['cash_at_close'])} including setup and the export deposit. Net cash needed reaches {money(f['first_quarter_cash'])} by quarter end. Both figures sit inside the year’s call.",
        10.95,
    )
    b.h("Why the second payment is larger")
    b.p(
        f"In year two, work rises to {money(yrs[1]['works'])}. Banks would draw only {money(schedule[1]['debt'])} against invoices that year. Investors must be ready to pay {money(yrs[1]['equity'])} at month 12.",
        11,
    )
    b.call(
        f"If suppliers are paid before banks reimburse the company, it may need up to {money(plan['terms']['temporary_shortfall'])} temporarily. Agree simultaneous payment or secure a separate credit line before ordering."
    )
    b.link("Quarterly payments and loan draws", URL + "quarterly.csv")


def fares(b, plan):
    t = plan["terms"]
    y = plan["annual"]
    r = y[4]
    quarter = min(
        (q for q in plan["quarterly"] if q["service"] > 0),
        key=lambda q: q["cfads"] / q["service"],
    )
    b.page("Operating cash", "Can the company repay its loans?")
    b.kpis(
        (money(r["receipts"]), "First full year of fares"),
        (money(r["service"]), "Principal and interest"),
        (f"{r['cover']:.3f}×", "Cash / debt payments"),
    )
    b.p(
        f"Year 5 is the first complete year with all three lines open. The model starts at {raises.P['ramp'][0]:.0%} of mature ridership. At {price(t['ticket'])} per paid journey, {r['trips_m']:.1f} million trips would produce {money(r['receipts'])}.",
        11.6,
    )
    b.table(
        ["US dollars, millions", "Year 5", "Year 6", "Year 7"],
        [
            [label, *[fmt(q[key]) for q in y[4:7]]]
            for label, key, fmt in (
                ("Fares received", "receipts", money),
                ("Less operating costs", "operating", money),
                ("Less money set aside for renewals", "provision", money),
                ("Cash available for loan payments", "cfads", money),
                ("Interest and principal due", "service", money),
                ("Debt service coverage", "cover", lambda x: f"{x:.3f}×"),
            )
        ],
        [220, 97, 96, 96],
        24.5,
        10.5,
    )
    b.h("What makes the first year critical")
    b.p(
        f"After expenses and renewals, {money(r['cfads'])} remains. For every dollar due to lenders, that leaves ${r['cover']:.2f}. At normal solar output, the {raises.MIN_COVER:.2f}× minimum requires about {num(t['threshold'])} daily paid trips at maturity.",
        11.1,
    )
    b.p(
        f"Cash gets tighter between fare collections and repayment dates. In quarter {quarter['q']}, {money(quarter['cfads'])} is available against {money(quarter['service'])} due. Keep working cash and lender reserves in place even when the annual figures look comfortable.",
        10.9,
    )
    b.call(
        f"Fares and costs rise {t['fares']:.0%} a year after full opening. Scheduled loan payments take a smaller share of rising receipts. If fares lag behind wages or the dollar strengthens, the margin could shrink."
    )
    b.link("Annual cash accounts for the 35-year term", URL + "annual.csv")


def returns(b, plan):
    (f,) = plan["facilities"]
    t = plan["terms"]
    y = plan["annual"]
    holders = plan["investors"]
    b.page("Shareholders", "Shareholder cash over time")
    b.p(
        "Contributions fall due at the start of each construction year. Dividends would be paid at the end of the year after loan payments, operations and reserves. The example uses one percentage point of ownership throughout.",
        11.8,
    )
    b.table(
        ["Year", "Total dividends", "Each 1% gets", "1% to date"],
        [
            [
                str(j),
                money(y[j - 1]["paid_out"]),
                f"${y[j-1]['paid_out']/100:,.2f}m",
                f"${fsum(k['paid_out'] for k in y[:j])/100:,.2f}m",
            ]
            for j in (5, 6, 7, 8, 9, 10, 20, 25, 35)
        ],
        [77, 152, 139, 141],
        23.2,
        10.65,
    )
    b.p(
        f"The last column adds nominal payments before tax. By year {holders['all']['payback_year']:.0f}, dividends could recover the ${f['equity']/100:,.2f}m paid per 1% stake. The last payment includes release of remaining reserves.",
        11.15,
    )
    b.h("What the return measures")
    b.p(
        f"The projected annual internal rate of return is {t['irr']:.2%}. It uses each scheduled equity payment and each dividend on its actual modelled date. Bank loans earn no shares. An investor following the same payment schedule would earn the same percentage on any stake.",
        11.2,
    )
    b.p(
        "The return starts at financial close. It credits approved development costs then. Money spent earlier is at risk for longer. Tax, currency conversion and additional calls could reduce the realised return.",
        10.95,
    )
    b.call(
        "No sale of land or future railway is assumed. Dividends depend on operating results and lender consent."
    )
    b.link(
        "Follow each year in the shareholder workbook", COMPANY + "Baghdad-capital.xlsx"
    )


def decision(b, plan):
    (f,) = plan["facilities"]
    b.page("Mandate", "What happens in the first 90 days?")
    b.p(
        "Give an Iraqi founding team a limited mandate to investigate Baghdad. Require an independent board, a register of interests and invoices before releasing further funds.",
        12,
    )
    bullet(
        b,
        "01",
        "Days 1 to 15    /    Founders",
        f"Check ownership and funding. Release up to ${num(FIRST_RELEASE*1e6)} for legal and governance work within the {money(SEED)} allowance. Separate the UK supply agreement from the Iraqi company’s equity.",
    )
    bullet(
        b,
        "02",
        "Days 16 to 30    /    City and transport teams",
        "Seek written access for all three lines. Map crossings, utilities and land for stations, depots and the factory. Compare bus alternatives and check the proposed 35-year land rights.",
    )
    bullet(
        b,
        "03",
        "Days 31 to 55    /    Passenger research",
        "Count riders by stop, time and direction. Ask households, schools and employers about prices and connections. Compare travel time and total price with existing services.",
    )
    bullet(
        b,
        "04",
        "Days 31 to 65    /    Suppliers and lenders",
        "Split invoices by UK, third-country and Iraqi origin. Ask UKEF which exports and local costs qualify and when repayments begin. Ask EBRD and Iraqi banks for written terms on rates, maturity, security, currency and construction risk.",
    )
    bullet(
        b,
        "05",
        "Days 66 to 80    /    Independent review",
        "Compare a concession with public delivery. Value land and guarantees. Review safety, demand, power reliability, delays, affordable fares and loan payments together.",
    )
    bullet(
        b,
        "06",
        "Days 81 to 90    /    Board and public authority",
        "Decide whether to fund detailed feasibility, revise the route or pause. Publish a summary, the conditions and the next spending limit. Give other concessions separate accounts.",
    )
    b.h("Before construction")
    b.p(
        f"Ask investors to indicate the share they can fund. Arrange {money(f['bank']+f['buyer'])} of debt on written terms, then sign equity commitments covering the remaining {money(f['equity'])}. Obtain proof of funds, a schedule of calls and a plan for overruns.",
        11.15,
    )
    b.call(
        "The first 90 days buy evidence for a decision. The board must separately approve the cost of detailed feasibility, the concession and the finance agreements."
    )
    links(
        b,
        ("03    Investment summary", 3),
        ("09    Land request", 9),
        ("23    Lender questions", 23),
    )


def stake(b, plan):
    t = plan["terms"]
    (f,) = plan["facilities"]
    y = plan["annual"]
    owner = plan["investors"]["all"]
    if not isclose(owner["paid"], fsum(x["equity"] for x in y)):
        raise ValueError("All investor payments must reach the offer")
    b.page("Founding investment", "What would each investor own?")
    b.p(
        "A shareholder would own part of the Iraqi operating company. Its principal asset would be the right to build, operate and earn income from Baghdad’s three lines. The government would retain the land.",
        12.2,
    )
    b.h("Each investor chooses a share")
    b.p(
        "The company would seek subscriptions from several investors. Each would pay the same percentage of every capital call and receive that percentage of any dividend. The table shows what one percentage point means.",
        11.4,
    )

    def small(v):
        return f"${v/100:,.2f}m"

    b.table(
        ["Stage 1", "All investors", "For each 1%"],
        [
            [label, money(v), small(v)]
            for label, v in (
                ("Equity commitment", f["equity"]),
                ("Included in the first year", f["first_year_cash"]),
                ("Due over the following three years", f["later_calls"]),
                ("Potential year 5 dividend", y[4]["paid_out"]),
            )
        ],
        [248, 139, 122],
        27,
        10.9,
    )
    b.p(
        "The 1% column is a way to calculate any stake. There is no minimum subscription in this proposal. Final ownership, voting rights and the share price require agreement.",
        11.15,
    )
    b.h("When could shareholders receive cash?")
    b.p(
        f"The company would retain early fares during construction. It could first pay a dividend in year 5. Cumulative dividends could recover the amount paid for shares in year {int(owner['payback_year'])}, before tax and without discounting.",
        11.65,
    )
    b.p(
        "The proposed term begins at financial close. At expiry the operator would hand the railway back in agreed condition. The projection includes no land sale or concession renewal.",
        11.05,
    )
    b.call(
        "Fewer passengers, higher costs or delays could stop dividends. Investors could lose the money they contribute."
    )
    links(
        b,
        ("08    First dividend", 8),
        ("26    Shareholder cash", 26),
        ("29    Raising equity", 29),
    )


def income(b, plan):
    t = plan["terms"]
    yrs = plan["annual"]
    y = yrs[4]
    held = yrs[3]["cfads"]
    surplus = y["cfads"] - y["service"]
    if not (
        isclose(surplus + held, y["paid_out"])
        and isclose(
            y["receipts"], y["operating"] + y["provision"] + y["service"] + surplus
        )
    ):
        raise ValueError("Trace fare receipts through the first distribution")
    b.page("Passenger revenue", "Where each fare goes")
    b.p(
        f"Year 5 would be the first full year with all three lines open. At {price(t['ticket'])} per paid journey, the company expects {y['trips_m']:.1f} million journeys and {money(y['receipts'])} of fares in that year.",
        12.25,
    )
    b.h(f"How the company would use a {price(t['ticket'])} fare in year 5")
    categories = [
        ("Running the service", y["operating"], SEA),
        ("Saving for replacements", y["provision"], BLUE),
        ("Paying principal and interest", y["service"], INK),
        ("Cash left for shareholders", surplus, GOLD),
    ]
    x = 43
    for label, amount, c in categories:
        width = 509 * amount / y["receipts"]
        b.box(x, b.y, width, 38, c)
        value = price(amount / y["trips_m"])
        b.txt(
            x + (width - stringWidth(value, "Helvetica-Bold", 12)) / 2,
            b.y + 23.5,
            value,
            12,
            INK if c == GOLD else WHITE,
            True,
        )
        x += width
    b.y += 51
    for label, amount, c in categories:
        b.box(43, b.y + 3, 12, 12, c)
        b.txt(68, b.y + 14, label, 11.4, INK, True)
        b.txt(545, b.y + 14, money(amount), 11.8, INK, True, True)
        b.y += 27
    b.y += 8
    b.p(
        "Running costs include train service, staff, power, maintenance and connecting minibuses. Separate savings pay for future equipment such as replacement batteries. Each amount is rounded independently.",
        10.9,
    )
    b.h("How the first dividend would be funded")
    b.p(
        f"Add {money(held)} retained from early service in year 4 to the {money(surplus)} left after year 5 payments. This gives {money(y['paid_out'])} for shareholders, or ${y['paid_out']/100:,.2f}m for each 1% holding.",
        11.7,
    )
    b.call(
        "The dividend assumes all scheduled payments and reserve requirements have been met. The forecast uses fares alone. Any profit from shops or advertising would be additional."
    )
    links(
        b,
        ("18    Shops and advertising", 18),
        ("25    Debt payments", 25),
        ("26    Dividends", 26),
    )


def public_value(b, a, plan):
    from .first_cash import OPEN

    b.page("Public benefit", "What a faster journey could mean")
    y = plan["terms"]
    daily = y["daily"]
    b.p(
        "A railway earns its place in the city if people can reach work, hospitals and schools more easily. Count the full trip, including the walk, minibus, waiting time and changes of train.",
        12.35,
    )
    b.h("Time returned to passengers")
    b.p(
        f"At {num(daily)} paid journeys per day over {raises.DAYS} equivalent days, even a small improvement affects many households. The figures below show what a measured saving would be worth in time.",
        11.65,
    )
    b.table(
        ["Time saved per trip", "Hours saved by passengers per year"],
        [
            [f"{v:g} minutes", num(daily * raises.DAYS * v / 60)]
            for v in OPEN["benefits"]["minutes_saved"]
        ],
        [210, 299],
        28,
        11.3,
    )
    b.h("What the authority should measure")
    bullet(
        b,
        "01",
        "Reliable access",
        "Compare peak and evening journey times against today’s buses, taxis and cars. Check step-free routes, shade and walking distances.",
    )
    bullet(
        b,
        "02",
        "Travel costs",
        "Compare actual household spending before and after opening. Agree who would pay for any fare discounts.",
    )
    bullet(
        b,
        "03",
        "Streets and employment",
        "Publish traffic counts, fuel use, local hiring and skills gained. Record construction disruption, loss of trade and access complaints.",
    )
    b.call(
        "The time values are examples. They contribute no cash to the shareholder return."
    )
    links(
        b,
        ("06    Passenger demand", 6),
        ("09    Public agreement", 9),
        ("16    Skilled work", 16),
    )


def depots(b, review):
    order = review["pair"][0]
    r = review["cases"]["Order1"][review["preference"]]
    v = order["delivery"]["vehicle"]
    access = order["programme_bid"]["depot_access"]
    from .cost_pages import depot_plan

    b.page("Land and access", "Where would the trains spend the night?")
    b.p(
        f"The company would build {v['depots']} depots beside the outer part of T03 towards Khan Bani Saad. Empty trains would use T03 to reach both rings.",
        12.1,
    )
    depot_plan(b)
    b.table(
        ["Provision in the operating plan", "Opening requirement"],
        [
            ["Space for the fleet", f"{v['fleet']} trains"],
            ["Stabling track", f"{v['storage_m']/1000:.2f} km"],
            ["Maintenance bays", str(v["maintenance_bays"])],
            ["Workshops", f"{v['workshop_m2']:,.0f} m²"],
            ["Land, including access", f"{access['land_m2']/10000:.2f} hectares"],
        ],
        [295, 214],
        23,
        10.85,
    )
    b.h("A condition for investing")
    b.p(
        "The budget allows for two depot tracks and a connection to each ring. The stations where passengers change trains need separate track connections for trains to do the same.",
        11.5,
    )
    b.call(
        "Neither site is secured. Confirm the land, junction cost and daily timetable for empty trains before releasing construction funds. A problem here could delay all three lines."
    )
    links(
        b,
        ("04    Route plan", 4),
        ("09    Land agreement", 9),
        ("12    Opening sequence", 12),
    )


def retail(b, a, files):
    b.page("Commercial rights", "A shop at each station")
    b.p(
        f"The railway would serve customers before and after their train journeys. With {a['sites']} stations, the company could buy in bulk, share kitchens and restock outlets along the routes.",
        12.4,
    )
    top = b.y
    b.box(43, top, 509, 134, INK)
    b.txt(56, top + 17, "ONE POSSIBLE STATION LAYOUT", 9.3, WHITE, True)
    for x, w, title, desc, c in (
        (0, 155, "Convenience store", "Groceries and essentials", SEA),
        (160, 153, "Coffee and food", "Hot sandwiches", BLUE),
        (318, 165, "Service point", "Tickets and assistance", WHITE),
    ):
        b.box(56 + x, top + 30, w, 56, c)
        col = INK if c == WHITE else WHITE
        b.txt(64 + x, top + 52, title, 11.2, col, True, width=w - 15)
        b.txt(64 + x, top + 70, desc, 9.6, col, width=w - 15)
    b.box(56, top + 96, 483, 24, GOLD)
    b.txt(
        67,
        top + 112,
        "Keep an accessible route clear between the street, gates and platforms",
        10,
        INK,
        True,
    )
    b.y += 150
    b.h("Which businesses would the railway run?")
    bullet(
        b,
        "01",
        "At stations",
        "Operate small stores and food counters. Use automated checkout with one person on duty, staffed relief and shared replenishment. Extend trading to 24 hours where sales cover the extra cost.",
    )
    bullet(
        b,
        "02",
        "Between stations",
        "Use suitable space beneath the viaduct for services the company can run profitably. Lease selected units to local businesses. Retain access for inspections, drainage and emergency vehicles.",
    )
    bullet(
        b,
        "03",
        "Advertising",
        "Sell approved space on stations and viaducts. Protect sight lines, residents and the character of each street. Agree rights and any revenue share with the authority.",
    )
    b.call(
        "Open outlets in stages. Deduct fit-out, inventory, wages, energy, waste and maintenance before counting profit. The Baghdad return assumes no commercial income."
    )
    links(
        b,
        ("08    Fare revenue", 8),
        ("09    Land rights", 9),
        ("10    Station staff", 10),
    )


def readiness(b, review):
    a = review["pair"][0]
    p = a["programme_bid"]
    b.page("Delivery risk", "What must be ready before fares begin?")
    b.p(
        "The first operating date drives the first dividend. The board should tie payments to independent evidence that the railway can open safely. Four items deserve particular attention.",
        12.3,
    )
    bullet(
        b,
        "01",
        "An accessible railway",
        f"Secure the depot sites and prove the train paths to them. Confirm ground conditions, utility diversions, station access and the {num(p['held'])} spans awaiting engineering review.",
        11.35,
    )
    bullet(
        b,
        "02",
        "A reliable electricity supply",
        "Solar power lowers purchases from the grid. The battery allowance cannot maintain the entire service through every two-hour outage. Agree a reduced service, passenger evacuation and backup power with the utility.",
        11.35,
    )
    bullet(
        b,
        "03",
        "Trains that can withstand the summer",
        "The proposed air conditioners fall short in the 48°C calculation. Require a supplier to demonstrate cooling on a loaded train, including stops with open doors. Update the price and power demand before ordering the fleet.",
        11.35,
    )
    bullet(
        b,
        "04",
        "Permission to carry passengers",
        "Demonstrate braking, doors, fire protection, rescue and accessible evacuation. Agree how an independent assessor and the authority will review each route before service.",
        11.35,
    )
    b.call(
        "Keep construction funds conditional. If a solution costs more, ask the board to approve the revised price, timetable and shareholder return together."
    )
    links(
        b,
        ("12    Opening dates", 12),
        ("20    Cost estimate", 20),
        ("27    Investment risk", 27),
    )


def governance(b, review):
    t = review["alone"]["terms"]
    b.page("Shareholder agreement", "How to secure the equity")
    (f,) = review["alone"]["facilities"]
    b.p(
        f"Seek subscriptions for {money(t['equity'])} from investors able to fund all four calls. Appoint a lead arranger and give each potential shareholder the same project information and cash schedule.",
        11.7,
    )
    bullet(
        b,
        "01",
        "Invite expressions of interest",
        "Approach Iraqi business groups, long-term infrastructure investors and operating partners. Record the share each could take, their conditions and proof of funds. Keep non-binding interest separate from commitments.",
        11.0,
    )
    bullet(
        b,
        "02",
        "Confirm the amount left for shareholders",
        f"Obtain written terms for both loans. If the proposed {money(f['bank'])} local loan changes, recalculate costs and size the equity round again. Record currency and guarantee requirements.",
        11.0,
    )
    bullet(
        b,
        "03",
        "Agree the shareholders’ terms",
        "Set the price, voting rights, dividend rules and limits on extra calls. Agree what happens if a shareholder misses a payment. Require independent approval of related-party purchases.",
        11.0,
    )
    bullet(
        b,
        "04",
        "Close only when the round is covered",
        f"Sign the concession, loan and subscription agreements together. Verify {money(f['first_year_cash'])} for the first year and enforceable commitments for {money(f['later_calls'])} to follow. Agree an exit process and a separate contingency facility.",
        11.0,
    )
    b.h("How to track the amount still to raise")
    b.p(
        f"Start with {money(t['equity'])}. Deduct only signed subscriptions that match the payment dates. For every 1% still open, find investors for ${t['equity']/100:.2f}m in total, including ${f['first_year_cash']/100:.2f}m for year one. Check each year separately before signing construction contracts.",
        11.0,
    )
    b.call(
        "The investment covers Baghdad Stage 1. Any extension or another city, including Central Euphrates, would need its own decision and funding. The return assumes no sale of development rights elsewhere."
    )
    links(
        b,
        ("02    Ownership", 2),
        ("24    Capital calls", 24),
        ("30    First 90 days", 30),
    )


def advantage(b, a, first, files):
    x = first["cost_basis"]["stage"]
    legacy = first["cost_basis"]["legacy_imported"]
    b.page("Manufacturing", "How OpenSourceRail cuts the cost of a railway")
    b.p(
        f"The Iraqi company would make and maintain trains locally. Combining the design of the tracks, vehicles, controls and factory gives an installed estimate of ${x['usd_m_per_km']:.2f} million per kilometre, including stations and trains.",
        12,
    )
    image(b, files, BASE + "viaduct-construction.webp", 135)
    b.p(
        "Concept for erecting standard beams. Site conditions determine lifting equipment and foundations.",
        9.5,
    )
    bullet(
        b,
        "01",
        "Repeat the civil works",
        f"Use common moulds for beams and platforms, with crews moving from one section to the next. Build {a['ground']:.1f} km at ground level where crossings and drainage allow.",
        10.85,
    )
    bullet(
        b,
        "02",
        "Choose speed to fit the city",
        "A few extra seconds through a bend can avoid a diversion or a custom bridge. The aim is a quick, reliable trip between stops, with less heavy construction.",
        10.85,
    )
    bullet(
        b,
        "03",
        "Buy standard parts and assemble locally",
        "Use widely available drives, sensors and computers where they meet railway requirements. Keep the drawings and skills to repair or replace them in Iraq.",
        10.85,
    )
    bullet(
        b,
        "04",
        "Own the control software",
        "Reuse OpenSourceRail software across trains, stations and workshops. Standard hardware limits bespoke electronics and licence charges. Independent safety approval remains essential.",
        10.85,
    )
    b.p(
        f"Legacy imported costs for comparison only. Lahore’s Orange Line was budgeted at ${legacy['usd_m_per_km']:.2f}m/km in {legacy['year']}. Dates, capacity and civil works differ. Only supplier bids on the same scope can establish savings.",
        10.35,
    )
    links(
        b,
        ("20    Installed cost", 20),
        ("Engineering breakdown", "cities/Iraq/COSTS.md"),
        ("Lahore source", legacy["cost_source"]),
    )
