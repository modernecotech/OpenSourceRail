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
    founding,
    reserve_pages,
    stage_chapter as work,
    starter as opening,
    raises,
)
from .visuals import image, BASE, bar_rows, station
from .stage_chapter import series_chart, BLUE, URL, contrast
from .stage_publication import view as stage_view, LEGEND, PHASE, vision_overlay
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
    b = Book(path, "Baghdad Phase 1")
    pages(b, files, weights, first, view, stages)
    b.c.save()


def pages(b, files, weights, first, view, stages):
    review = stages["review"]
    a, future = review["pair"]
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
        b.navigation = "Baghdad   /   Phase 1   /   " + title

    def page(n, title):
        b.page("Baghdad Phase 1", title)
        if b.n != n:
            raise ValueError((b.n, n, title))

    group("Founding investment", "founding")
    page(1, "Iraqi Railway Company")
    b.p(
        f"We invite investors to form a private Iraqi railway company. Baghdad’s full network would span {future['km']:.1f} km. Our proposed four-line Phase 1 links the airport, Abu Ghraib, Nahrawan and Basmaya under a 35-year concession.",
        13.2,
    )
    image(b, files, BASE + "hero-elevated-station.webp", 185)
    b.p("Proposed OpenSourceRail station in Baghdad. Concept illustration.", 9.5)
    b.kpis(
        (money(f["equity"]), "Equity to secure"),
        (money(f["first_year_cash"]), "First annual call"),
        (f"{t['irr']:.2%}", "Projected equity return"),
    )
    b.h("What investors would own")
    b.p(
        "Shareholders would own the Iraqi operator. Fares would pay for operations, renewals and loan repayments before any dividend.",
        11.7,
    )
    b.p(
        f"Phase 1 needs {money(f['total'])} through opening. The plan seeks {money(f['bank']+f['buyer'])} in loans. Investors would commit the balance together and pay in four annual instalments. The pre-tax return is close to the 12% target. Lower traffic could take it below target.",
        11.05,
    )
    b.call(
        f"Today we seek expressions of interest and a lead for 90 days of checks. Approve up to ${num(FIRST_RELEASE*1e6)} for formation and legal work within a {money(f['seed'])} development budget. Compare two, three and four lines on page 15 before committing to construction."
    )
    links(
        b,
        ("02    Baghdad vision", 2),
        ("03    Capital required", 3),
        ("30    First 90 days", 30),
    )

    vision_page(b, a, future, files, review)
    page(3, "Investing in the first four lines")
    b.p(
        f"Phase 1 buys {a['km']:.1f} km of railway, {a['sites']} stations, {a['fleet']} trains, three outer depots, a factory and power systems. Allow {money(f['installed'])} for installation and {money(f['total']-f['installed'])} for formation, financing and reserves.",
        11.4,
    )
    b.p(
        f"To raise {money(f['total'])}, seek {money(t['buyer'])} in UK-backed credit and {money(t['bank'])} from Iraqi banks. Shareholders would commit the balance in advance and pay as work proceeds. No loan or site is secured.",
        11.4,
    )
    stake(b, plan)
    b.p(
        "Once the first lines earn fares, the company could prepare for an Iraq Stock Exchange listing. A founder could then seek a partial or full exit. The projected return assumes no share sale.",
        11.1,
    )
    b.h("Follow the investment")
    for j, (label, pg) in enumerate(
        (
            ("The full vision and the four lines seeking capital", 2),
            ("Changing trains, fares and passenger demand", 4),
            ("The concession, station businesses and train service", 9),
            ("Opening dates, depots and local manufacturing", 12),
            ("How much railway to finance first", 15),
            ("Costs, borrowing and yearly cash calls", 20),
            ("Loan repayments", 25),
            ("Dividends and a possible stock exchange exit", 26),
            ("Risks, Central Euphrates and the first 90 days", 27),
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
    page(4, "How the four lines connect")
    opening_routes(b, a, selected, review["founding"])
    advantage(b, a, first, files)
    passenger_demand(b, a, plan, stages, review["founding"]["fare_review"]["example"])
    feeder_pages.overview(b, *stages["feeders"], files)
    income(b, plan, review["founding"]["fare_review"])
    group("Public agreement and operations", "concession")
    partnership(b, review)
    operation(b, review)
    capacity(b, a, review)
    group("Delivery and operations", "delivery")
    page(12, "When could fare collection begin?")
    b.p(
        f"Build all four lines together. Aim to open T01, T03 and the M09 ring after month {s['fare_month']}. Bring T02 into service after month {s['latest_month']}. The initial raise covers all four.",
        11.6,
    )
    work.timeline(b, s)
    b.h("What could delay the first passenger?")
    b.p(
        f"Before releasing a line, prove its power, signalling, stations and trains together for six months. Provide a working interchange, safe depot access and time to correct defects. Resolve {num(s['held'])} structural bays held for review across the four routes.",
        11.2,
    )
    b.p(
        f"The budget includes {money(s['installed_addition_m'])} for concurrent work. Mobilise {s['fronts']} road work fronts, {s['yards']} casting yards, {s['track_teams']} track crews and {s['station_plan']['teams']} station teams. The company would pay for rework unless suppliers accept that risk. Waiting until the last train arrives to qualify the fleet could push full opening to month {max(r['wait_for_last'] for r in s['routes'])}.",
        10.9,
    )
    b.call(
        f"Early service could bring in {money(yrs[3]['receipts'])} before all four routes open. After operating costs and renewal savings, {money(yrs[3]['cfads'])} remains. The construction budget requires the full financing commitment even if those fares arrive on time."
    )
    links(
        b,
        ("13   Depot access", 13),
        ("16   Skilled crews", 16),
        ("Construction milestones", URL + "concurrent.csv"),
    )

    depots(b, review, files)
    page(14, f"A local factory for {a['fleet']} trains")
    work.factory_page(b, review)
    choice(b, review)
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
    equity(b, plan, review["founding"]["delayed_draw"])
    fares(b, plan)
    returns(b, plan, review["founding"]["share_sale"])
    group("Risk and next steps", "decisions")
    page(27, "What could reduce the return?")
    work.sensitivity(b, review)
    page(28, "Baghdad SWOT and partner responsibilities")
    work.risks(b, review)
    region(b, files, review)
    decision(b, plan)
    if b.n != BRIEF_PAGES or b.y > 784:
        raise ValueError(("Brief pagination", b.n, b.y))
    b.navigation = None


def partnership(b, review):
    """Use the Phase 1 proposal for public land, production and staffing decisions."""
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
        ["Phase 1 site search", "Provision to verify"],
        [
            [
                "Corridor, access and interchanges",
                f"{a['km']:.1f} km and {a['sites']} stations",
            ],
            [
                f"{land['depots']} depots, plot margins and access",
                f"{site['depot_access']['enquiry_m2']/1e4:.2f} ha to inspect",
            ],
            [
                "Rail facilities at double fleet size",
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
    """Use the Phase 1 proposal for public land, production and staffing decisions."""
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
        "Phase 1 relies on fare income alone. Start with a 24-hour store at a busy interchange and at a quieter stop. Deduct stock, waste, power, labour, security and maintenance before counting any trading profit."
    )
    b.p(
        "Set response times for medical help, a stalled train or loss of radio. Confirm that the duty roster includes breaks, leave and training. A single on-duty post can require several employees.",
        11,
    )
    b.link("Example of railway-run businesses at Tokyo Metro", EXAMPLES[-1][-1])


def passenger_demand(b, a, plan, stages, commute):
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
        ["One daily market across the four routes", "Estimate"],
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
        f"At IQD {num(commute['one_trip_iqd'])} each way over {commute['workdays']} workdays, one commuter spends IQD {num(commute['monthly_iqd'])} ({price(commute['monthly_usd'])}) a month. Two spend IQD {num(commute['pair_iqd'])}. Compare with a shared taxi, a car or buses including the last leg. Use IQD {num(commute['iqd_per_usd'])} per dollar for illustration.",
        11.2,
    )
    b.call(
        "Test passes and family prices in dinars. For public discounts, agree who pays the difference, when and against which ticket records. Count no subsidy until signed."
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
        f"M09 runs in both directions. Trains on T01, T02 and T03 turn back at each end. The working fleet includes both directions. The proposed {O['places']}-place train has six cars and allows standing. Confirm the layout, boarding time and accessible spaces with passengers.",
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
        "Keep a rescue set at each depot. If a train fails, protect the section, hold following trains, dispatch a spare and arrange buses. Prove evacuation, towing and re-entry before passenger service."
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
        ["Planned supply and storage", "Phase 1"],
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
    b.page("Phase 1 funding", "How much money must be raised?")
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
        ["How we calculated the loan request", "Phase 1"],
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
        "We assume payments start after all four lines open. Agree the dates, security and currency terms. Ask the European Bank for Reconstruction and Development (EBRD) to share the Iraqi loan. No lender has committed.",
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


def equity(b, plan, timing):
    (f,) = plan["facilities"]
    yrs = plan["annual"]
    b.page("Equity", "When do shareholders have to pay?")
    b.p(
        "Sign commitments for the entire equity amount at financial close. Pay only the following year’s requirement at each call. The plan reserves early fares for operation and dividends.",
        11.6,
    )
    schedule = [dict(r, debt=r["buyer_draw"] + r["bank_draw"]) for r in yrs[:4]]
    largest = max(schedule, key=lambda r: r["equity"])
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
    b.h("How to secure the equity")
    b.p(
        f"Secure proof of funds for every call. The largest falls at month {12*(largest['year']-1)}, when shareholders owe {money(largest['equity'])}. Agree a cure period for late payments, then a standby subscription or dilution. Set limits on extra calls for overruns.",
        11,
    )
    b.call(
        f"Paying suppliers ahead of reimbursement can tie up {money(plan['terms']['temporary_shortfall'])}. If both banks are a quarter late, allow {money(timing['limit_m'])} in quarter {timing['peak_q']}. Agree same-day settlement or price a separate credit line."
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
        f"Year 5 is the first complete year with all four lines open. The model starts at {raises.P['ramp'][0]:.0%} of mature ridership. At {price(t['ticket'])} per paid journey, {r['trips_m']:.1f} million trips would produce {money(r['receipts'])}.",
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


def returns(b, plan, sale):
    (f,) = plan["facilities"]
    t = plan["terms"]
    y = plan["annual"]
    holders = plan["investors"]
    b.page("Shareholders", "Dividends and a possible exit")
    b.p(
        f"Holding 1% until the concession ends could earn {t['irr']:.2%} a year before tax. The calculation starts at financial close, uses the four payments on page 24 and assumes no sale. Dividends come after operating costs, reserves and loan payments, subject to lender consent.",
        11.35,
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
            for j in sorted(
                {
                    5,
                    6,
                    sale["year"],
                    10,
                    int(holders["all"]["payback_year"]),
                    20,
                    len(y),
                }
            )
        ],
        [77, 152, 139, 141],
        21.5,
        10.5,
    )
    b.p(
        f"Dividends could cover the ${f['equity']/100:,.2f}m paid for 1% in year {holders['all']['payback_year']:.0f}, before discounting. The final payment releases remaining reserves. Tax, currency losses or extra calls could reduce returns.",
        10.8,
    )
    b.h("Could I sell part or all of my stake?")
    b.p(
        "Once trains carry paying passengers, prepare audited results and assess demand for an Iraq Stock Exchange listing. If the shares are admitted and buyers are available, a founder could sell in stages or exit fully. Any shares retained would still earn dividends if declared.",
        11.15,
    )
    b.p(
        f"Suppose you sell just after the year {sale['year']} dividend. Your 1% has received ${sale['dividends_m']:.2f}m by then. How much would you need from a buyer after selling costs, before tax?",
        11.1,
    )
    b.table(
        [
            "From a 1% stake",
            "Sell",
            "Keep",
            "Recover capital",
            f"Earn {sale['hurdle']:.0%} a year",
        ],
        [
            [
                title,
                f"{row['sold']:.2%}",
                f"{row['retained']:.2%}",
                f"${row['recovery_m']:.2f}m",
                f"${row['hurdle_m']:.2f}m",
            ]
            for title, row in (
                ("Partial exit", sale["partial"]),
                ("Full exit", sale["full"]),
            )
        ],
        [116, 65, 67, 128, 133],
        22.5,
        10.5,
    )
    b.p(
        "Each target uses unrounded contributions and dividends on the shares sold. One recovers the original payments. The other allows for the time invested. Neither predicts a price or listing date.",
        10.7,
    )
    b.call(
        "Buyers pay the selling shareholders. Issuing new shares could fund more lines but would dilute existing owners who do not participate. The railway relies on neither transaction."
    )
    links(
        b,
        ("24    Capital calls", 24),
        ("Workbook   /   Returns row 79", COMPANY + "Baghdad-capital.xlsx"),
        ("28    Listing conditions", 28),
    )


def decision(b, plan):
    (f,) = plan["facilities"]
    b.page("Mandate", "What happens in the first 90 days?")
    b.p(
        "Invite non-binding interest. Appoint an independent lead in Iraq to compare the contracts on page 15 and return to the founders with evidence and a recommendation.",
        12,
    )
    bullet(
        b,
        "01",
        "Days 1 to 15    /    Founders",
        f"Authorise up to ${num(FIRST_RELEASE*1e6)} for formation, governance and legal advice on a future listing. The board must approve each later payment against agreed work and invoices.",
    )
    bullet(
        b,
        "02",
        "Days 16 to 30    /    City and transport teams",
        "Map title, compensation, crossings and utilities. Name each approving authority and record its response for every route, depot, factory and solar site.",
    )
    bullet(
        b,
        "03",
        "Days 31 to 55    /    Survey team",
        "Return paid-fare and door-to-door journey surveys by time, direction, weekday and holiday. Include transfers, household size, passes, feeder use and competing trips.",
    )
    bullet(
        b,
        "04",
        "Days 31 to 65    /    Procurement and finance leads",
        "Obtain written quotations by origin and replies from UKEF, banks and insurers on eligible costs, rates, currency, security and draw dates. Test assembly against imports.",
    )
    bullet(
        b,
        "05",
        "Days 66 to 80    /    Independent reviewers",
        "Compare two, three and four lines on the same fares, capacity, public costs and terms. Report approval gaps, a fallback service and quarterly cash needs.",
    )
    bullet(
        b,
        "06",
        "Days 81 to 90    /    Founders",
        "Fund detailed feasibility, revise the scope or stop. Record the vote, next spending ceiling, conditions and review date. Reserve the construction decision for later.",
    )
    b.h(f"How the {money(SEED)} development limit works")
    lines = REQUEST["development"]
    budgets = [
        lines[key]
        for key in (
            "Formation, legal advice and governance",
            "Local project team and office",
            "Demand, fares and accessibility fieldwork",
            "Land applications and site due diligence",
            "Independent bid and supplier review",
            "Lender, insurance and currency diligence",
            "Contingency under board control",
        )
    ]
    if (
        len(lines) != len(budgets)
        or budgets[0] != FIRST_RELEASE
        or not isclose(fsum(budgets), f["seed"])
    ):
        raise ValueError("Reconcile the 90-day budget with the first call")
    b.p(
        f"The legal ceiling sits inside this sum. The balance allows ${num(budgets[1]*1e6)} for the team, ${num(budgets[2]*1e6)} for surveys, ${num(budgets[3]*1e6)} for land checks, ${num(budgets[4]*1e6)} for bid review, ${num(budgets[5]*1e6)} for finance advice and ${num(budgets[6]*1e6)} for board contingency.",
        10.9,
    )
    b.call(
        "Before ordering, sign the concession and land terms, resolve safety requirements and secure loans, contingency funding and all equity subscriptions."
    )
    links(
        b,
        ("03    Ownership", 3),
        ("09    Public terms", 9),
        ("15    Contract size", 15),
    )


def vision_page(b, a, future, files, review):
    """The geographic extent is the whole concession. Only Phase 1 seeks capital."""
    network = stage_view(first=False)
    n = network["geography"]["cases"]["extended"]["net"]
    opening = stage_view()["geography"]["cases"]["extended"]["net"]
    if (
        n["candidate_id"] != future["candidate"]
        or opening["candidate_id"] != a["candidate"]
        or len(n["stations"]) != future["sites"]
        or set(a["codes"]) != set(PHASE)
    ):
        raise ValueError(
            "Different opening and vision on the drawing and in the budget"
        )
    b.page("Baghdad", "The Baghdad vision")
    b.p(
        f"Three rings, four cross-city lines and one local link would connect {future['sites']} stations across {future['km']:.1f} km. The coloured lines show the first investment.",
        12.2,
    )
    b.map(network, list(contexts("Baghdad", files)), overlay=vision_overlay, key=LEGEND)
    b.p(
        "Proposed alignments. Walks start at mapped place markers. City layers © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.3,
    )
    b.table(
        ["Scope", "Lines", "Route km", "Stations", "Residents in reach*"],
        [
            [
                "Phase 1",
                ", ".join(a["codes"]),
                f"{a['km']:.1f}",
                str(a["sites"]),
                f"{a['reached']/1e6:.2f} million",
            ],
            [
                "Later additions",
                ", ".join(k for k in future["codes"] if k not in a["codes"]),
                f"{future['km']-a['km']:.1f}",
                f"+{future['sites']-a['sites']}",
                f"+{(future['reached']-a['reached'])/1e6:.2f} million",
            ],
            [
                "Whole vision",
                "8 services",
                f"{future['km']:.1f}",
                str(future["sites"]),
                f"{future['reached']/1e6:.2f} million",
            ],
        ],
        [111, 127, 72, 68, 131],
        22.7,
        10.1,
    )
    b.p(
        "*Within a 1.3 km street walk. Each resident and station counts once. Rounded distances may differ by 0.1 km.",
        9.6,
    )
    change = review["both"]["terms"]["increment_npv"]
    b.h("When would the other four lines follow?")
    b.p(
        f"Protect the routes now. Financing them {raises.STEP * 3} months later would "
        f"{'reduce' if change < 0 else 'increase'} net present value for all shareholders by {money(abs(change))} at a {raises.HURDLE:.0%} target. Seek fresh approval after observing demand.",
        10.9,
    )
    links(
        b,
        ("04   How to change trains", 4),
        ("Zoomable city map", URL + "network.svg"),
        ("Full network study", COMPANY + "Investment-plan.pdf#page=33"),
    )


def ring_diagram(b, net):
    """Unroll M09 in track order. Adjacent platform gaps sum to one circuit."""
    ring = net["lines"]["M09"]
    calls = sorted(
        (
            ring["station_chainage_km"][v["id"]],
            next(k for k in v["lines"] if k != "M09"),
        )
        for v in net["transfers"]
        if "M09" in v["lines"]
    )
    if [k for _, k in calls] != ["T03", "T02", "T03", "T01", "T02"]:
        raise ValueError("Recheck the order of interchanges on M09")
    labels = ("North-east", "North-west", "West", "Airport side", "South-east")
    y = b.y
    b.box(43, y, 509, 122, WHITE)
    b.txt(
        55,
        y + 17,
        "M09    /    FIVE INTERCHANGES IN TRAVEL ORDER",
        9.4,
        PHASE["M09"],
        True,
    )
    b.txt(539, y + 17, "SCHEMATIC", 8.6, SLATE, True, True)
    ticks = [90 + i * 104 for i in range(5)]
    b.box(ticks[0], y + 60, ticks[-1] - ticks[0], 3.2, PHASE["M09"])
    for i, ((km, key), x, label) in enumerate(zip(calls, ticks, labels, strict=True)):
        gap = (calls[(i + 1) % len(calls)][0] - km) % ring["one_way_km"]
        b.box(x - 20, y + 29, 40, 19, PHASE[key])
        b.txt(x - 10, y + 42, key, 10.2, WHITE, True)
        b.box(x - 1.2, y + 48, 2.4, 13, PHASE[key])
        b.draw([("point", x - 43, 61.6, 4.8, INK, WHITE)])
        b.txt(
            x - stringWidth(label, "Helvetica-Bold", 9.3) / 2,
            y + 82,
            label,
            9.3,
            INK,
            True,
        )
        if i + 1 < len(ticks):
            b.txt(x + 34, y + 54, f"{gap:.1f} km", 8.8, SLATE, True)
    b.txt(
        55,
        y + 108,
        f"The loop continues {gap:.1f} km back to the first interchange. Trains run both ways.",
        9.8,
        PHASE["M09"],
        True,
    )
    b.y += 137


def opening_routes(b, a, selected, evidence):

    net = stage_view()["geography"]["cases"]["extended"]["net"]
    routes = {r["line"]: r for r in a["programme_bid"]["routes"]}
    names = {
        "M09": "Interchange ring",
        "T01": "Airport and Nahrawan",
        "T02": "Sab al Bor via Basmaya to Al Hafriyah",
        "T03": "Al Nasr Wal Salam via Abu Ghraib to Khan Bani Saad",
    }
    times = evidence["journeys"]
    base = times["peak"]
    trip = base["examples"]["medical_city"]
    start = trip["origin"]
    end = trip["destination"]
    change = trip["transfers"][0]
    if change != "X-T03-M09-f395a6bf0c" or [s["line"] for s in trip["legs"]] != [
        "T03",
        "M09",
    ]:
        raise ValueError("Check the hospital journey against the diagram")
    minutes = trip["minutes"]
    road = times["road_comparator_min"]
    hours = trip["seconds"]
    ride = (hours["running_s"] + hours["dwell_s"]) / 60
    ticket = evidence["fare_review"]["example"]["one_trip_iqd"]
    b.h(f"{start['name']} to {end['name']}")
    b.p(
        f"From the town marker, walk {num(start['total_m'])} m and board T03 towards Khan Bani Saad. Change at West for clockwise M09. Ride two stops and walk about {num(end['total_m'])} m to the hospital marker. One {price(raises.TICKET)} fare covers both trains, about IQD {num(ticket)}.",
        11.5,
    )
    b.p(
        f"Allow {minutes:.1f} minutes at peak, including {ride:.1f} on board, {hours['waiting_s']/60:g} waiting and {minutes-ride-hours['waiting_s']/60:.1f} for walking, entry and the change. If the same road trip takes {road:g} minutes, rail saves {road-minutes:.1f} minutes. Time both journeys from real homes to the hospital entrance before promising a saving.",
        10.95,
    )
    ring_diagram(b, net)
    b.table(
        ["Phase 1 service", "km", "Working", "Fleet", "Fares after*"],
        [
            [
                k + "   " + names[k],
                f"{routes[k]['km']:.1f}",
                str(routes[k]["working"]),
                str(routes[k]["new_sets"]),
                f"month {routes[k]['earn_month']}",
            ]
            for k in PHASE
        ],
        [275, 45, 59, 45, 85],
        22.5,
        10.15,
        colors=tuple(PHASE.values()),
    )
    b.p(
        f"*From financial close, subject to approval. The {selected['active']} working trains cover both directions. The fleet includes {selected['spare']} spares. Allow {a['ground']:.1f} km at ground level with protected crossings and no tunnels.",
        10.45,
    )
    b.h("Which destinations come within an hour?")

    def reach(x):
        return base["cases"][x]["origins"]["abu_ghraib"]["within"]["60"]

    b.p(
        f"From Abu Ghraib the model reaches {reach('two')} mapped destinations with two lines, {reach('three')} with three, {reach('phase1')} with four and {reach('full')} with all eight. M15 helps central trips. T01 and T02 add different destinations. From Al-Adil, take M09 to T01 for an estimated {base['examples']['airport']['minutes']:.0f} minutes to the airport.",
        10.9,
    )
    b.p(
        "The through lines need M09 for transfers. Nahrawan has direct airport service on T01. From Basmaya, take T02 and change via M09. Protect the single T01 connection with a replacement bus plan.",
        10.85,
    )
    links(
        b,
        ("02   City map", 2),
        ("06   Passenger demand", 6),
        ("12   Opening dates", 12),
    )


def stake(b, plan):
    (f,) = plan["facilities"]
    y = plan["annual"]
    owner = plan["investors"]["all"]
    if not isclose(owner["paid"], fsum(x["equity"] for x in y)):
        raise ValueError("All investor payments must reach the offer")
    b.h("What a shareholder pays and receives")

    def small(v):
        return f"${v/100:,.2f}m"

    b.table(
        ["Phase 1", "All investors", "For each 1%"],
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
        22,
        10.65,
    )
    b.p(
        f"Each investor pays and receives the same percentage of every call and dividend. Cumulative dividends could recover the investment in year {int(owner['payback_year'])}, before tax and discounting.",
        11.15,
    )


def income(b, plan, audit):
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
        f"Year 5 would be the first full year with all four lines open. At {price(t['ticket'])} per paid journey, the company expects {y['trips_m']:.1f} million journeys and {money(y['receipts'])} of fares in that year.",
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
    b.y += 2
    b.p(
        f"The company could pay {money(y['paid_out'])} in year 5 dividends. That combines {money(surplus)} from year 5 with {money(held)} saved from the first three months of service in year 4.",
        10.6,
    )
    fixed = audit["fixed"]
    rows = fixed["fares"]
    short = next(x for x in rows if x["net_usd"] == 1.50)
    b.h("How much must each passenger pay?")
    b.table(
        [
            "Average fare",
            "Annual fares",
            "Debt cover",
            f"Trips for {raises.MIN_COVER:.2f}×",
            f"Meets {raises.MIN_COVER:.2f}×",
        ],
        [
            [
                price(x["net_usd"]),
                money(x["revenue_m"]),
                f"{x['cover']:.3f}×",
                f"{x['required_trips_m']:.1f}m",
                "Yes" if x["meets"] else "No",
            ]
            for x in rows
        ],
        [93, 105, 96, 115, 100],
        21.5,
        10.35,
    )
    b.p(
        f"Hold journeys, running costs, renewals and debt payments fixed. The lowest whole-cent fare for {raises.MIN_COVER:.2f}× cover is {price(fixed['minimum_cent_fare'])}. At {price(short['net_usd'])}, paid journeys would have to rise {short['change_needed']:.1%}. The survey must show how people respond to price.",
        10.9,
    )
    b.call(
        f"With unchanged dinar fares, a {1-audit['settlement']['share']:.0%} fall in dollar receipts per trip gives {price(audit['settlement']['net_usd'])} and {audit['settlement']['cover']:.3f}× cover. Agree a currency hedge or fare adjustment before borrowing in dollars."
    )
    links(
        b,
        ("Fare review worksheet", COMPANY + "Baghdad-capital.xlsx"),
        ("25    Repayment", 25),
        ("26    Dividends", 26),
    )


def choice(b, review):
    evidence = review["founding"]
    options = evidence["alternatives"]
    fast, three, four = [
        options[k] for k in (founding.EQUIPPED, founding.TRIO, founding.OFFER)
    ]
    delay = evidence["defer"]
    later = evidence["manufacturing"]["return_m15"]
    restart = later["cases"]["retain"]
    b.page("First contract", "How much railway should we finance?")
    b.p(
        "Test the four-line proposal against two smaller contracts. All include the T03 crossing, M09 ring, suburban depots, factory, controls, power and feeders. Three lines add the central M15 ring. Four use T01 and T02 instead to reach the airport, Nahrawan and Basmaya.",
        11.3,
    )

    def row(label, key, fmt):
        return [label, *(fmt(option[key]) for option in (fast, three, four))]

    b.table(
        ["Independent contracts", "Two lines", "Three lines", "Four lines"],
        [
            row("Route length", "km", lambda z: f"{z:.1f} km"),
            row("Stations", "sites", num),
            row("Trains with spares", "fleet", num),
            row("Funding to opening", "funding_m", money),
            row("Shareholder capital", "equity_m", money),
            row("Paid journeys per mature day", "paid_daily", num),
            row("Daily journeys per $1m funded", "paid_per_million", num),
            row("Minimum annual debt cover", "coverage", lambda z: f"{z:.3f}×"),
            row(
                "Cover with less traffic and sun", "annual_joint", lambda z: f"{z:.4f}×"
            ),
            row("Pre-tax equity return", "equity_irr", lambda z: f"{z:.2%}"),
        ],
        [197, 103, 107, 102],
        21.2,
        10.25,
    )
    b.p(
        "The two-line case buys the most journeys per dollar among these three. The four-line case reaches the four priority destinations. The shorter three-line network includes M15, so it serves some central trips better. Verify travel choices before selecting the first contract.",
        10.95,
    )
    b.h("What if M15 waits?")
    b.p(
        f"Opening T03 and M09 after month {fast['first_month']} without committing to M15 saves {money(delay['funding_saved_m'])} upfront against three lines. It also gives up {num(delay['paid_lost'])} daily journeys. Protect the route. Adding M15 now costs {money(later['immediate_difference_m'])} installed. A separate return with new temporary stabling costs about {money(restart['with_new_early_stabling_m'])} before inflation, financing, bus replacement and disruption.",
        10.9,
    )
    b.p(
        f"FAY reviewed the 29 December three-line estimate of {money(founding.POLICY['reference_total_m'])}. The table updates depot access costs. Debt stress assumes 10% fewer trips and 25% less solar generation at unchanged loan amounts. Returns are nominal.",
        10.35,
    )
    b.call(
        "At day 90 choose the scope of detailed feasibility. Keep every passenger departure and price any extra track needed for depot movements before committing construction funds."
    )
    links(
        b,
        ("04    Connections", 4),
        ("14    Factory", 14),
        ("Scope calculations", URL + "README.md"),
    )


def depots(b, review, files):
    order = review["pair"][0]
    v = order["delivery"]["vehicle"]
    access = order["programme_bid"]["depot_access"]
    from .stage_publication import land_overlay

    land = review["founding"]["land"]
    test = review["founding"]["overnight"]
    short = -test["bids"]["Order1"]["sites"]["C"]["spare_before_protection_min"]
    if land["physical"] != order["reserve_id"] or land["granted"]:
        raise ValueError("Update the land register and approval status")

    yard = next(s for s in access["sites"] if s["trunk"] == "T02")
    b.page("Land and access", "Where would the trains spend the night?")
    b.p(
        f"Seek {v['depots']} outer depots, one each on T01, T02 and T03. M09 would draw its trains from the T01 and T03 depots via two new track connections.",
        12.1,
    )
    key = [
        ("Phase 1", "#274866"),
        ("Crossings", "#c1730d"),
        ("Rail conflicts", "#853969"),
        ("Plot B", PHASE["M09"]),
    ]
    b.map(
        stage_view(),
        list(contexts("Baghdad", files)),
        overlay=land_overlay(access["sites"], land),
        key=key,
        shift=-78,
    )
    b.p(
        f"Dots group {sum(map(len,land['road_groups'].values()))} surface crossings. Purple marks {len(land['railway_crossings'])} rail crossings away from interchanges. City layers © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.4,
    )
    b.h("What each depot must prove")
    b.p(
        f"Seek {access['enquiry_m2']/10000:.2f} ha including margins and approaches. Provide {v['storage_m']/1000:.2f} km of stabling, {v['maintenance_bays']} maintenance bays and {num(v['workshop_m2'])} m² of workshops. Confirm charging, junctions, rescue access and empty train paths.",
        10.9,
    )
    b.p(
        f"T02 would have {yard['assigned']} trains, with {yard['working']} in service and {yard['assigned']-yard['working']} spare. Only passengers can transfer to M09. On T03, empty trains {test['assumptions']['empty_separation_s']} seconds apart need at least {short:.1f} minutes more than the overnight gap. Prove how depot moves can overlap with passenger service.",
        10.6,
    )
    b.call(
        "All plots await approval. Resolve ownership, compensation, drainage and safe clearances with the city and utility owners. A factory site remains to be identified."
    )
    links(
        b,
        ("02    Route map", 2),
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


def region(b, files, review):
    from .inputs import study
    from .survey import REGION
    from .mobility import D as mobility

    network = study(REGION)
    lines = network["geography"]["cases"]["extended"]["net"]["lines"]
    account = review["cases"][REGION][review["preference"]]
    services = ("E1", "E2", "E3")
    sites = set().union(*(lines[k]["station_ids"] for k in services))
    example = len(sites) * DUTY["daily_usd"]
    b.navigation = "Iraqi Railway Company   /   Regional opportunities"
    b.page("Iraq", "Central Euphrates on one ticket")
    b.p(
        f"Link Karbala, Hillah and Najaf with villages and both airport approaches. All {len(lines)} services share {account['sites']} stations. Compare this railway with the three separate city proposals. Never add their passengers or revenue.",
        11.3,
    )
    b.map(network, list(contexts(REGION, files)))
    b.p(
        "E1 via Al Hindiyah   /   E2 via Al Kifl and Kufa   /   E3 via the airports. Map data © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.3,
    )
    b.h("Ordinary travel and the Arbaeen pilgrimage")
    b.p(
        f"The separate regional study models {account['paid']/1e6:.2f} million paid journeys on a mature day, including a {mobility['regional_visitors']:.0%} visitor allowance. Verify work, school and market journeys on ordinary days. The model adds no Arbaeen surge to that forecast.",
        10.85,
    )
    b.p(
        f"One extra {DUTY['hours']}-hour minibus at each of the {len(sites)} distinct E1–E3 stops would cost ${num(example)} per event day at ${DUTY['daily_usd']} each. Survey crowds separately. Price extra trains, power, cleaning, marshals and medical cover with the authority and agree who pays before advertising a special service.",
        10.85,
    )
    links(
        b,
        ("Regional chapter", COMPANY + "Investment-plan.pdf#page=303"),
        ("Station map", "cities/Iraq/Mid-Euphrates/network.svg"),
        ("30    First 90 days", 30),
    )
    b.navigation = "Baghdad   /   Phase 1   /   Risk and next steps"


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
