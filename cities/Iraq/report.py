"""Investment book. The company mandates precede the individual bids."""

import tomllib, csv
from math import ceil
from collections import defaultdict
from .inputs import HERE, ROOT
from .book import Book, SEA, SLATE, INK, WHITE, MIST, money, price, num
from .dossiers import network
from .finance import P, fare, PROFILE
from .mobility import plan as service_plan, D, REGION
from .independent import PRIMARY, PRIORITIES, summary
from .capital import write_csv
from .pitch import pitch
from .comparison import comparison
from .visuals import (
    street,
    passenger,
    funding_guide,
    city_chart,
    split,
    station,
    bar_rows,
)
from .illustrations import gallery, PLATES
from .capital import REQUEST, SOURCE, SEED, investor_cases, parallel
from .annex import annex
from .chapters import engineering_pages
from .stage_chapter import swot

COMPANY = "Iraqi Railway Company"
ORIGIN = HERE / "origin.toml"
UKEF = "https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content"
BUYER = "https://www.gov.uk/guidance/buyer-credit-facility"
COVER = "https://www.gov.uk/guidance/country-cover-policy-and-indicators"


def allocation(a, weights):
    for group, items in weights.items():
        for label, pct in items.items():
            yield dict(
                network=a["name"],
                origin_target=group,
                package=label,
                percent=pct,
                budget_usd_m=a["contract"] * pct / 100,
                verified_origin="Pending",
            )


def funding(b, a):
    fee = a["signing_charges"] + a["standby_fees"]
    b.table(
        ["Capital at financial close", "USD millions"],
        [
            ["Equipment and advisory package", money(a["contract"])],
            ["Other installed works", money(a["installed"] - a["contract"])],
            ["Fees, buyer premium and undrawn charges", money(fee)],
            ["Total uses before construction interest", money(a["installed"] + fee)],
            ["Proposed export loan", money(a["buyer_loan"])],
            ["Second bank", money(a["partner"])],
            [
                "Works paid by investors (included below)",
                money(a["installed"] - a["loan"]),
            ],
            [
                "Investor cash for works and all lender charges",
                money(a["construction_equity"]),
            ],
            [
                "Total sources before construction interest",
                money(a["construction_equity"] + a["loan"]),
            ],
        ],
        [355, 154],
        24,
    )


def opening(b, base, results, weights, files, offers, rows, first, stages):
    names = [a["name"] for a in base] + ["Mid-Euphrates"]

    full_network = results["Baghdad", PRIMARY]
    regional = results[REGION, PRIMARY]

    def page(title):
        b.page("Company and mandate", title)

    b.page(COMPANY, COMPANY, "company", True)
    b.p(
        "A private urban railway company for Iraq. This reference covers independent concessions, delivery costs and the proposed technology.",
        14,
    )
    image = ROOT / "docs/images/v06/v06-hero-elevated-station.webp"
    files.add(image)
    b.image(image, 255)
    b.p(
        "OpenSourceRail v0.6 station concept    /    Illustrative architecture",
        9.5,
    )
    from .stage_chapter import chapter

    review = stages["review"]
    lead = review["alone"]["terms"]
    one, two = review["both"]["facilities"]
    year1 = review["alone"]["annual"][0]
    b.kpis(
        (money(one["anchor"]), "Opening subscription"),
        (f"{one['km']:.1f} km", "First order"),
        (f"{lead['lead_irr']:.2%}", "Lead investor IRR"),
    )
    b.h("How to fund a railway in Baghdad")
    b.p(
        f"Start with {money(year1['equity'])} of equity in year one. The $200m lead investment needs other investors from the first year. Secure {money(one['total'])} in total funding. Aim for M09 fares after month 39, subject to approval. The nominal pre-tax lead return assumes Stage 1 alone. See pages 4–13 for the optional extension, premium pay and parallel works. City bids start on page 30.",
        11,
    )
    b.link(
        "Read the 30-page founding brief",
        "cities/Iraq/Iraqi-Railway-Company/Investor-brief.pdf",
    )
    b.link(
        "Review the two routes, field checks and financial thresholds",
        "cities/Iraq/First-lines/Field-book.pdf",
    )
    b.link(
        "Check labour, the production campus and engineering reserves",
        "cities/Iraq/Reserves/Reserve-review.pdf",
    )
    b.cost_page(first)
    comparison(b, results, offers)
    chapter(b, stages, files, first)
    passenger(b, files, full_network["km_rate"])
    funding_guide(b, results, offers)
    pitch(b, results, offers)
    page("An Iraqi operator for the full concession")
    b.p(
        f"Each bid has its own company, assets and debt. From a 2027 start, test opening M09 in 2031, Central Euphrates in {regional['first_service_year']} or full Baghdad in {full_network['first_service_year']}. All require independent approval for unattended service."
    )
    b.h("Who carries each obligation")
    b.table(
        ["Party", "Proposed responsibility"],
        [
            ["Iraqi sponsor board", "Capital limits, conflicts and investment votes"],
            [
                "City project company",
                "Build, insure, collect fares and maintain assets",
            ],
            ["Public grantor", "Land access, fare rules, oversight and handback"],
            ["OpenSourceRail UK", "Platform stewardship and export coordination"],
            ["Iraqi delivery partners", "Civil works, local assembly and field repair"],
            ["Independent reviewers", "Check design, test evidence and readiness"],
            ["Banks and investors", "Review security, cash controls and loan coverage"],
        ],
        [180, 329],
        28,
    )
    b.h("A small office for a driverless railway")
    b.p(
        f"In Baghdad, {full_network['admin_fte']} people would handle finance, procurement, staffing and reporting. AI would process routine records and flag exceptions. Two people must approve payments. Keep manual procedures for outages and audit errors before reducing staffing.",
        10.5,
    )
    b.h("Terms to negotiate with each authority")
    b.p(
        "Seek 35 years of rent-free rights for routes, stations, depots, workshops, factories and yards including construction. Attach a parcel register, rights to commercial use, diversion costs, station access and a dispute process. Agree public-service obligations, tariff reviews and the remedy for delayed land delivery."
    )
    b.p(
        "Specify who owns improvements at expiry. Agree asset condition surveys, renewal reserves, step-in rights, early termination compensation and transfer of the maintenance records. No land sale or residual property proceeds enter the study."
    )
    b.call(
        "Ring-fence city risks. Any cross-guarantee or public contribution requires a separate investment vote and disclosure in the city accounts."
    )
    page("The UK partner and Iraqi industry")
    b.p(
        "A proposed UK OpenSourceRail company would manage the shared engineering platform, coordinate suppliers and contract for technical services. The Iraqi company would remain responsible to passengers and the grantor."
    )
    b.h("Three connected products")
    for i, (label, body) in enumerate(
        [
            (
                "Engineering and planning",
                "Maintain mapped routes, service calculations, drawings, cost ledgers and controlled configurations. Give Iraqi engineers editable files and the means to reproduce each result.",
            ),
            (
                "Railway equipment",
                "Package trains, track, civil components, workshop tooling and interfaces for competitive procurement. Train local teams to inspect incoming stock, assemble, test and repair each family.",
            ),
            (
                "Operating and maintenance software",
                "AI would match invoices, propose staff rotas, forecast stock and draft reports. People approve spending and handle exceptions. Keep AI separate from train protection, movement authority and emergency decisions.",
            ),
        ]
    ):
        b.call(f"0{i+1}     {label}")
        b.p(body)
    b.h("Contract safeguards")
    b.p(
        "Price UK management and engineering within defined work packages. Disclose related-party fees, obtain competing quotations and maintain independent acceptance. Secure drawings, source access, licences, diagnostics, training and rights to change suppliers before award."
    )
    b.link("OpenSourceRail platform, contributors and licensing", "README.md")
    page("An origin budget for procurement")
    b.p(
        "Allocate each $100 of equipment, machinery and advice across two sourcing pools. The table shows proposed enquiry limits for the proposed Baghdad contract. Iraqi and other suppliers would compete for the remaining 80%. The exercise excludes works outside the export package."
    )
    b.kpis(
        (money(full_network["contract"]), "Baghdad package"),
        (money(full_network["uk_target"]), "UK target"),
        (money(full_network["contract"] - full_network["uk_target"]), "Iraq or other"),
    )
    for group, items in weights.items():
        b.table(
            [group + " origin target", "Share", "Budget"],
            [
                [t, f"{pct}%", money(full_network["contract"] * pct / 100)]
                for t, pct in items.items()
            ],
            [309, 70, 130],
            24,
        )
    b.p(
        "For workshop machinery seek priced calibration benches, brake and door test rigs, gauges and training. Reconcile every item to its existing equipment or tooling account before accepting a bid. Exclude any duplicate civil or factory allowance."
    )
    b.link(
        "Download all city and regional origin budgets",
        "cities/Iraq/Iraqi-Railway-Company/origin-budget.csv",
    )
    b.call(
        "No supplier origin has been verified. Require material origin, transformation, UK work hours, imported inputs, serial numbers and delivered cost for every lot."
    )
    page("How a project would be funded")
    a = results["Baghdad", PRIMARY]
    b.p(
        "Baghdad funding example before formation and liquidity reserves. A buyer-credit lender would finance up to 85% of an eligible export contract. A second bank would bring borrowing to 80% of the build. Investors pay the balance, 2% fees, a 5% buyer loan premium and 0.5% a year on undrawn commitments."
    )
    funding(b, a)
    b.h("Two different percentages")
    b.p(
        f"At the trial price, UK supply would be {money(a['uk_target'])} and Iraqi or other supply {money(a['contract']-a['uk_target'])}. The 15% buyer payment sits within the same package. It does not change the country of origin of any component."
    )
    b.p(
        f"UKEF applies its usual 80:20 test to support requested. A simple 20% comparison on loan draws gives {money(a['indicative_uk_on_support'])}. Confirm the actual support basis, permitted local costs, private borrower security, construction interest and content declarations before relying on cover."
    )
    b.call(
        "The Iraqi project company would owe the loan. No UKEF allocation, interest rate, sovereign guarantee or credit commitment has been obtained."
    )
    b.link("UKEF  /  Foreign content policy", UKEF)
    b.link("UKEF  /  Buyer Credit Facility", BUYER)
    page("Passenger revenue and the station estate")
    b.p(
        f"Charge $1 once, $0.20 per stop and {price(a['km_rate'])} per kilometre in Baghdad. A change of train does not trigger a second entry charge. Use published route distances and show the complete price before travel."
    )
    b.table(
        ["Example trip", "Stops", "One way", "22 return days"],
        [
            [
                f"{km} km",
                stops,
                price(fare(stops) + km * a["km_rate"]),
                price(44 * (fare(stops) + km * a["km_rate"])),
            ]
            for stops, km in [(1, 2), (2, 5), (5, 8), (8, 15)]
        ],
        [170, 100, 100, 139],
        24,
    )
    b.h("Commercial rights to request")
    b.p(
        "Iraqi Railway Company would sell groceries, coffee and hot sandwiches at every station. Below the tracks it would run neighbourhood shops and lease remaining space to local traders. Seek separate rights for signs and night trading."
    )
    b.table(
        ["Baghdad after opening", "Business model", "Annual net"],
        [
            ["Station complexes", "Railway sales", money(a["station_net"])],
            ["Neighbourhood shops", "Railway sales", money(a["street_net"])],
            [
                "Remaining space and signs",
                "Rent and licences",
                money(a["ads"] + a["retail"] + a["services"]),
            ],
            [
                "After common upkeep",
                "All activities",
                money(a["commercial"] - a["shop_fixed"] - a["upkeep"]),
            ],
        ],
        [210, 170, 129],
        27,
    )
    b.p(
        "These are estimates for a settled year before financing and tax. Test automated checkout and food service at a busy station and a quiet one. Measure orders, waste, labour and downtime before buying equipment."
    )
    b.call(
        "Benchmark the complete household journey against car and taxi costs. Test discounts and any public reimbursement before committing to fare levels."
    )
    b.page("Investment book", "City proposals and technical annex", "contents", True)
    b.p(
        "Select a network below. Each chapter includes its route plan, operating assumptions, origin budgets, financing, cash flows and conditions for proceeding.",
        10.5,
    )
    for i, n in enumerate(
        names
        + [
            "Technical annex",
            "Illustrated guide",
            "Commercial delivery review",
            "Engineering comparison",
            "Feeder transport",
        ]
    ):
        y = b.y
        from . import delivery_pages, reserve_pages

        j = 30 + 15 * i if i < 20 else 330 if i == 20 else 330 + len(PLATES)
        if i >= 22:
            j += reserve_pages.COUNT
        if i >= 23:
            j += delivery_pages.COUNT
        b.box(43, y, 509, 21, MIST if i % 2 else WHITE)
        b.txt(54, y + 16, f"{i+1:02}    {n}", 11, INK, True)
        label = (
            "City proposal"
            if i < 18
            else (
                "Regional alternative"
                if i == 18
                else (
                    "System and evidence"
                    if i == 19
                    else "Engineering drawings" if i == 20 else "Dates and quantities"
                )
            )
        )
        b.txt(410, y + 16, label, 10, SLATE, False, True)
        b.txt(540, y + 16, str(j), 11, SEA, True, True)
        b.c.linkRect(
            n,
            "chapter" + str(i),
            (43, 842 - y - 21, 552, 842 - y),
            relative=0,
            thickness=0,
        )
        b.y += 21.5
    b.y += 4
    b.p(
        "Pages 4-13 cover both rounds of capital in Baghdad. Pages 14-27 explain full-network investment and contracts. Page 29 compares bids. Use the regional offer or its three city alternatives. Returns use nominal dollars.",
        10,
    )
    b.link(
        "Supporting schedules, assumptions and model files",
        "https://github.com/modernecotech/OpenSourceRail/tree/main/cities/Iraq",
    )
    b.page("Iraq   /   National planning brief", "How should Iraq compare the bids?")
    b.p(
        "Assess each city on its own. Each borrower pays its own start-up costs and services its own loans. Choose the regional network or its three constituent city bids. Grant land for depots, factories, stations and commercial use for the same 35 years."
    )
    b.h("Annual operating cost for the same service")
    b.table(
        ["Independent bid", "Proposed staff", "More staff", "Difference", "Equity IRR"],
        [
            [
                name,
                money(a["opex"]),
                money(alt["opex"]),
                f"{1-a['opex']/alt['opex']:.1%}",
                f"{offers[name,PRIMARY,'buyer']['irr']:.2%}",
            ]
            for name in ("Baghdad", "Mid-Euphrates", "Basra", "Karbala", "Mosul")
            for a, alt in [
                (results[name, PRIMARY], results[name, "matched more staff"])
            ]
        ],
        [124, 105, 92, 93, 95],
        20,
    )
    b.p(
        "Both cases use driverless trains. The higher staffing case doubles station security and office roles and extends shop staffing from eight to 18 hours. Returns use proposed staffing and include any required public payments.",
        10,
    )
    b.h("Compare ticket prices on the same railway")
    b.p(
        "Test $1 plus $0.20 per stop and 5, 10, 15 or 20 cents per km. Use population, destinations and daily travel. Allow 95% collection and 4% fewer trips per 10% fare rise. Check actual journeys and taxi prices."
    )
    b.p(
        "Prefer the lowest charge that earns 18% on investor cash and leaves $1.30 for each dollar due to lenders. Below 18%, prefer a fare that also clears 12% and the loan test at flat prices."
    )
    b.h("What needs to be proven?")
    b.p(
        f"At the proposed fares, Baghdad needs {num(results['Baghdad', PRIMARY]['investor_minimum_daily'])} paid journeys daily and Mid-Euphrates needs {num(results['Mid-Euphrates', PRIMARY]['investor_minimum_daily'])}. Test each with independent counts and supplier bids. Neither relies on a public operating payment."
    )
    b.call(
        "Do not award a concession until independent reviewers confirm the price, passenger counts, safety case, land rights and funding. A positive calculation alone cannot establish a viable business."
    )
    b.link(
        "Open the demand ranges and service costs",
        "cities/Iraq/Iraqi-Railway-Company/demand.csv",
    )
    b.link(
        "Open the national brief and the separate city investment plans",
        "cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md",
    )


def investment(b, i, n, a, e, without, higher):
    b.page(
        "Iraqi Railway Company",
        n + "  /  Investment proposal",
        "chapter" + str(i),
        True,
    )
    fee = a["availability"]
    years = P["years"] - a["build"]
    b.p(
        f"A private Iraqi operator proposes {a['km']:,.1f} km of driverless rail under a 35-year concession. Allow {a['build']} years to build and {years} years to carry passengers. No other city guarantees the debt."
    )
    if n in PRIORITIES and not fee:
        b.call(
            f"High demand trial. No public operating payment. Test {num(a['annual_paid_m']*1e6/365)} paid trips daily at {price(a['ticket'])} on average. The returns assume full build-out. Verify first-phase access and funding before award."
        )
    elif fee:
        b.call(
            f"On hold. This bid depends on the authority paying {money(fee)} each operating year for reliable service. Fares alone leave a shortfall of {money(-without['npv'])} against the investor target. No payment has been agreed."
        )
    else:
        b.call(
            f"Seek quotes and tenant commitments. The fare adds {price(a['km_rate'])} per km. Shops, rents and signs could contribute {money(a['commercial']-a['shop_fixed']-a['upkeep'])} a year. No public operating payment is included."
        )
    b.kpis(
        (f"{e['irr']:.2%}", "Nominal pre-tax IRR"),
        (money(e["through_opening"]), "Investor cash to open"),
        (f"Year {e['payback_year']}", "Cash recovered"),
    )
    b.p(
        f"Shareholders pay {money(e['construction_cash'])} and the banks lend {money(a['loan'])}. With fees, development and reserves, investors contribute {money(e['total_equity_calls'])}. Cash below yields {e['annual_cash_yield']:.1%} on those contributions. IRR includes construction.",
        10.5,
    )
    b.h("What automation changes")
    b.p(
        f"With electronic gates, one officer per station, automated shops and AI-assisted administration, annual costs could fall by {money(higher['opex']-a['opex'])} ({1-a['opex']/higher['opex']:.1%}) against our higher staffing case on the same timetable. Both cases fund the technology. The office team has {a['admin_fte']} roles.",
        10.5,
    )
    b.table(
        ["Full traffic at opening prices", "USD millions"],
        [
            [
                f"Tickets at $1 + $0.20 per stop + {price(a['km_rate'])}/km",
                money(a["fares"]),
            ],
            ["Shop margin before fixed costs, rents and signs", money(a["commercial"])],
            ["Required public service payment", money(fee)],
            [
                "Rail and shop costs plus replacement fund",
                money(a["opex"] + a["reserve"]),
            ],
            [
                "Peak annual payments to both banks",
                money(a["annual_payment"]),
            ],
            [
                "Cash left after these bills",
                money(a["steady_cash_per_trip"] * a["annual_paid_m"]),
            ],
        ],
        [355, 154],
        21,
    )
    b.p(
        f"Allow {money(a['installed'])} for the installed railway and opening works. All city bids use the same optimised rates. Check quantities, delivered prices and demand on ordinary weekdays. No quotation or loan is in place."
    )
    b.p(
        f"Seek land for track, depots, factories and solar panels. Assume 80% debt on works, accrued construction interest and two reduced payments to the second bank. See page {b.n + 14} for repayment from opening. No land or finance is secured.",
        10.5,
    )
    if n == "Baghdad":
        b.link(
            "Review the phased opening of M09 and T03",
            "cities/Iraq/First-lines/Field-book.pdf",
        )
    else:
        b.link(
            "Compare London, Sydney, Dubai and Tokyo on page 3 of the investment book",
            "cities/Iraq/Iraqi-Railway-Company/Investment-plan.pdf",
        )


def proposal(b, i, r, results, detail, annual, weights, files, offers, loans):
    n = r["name"]

    def case(k):
        return results[n, k]

    a = case(PRIMARY)
    launch = offers[n, PRIMARY, "buyer"]
    investment(
        b,
        i,
        n,
        a,
        launch,
        offers[n, "fares alone", "buyer"],
        case("matched more staff"),
    )
    lines, points, d = network(r, detail, files)
    plan = service_plan(r)
    work = plan["service"]
    for l, x in zip(lines, work, strict=True):
        if l["code"] != x["line"]:
            raise ValueError("Mixed service identity")
        l.update(active=x["active"], seconds=x["seconds"], km_year=x["train_km"])
    engineering_pages(b, i, r, a, lines, points, d, results, files, plan)

    def page(t):
        b.page(n, t)

    page("Passenger market and fares")
    b.kpis(
        (f"{a['trip_km']:.1f} km", "Mean trip"),
        (price(a["ticket"]), "Mean fare"),
        (num(a["annual_paid_m"] * 1e6 / 365), "Paid trips / day"),
    )
    b.p(
        f"Project {num(a['opening_population'])} residents by opening. Test {D['journeys']} journeys per person daily and {a['rail_share']:.0%} rail use among trips within reach. At $1 plus $0.20 per stop and {price(a['km_rate'])}/km, retain {a['retention']:.1%} of demand and collect 95% of fares.",
        11,
    )
    b.h("How would passengers respond to a higher fare?")
    b.table(
        ["Extra / km", "Mean fare", "Paid trips", "Annual fares", "Equity IRR"],
        [
            [
                price(x["km_rate"]),
                price(x["ticket"]),
                f"{x['annual_paid_m']:.1f}m",
                money(x["fares"]),
                f"{irr:.2%}" if irr is not None else "None",
            ]
            for key in ["matched base"]
            + ["matched km " + str(k) for k in P["commercial"]["km_prices"]]
            for x in [case(key)]
            for irr in [offers[n, key, "buyer"]["irr"]]
        ],
        [95, 95, 95, 115, 109],
        21,
    )
    old = case("matched prior bid")
    b.p(
        f"The six-minute service at {price(old['km_rate'])}/km gives {num(old['annual_paid_m']*1e6/365)} paid trips a day at {price(old['ticket'])}. The bid at {price(a['km_rate'])}/km assigns 80% of demand by stops and length, 20% by nearby destinations. Neither estimate comes from ticket sales.",
        10,
    )
    b.h("Ticket sales as passenger numbers grow")
    cash = annual[n]
    build = a["build"]
    bar_rows(
        b,
        [
            (
                f"Year {build+t}   /   {ramp:.0%}   /   {cash[build+t-1]['paid_m']:.1f}m trips",
                cash[build + t - 1]["fares"],
            )
            for t, ramp in enumerate([*P["ramp"], 1], 1)
        ],
    )
    if n in D["targets"]:
        lo, hi = [case("matched range " + k) for k in ("low", "high")]
        b.p(
            f"At {num(lo['annual_paid_m']*1e6/365)} and {num(hi['annual_paid_m']*1e6/365)} paid trips daily, test {lo['rail_share']:.1%} and {hi['rail_share']:.1%} rail use. Allow {lo['fleet']} and {hi['fleet']} trains respectively. Peak service reaches {hi['max_tph']:.0f} trains per hour. "
            + (
                "Upper trial on hold above 30 per hour."
                if hi["frequency_hold"]
                else "Verify power and turnbacks."
            ),
            10,
        )
    else:
        b.p(
            f"Test {a['annual_paid_m']*1e6/a['opening_population']:.0f} paid trips per resident each year including visitors. Validate ordinary weekday, weekend and seasonal travel separately.",
            10,
        )
    b.call(
        f"At this price, at least {num(a['investor_minimum_daily'])} paid journeys a day are needed for 12% and 1.30 times loan cover. Cash per trip is after costs, reserves and debt. "
        + (
            "It includes the proposed annual service fee. The fare alone is insufficient."
            if a["availability"]
            else "Check passenger counts, shop sales and achievable rents."
        )
    )
    page("A small shopping centre at every station")
    b.kpis(
        (num(r["sites"]), "Railway shops"),
        (num(a["station_orders_m"] * 1e6 / 365 / r["sites"]), "Orders / shop / day"),
        (money(a["station_net"]), "Yearly operating profit"),
    )
    b.p(
        "Outside the gates, a 120 m² shop offers self-checkout groceries, automated coffee and hot sandwiches. One attendant works eight hours daily. Use monitored vending otherwise. Stop food sales if temperature control fails."
    )
    station(b)
    b.h(f"Who runs the railway in {a['first_service_year']}?")
    b.p(
        "Plan for driverless trains. One officer covers each station throughout the 18-hour service day, supported by ticket barriers, cameras, alarms and help points. AI prepares orders, invoices and rosters for human approval.",
        10.5,
    )
    b.table(
        ["Duty", "On duty", "Full-time roles"],
        [
            ["Station shops", "One per shop for 8 hours", num(a["station_staff"])],
            [
                "Station security",
                "One per station for 18 hours",
                num(a["security_fte"]),
            ],
            [
                "Control room",
                str(a["controller_posts"]) + " per shift",
                num(a["controller_fte"]),
            ],
            [
                "Mobile response",
                str(a["response_posts"]) + " per shift",
                num(a["response_fte"]),
            ],
            ["Administration", "Office team", num(a["admin_fte"])],
        ],
        [170, 208, 131],
        19,
    )
    b.p(
        f"Allow 1,800 duty hours per person a year after relief. Budget {money(a['automation_capex'])} for integration and station systems plus {money(a['systems_support'])} annual support. Retain maintenance and rescue. Prove safe evacuation and assistance during outages before opening.",
        10,
    )
    b.call(
        "Test five purchases per 100 paid journeys at $3.25 each, with no repeat count at transfers. "
        + (
            "Station shops lose money here. Trial smaller units."
            if a["station_net"] < 0
            else "Test peak queues, accessible payment and safe night access."
        )
    )
    street(
        b,
        n,
        r,
        a,
        launch,
        offers[n, "matched station", "buyer"],
        offers[n, "matched half sites", "buyer"],
    )
    page("What would the shops earn?")
    b.p(
        f"Allow one attendant per outlet for eight hours a day. The {r['sites']} station shops average {num(a['station_orders_m']*1e6/365/r['sites'])} orders a day at {price(a['station_sales']/a['station_orders_m'])}. Test 180 separate orders at $3.50 per neighbourhood shop at {a['blocks']} sites between stations. Exclude parcel fees."
    )
    b.table(
        ["One settled year", "Stations", "Under viaducts"],
        [
            [label, *[fmt(a[k + "_" + field]) for k in ("station", "street")]]
            for label, field, fmt in [
                ("Full-time roles", "staff", num),
                ("Customer sales", "sales", money),
                ("Stock, waste and payments", "variable", money),
                ("Staff costs", "payroll", money),
                ("Machine leases and servicing", "equipment", money),
                ("Power, security and other costs", "overhead", money),
                ("Operating profit before shared costs", "net", money),
            ]
        ],
        [242, 130, 137],
        21,
    )
    b.p(
        f"Allow {money(a['fitout'])} to fit out the shops and {money(a['shop_stock'])} for opening stock. Sales start at 60%, then 80%, then 100%. Staff and machine bills start in full. Assume suppliers maintain and replace the machines."
    )
    b.p(
        f"Add {money(a['retail']+a['services'])} of rent and {money(a['ads'])} of advertising at 70% occupancy. Deduct {money(a['upkeep'])} of shared upkeep. That leaves {money(a['commercial']-a['shop_fixed']-a['upkeep'])} a year before financing and tax."
    )
    limits = [
        ceil(
            a[k + "_fixed"]
            * 1e6
            / count
            / 365
            / (a[k + "_sales"] - a[k + "_variable"])
            * a[k + "_orders_m"]
        )
        for k, count in (("station", r["sites"]), ("street", a["blocks"]))
        if count
    ]
    b.p(
        f"To pay their own running costs, station shops need {limits[0]} orders a day each and street shops need {limits[1]}. Allow more to repay fit-out and beat rent. Check how much business nearby outlets take from one another.",
        10,
    )
    b.h("Would leasing everything be better?")
    b.table(
        ["Same fare and public payment", "Investor cash", "Value at 12%", "Equity IRR"],
        [
            [
                label,
                money(e["total_equity_calls"]),
                money(e["npv"]),
                f"{e['irr']:.2%}" if e["irr"] is not None else "—",
            ]
            for label, e in [
                ("Lease all units", offers[n, "matched leases", "buyer"]),
                ("Run shops and lease space", launch),
                ("Sell half as many orders", offers[n, "matched half orders", "buyer"]),
            ]
        ],
        [195, 110, 110, 94],
        22,
    )
    b.call(
        "The lease option removes shop costs and collects station and street rents. The half-sales test keeps staff and equipment. Pilot both formats and compare cash after costs with signed rental offers before rolling out."
    )
    page("Equipment, machinery and UK content")
    b.p(
        f"We propose to include {money(a['contract'])} of the {money(a['installed'])} construction budget in the export contract. That leaves {money(a['installed']-a['contract'])} outside the export contract. Seek origin evidence for each item before assigning it to a supplier."
    )
    split(
        b,
        [
            ("UK equipment and advice", a["uk_target"]),
            ("Iraqi and other suppliers", a["contract"] - a["uk_target"]),
        ],
    )
    for group, items in weights.items():
        b.table(
            [group + " enquiry", "Share", "Allowance"],
            [
                [label, f"{pct}%", money(a["contract"] * pct / 100)]
                for label, pct in items.items()
            ]
            + [
                [
                    "Subtotal",
                    f"{sum(items.values())}%",
                    money(a["contract"] * sum(items.values()) / 100),
                ]
            ],
            [310, 65, 134],
            23,
        )
    b.h("What must suppliers prove?")
    b.p(
        f"Target {money(a['uk_target'])} of UK origin in the proposed equipment and advice contract. Document local value added. Remove direct Iraqi purchases from any export claim unless specifically accepted by UKEF."
    )
    b.call(
        "Require comparable delivered prices, machine capacity, service tooling, software rights, training hours and imported input declarations. These budgets are provisional allocations."
    )
    page("Construction capital and borrowing")
    b.kpis(
        (str(build) + " years", "Construction"),
        (str(P["years"] - build) + " years", "Service"),
        ("15 / 20 years", "Two loan terms"),
    )
    funding(b, a)
    b.p(
        f"Allow 2% for fees, 5% on buyer credit for insurance and 0.5% yearly on undrawn loans. Draw {money(a['loan']/build)} yearly. Accrued interest adds {money(a['opening_debt']-a['loan'])}. Repay in years {build+1} to {build+20}. The 9% bank starts at 20% and 60% of normal payments."
    )
    b.h("How much difference does the interest rate make?")
    b.table(
        ["Buyer rate", "Opening debt", "Peak payment", "Investor NPV"],
        [
            [
                f"{x['rate']:.2%}",
                money(x["opening_debt"]),
                money(x["annual_payment"]),
                money(offers[n, x["scenario"], "buyer"]["npv"]),
            ]
            for x in [*(case("matched " + str(rate)) for rate in P["rates"][:-1]), a]
        ],
        [83, 136, 145, 145],
        23,
    )

    b.call(
        f"Pay {money(launch['signing_cash'])} at signing for formation, the deposit and up-front charges. Total investor cash of {money(launch['through_opening'])} by opening includes that payment, {money(launch['working'])} for operations and {money(launch['debt_reserve'])} in debt reserves."
    )
    cash = [dict(x, equity_cash=launch["flows"][x["year"]]) for x in cash]
    city_chart(b, n, a, cash)
    page("The 35-year cash schedule")
    b.p(
        f"Nominal USD millions. Fares and costs rise {P['inflation']:.0%} a year from opening. Net cash includes fees and reserves. The {money(launch['signing_cash'])} paid at year zero reduces later investor calls. Build shows gross works before deposit credit.",
        10,
    )
    b.table(
        [
            "Year",
            "Build",
            "Loan",
            "Receipts",
            "Running",
            "Reserve",
            "Debt pay",
            "Net cash",
        ],
        [
            [
                x["year"],
                *[
                    f"{v:,.1f}"
                    for v in [
                        x["capital"],
                        x["draw"],
                        x["fares"] + x["commercial"] + x["service_fee"],
                        x["opex"],
                        x["reserve"],
                        x["debt_service"],
                        x["equity_cash"],
                    ]
                ],
            ]
            for x in cash
        ],
        [41, 67, 65, 71, 60, 65, 66, 74],
        14.6,
        9,
    )
    b.p(
        f"Renewal and exit bills total {money(sum(x['renewal_or_exit'] for x in cash))}. At expiry the renewal fund returns {money(cash[-1]['release'])}. Working cash and debt reserves return another {money(launch['working']+launch['debt_reserve'])}. No land or asset sale is credited.",
        10,
    )
    b.link(
        "Annual ledger including interest, reserve balances and renewal payments",
        "cities/Iraq/Iraqi-Railway-Company/annual.csv",
    )
    page("Investment decision and risks")
    b.kpis(
        (money(launch["npv"]), "Investor NPV at 12%"),
        (f"{launch['min_dscr']:.2f}x", "Lowest debt cover"),
        (
            price(a["steady_cash_per_trip"]),
            "Net incl. fee / trip" if a["availability"] else "Net cash / trip",
        ),
    )
    b.table(
        ["Scenario", "Cash to open", "Annual IRR", "Cover", "Investor NPV"],
        [
            [
                label,
                money(e["through_opening"]),
                f"{e['irr']:.2%}" if e["irr"] is not None else "None",
                f"{e['min_dscr']:.2f}x",
                money(e["npv"]),
            ]
            for label, k in [
                ("Proposed terms", PRIMARY),
                (
                    ("10% fewer trips", "matched ten percent fewer")
                    if n in PRIORITIES
                    else ("50% demand", "matched lower")
                ),
                ("No trading or rents", "matched no rent"),
                ("More staff", "matched more staff"),
                ("Without service fee", "matched private"),
                ("Walk reach only", "matched walk"),
                ("70% debt, 90% trips", "matched lower leverage"),
                ("65% debt, 90% trips", "matched resilient"),
                ("Flat prices", "matched flat"),
                ("Frozen fares", "matched frozen fares"),
                ("Price response", "matched response"),
                ("Single lender", "matched buyer"),
                ("Build +10%", "matched overrun"),
            ]
            for e in [offers[n, k, "buyer"]]
        ],
        [129, 103, 86, 65, 126],
        15.8,
        9.7,
    )
    b.p(
        f"With {P['inflation']:.0%} inflation, the real return is {(1+launch['irr'])/(1+P['inflation'])-1:.2%}. Test $1.30 per $1 due. Both lower debt cases lose 10% of trips. Walk reach excludes public fees. Returns exclude tax.",
        10.0,
    )
    b.h("SWOT for this concession")
    risk = offers[n, "matched overrun", "buyer"]
    swot(
        b,
        f"One team maintains {a['fleet']} standard trains and serves {r['sites']} stations.",
        f"Commit {money(launch['through_opening'])} before service. Building takes {a['build']} of the 35 concession years.",
        f"Test shops at {r['sites']} stations and {a['blocks']} street units. Pilot sales first.",
        f"A 10% overrun takes cash to {money(risk['through_opening'])}. Check soil, utilities and currency.",
        size=9.2,
    )
    prompt = loans["prompt repayment"]
    stress = offers[n, "matched lower", "buyer"]
    rate = f"{prompt['irr']:.1%}" if prompt["irr"] is not None else "unresolved"
    b.p(
        f"Pay interest during construction and full instalments from opening, with 10% fewer trips and no public fee. Test {money(prompt['through_opening'])} cash and {money(prompt['bank'])} bank debt. Cover is {prompt['cover']:.2f}x. Equity IRR is {rate}.",
        10.1,
    )
    if a["availability"] or not prompt["screen"]:
        b.p(
            "On hold. Revisit the scope, finance and willingness to pay before requesting public support.",
            10.6,
        )
    else:
        b.p(
            f"Survey first. Test land and prices. Half demand could require {money(stress['later_calls'])} in later calls.",
            10.6,
        )
    b.link(
        "Compare borrowing structures and actual investor cash",
        "cities/Iraq/Iraqi-Railway-Company/financing.csv",
    )


def report(path, base, results, detail, rows, annual, first, view, stages):
    weights = tomllib.loads(ORIGIN.read_text())
    if [sum(x.values()) for x in weights.values()] != [
        100 * P["uk_share"],
        100 * (1 - P["uk_share"]),
    ]:
        raise ValueError("Origin budget drift")
    files = {ORIGIN, SOURCE}
    offers = investor_cases(path.parent, results, annual, rows)
    parallel(path.parent, results, annual)
    from .brief import brief

    from .starter import book as field_book

    first_folder = path.parent.parent / "First-lines"
    brief(
        path.with_name("Investor-brief.pdf"),
        rows,
        results,
        offers,
        files,
        weights,
        first,
        view,
        stages,
    )
    field_book(first_folder / "Field-book.pdf", first, view, files, weights)
    from . import handbook

    handbook.pages(first_folder / "Procurement-and-finance.pdf", first)
    write_csv(
        first_folder / "origin-budget.csv",
        [
            row
            for k, v in first["candidate"].items()
            for row in allocation(v["terms"], weights)
        ],
    )
    write_csv(
        path.parent / "independent.csv",
        [
            summary(
                results[n, PRIMARY],
                offers[n, PRIMARY, "buyer"],
                offers[n, "fares alone", "buyer"],
                *[
                    offers[n, k, "buyer"]
                    for k in (
                        "matched private",
                        "matched walk",
                        "matched lower leverage",
                        "matched resilient",
                    )
                ],
            )
            for r in rows
            for n in [r["name"]]
        ],
    )
    from .procurement import fleet_enquiry

    service_rows = []
    checks = []
    equipment = []
    for r in rows:
        n = r["name"]
        for k in (
            PRIMARY,
            "matched strong",
            "matched concentrated",
            "matched range low",
            "matched range high",
        ):
            if (n, k) not in results:
                continue
            a = results[n, k]
            e = offers[n, k, "buyer"]
            plan = service_plan(
                r,
                a["market_scale"],
                concentrated=k == "matched concentrated",
            )
            if k == PRIMARY:
                equipment.extend(fleet_enquiry(plan))
            checks.append(
                dict(
                    network=n,
                    scenario=k,
                    opening_population=a["opening_population"],
                    mapped=sum(g["mapped"] for g in r["travel"]),
                    near=sum(g["near"] for g in r["travel"]),
                    rail_share=a["rail_share"],
                    before_price_daily=plan["trips"] / 365,
                    paid_daily=a["annual_paid_m"] * 1e6 / 365,
                    km_rate=a["km_rate"],
                    ticket=a["ticket"],
                    prior_paid_daily=results[n, "matched prior bid"]["annual_paid_m"]
                    * 1e6
                    / 365,
                    original_fleet=r["fleet"],
                    active=a["active_trains"],
                    spares=a["fleet"] - a["active_trains"],
                    fleet=a["fleet"],
                    max_tph=a["max_tph"],
                    train_km=a["annual_train_km"],
                    gates=a["extra_gates"],
                    extra_stock_m=a["extra_stock"],
                    extra_infrastructure_m=a["extra_infrastructure"],
                    extra_opex_m=a["extra_operations"],
                    installed_m=a["installed"],
                    opex_m=a["opex"],
                    equity_m=e["total_equity_calls"],
                    irr=e["irr"],
                    dscr=e["min_dscr"],
                    review=(
                        "Frequency hold"
                        if a["frequency_hold"]
                        else "Financial hold" if not a["screen"] else "Survey required"
                    ),
                )
            )
            for line, m in zip(plan["service"], plan["markets"], strict=True):
                base_fare = fare(m["stops"])
                ticket = base_fare + a["km_rate"] * m["km"]
                paid = (
                    line["daily"]
                    * (ticket / base_fare) ** a["elasticity"]
                    * PROFILE["collection_fraction"]
                )
                service_rows.append(
                    dict(
                        network=n,
                        scenario=k,
                        **line,
                        km_per_trip=m["km"],
                        stops_per_trip=m["stops"],
                        ticket=ticket,
                        paid_daily=paid,
                    )
                )
    write_csv(path.parent / "demand.csv", checks)
    write_csv(path.parent / "service.csv", service_rows)
    write_csv(path.parent / "equipment.csv", equipment)
    staffing = []
    for r in rows:
        n = r["name"]
        old = results[n, "matched previous"]
        for label in [PRIMARY, "matched more staff"]:
            a = results[n, label]
            e = offers[n, label, "buyer"]
            staffing.append(
                dict(
                    network=n,
                    scenario=label,
                    sites=r["sites"],
                    street_units=a["blocks"],
                    **{
                        key: a[key]
                        for key in (
                            "first_service_year",
                            "driver_posts",
                            "security_posts",
                            "controller_posts",
                            "response_posts",
                            "security_fte",
                            "controller_fte",
                            "response_fte",
                            "admin_fte",
                            "station_staff",
                            "street_staff",
                            "station_payroll",
                            "street_payroll",
                            "removed_payroll",
                            "rail_payroll",
                            "systems_support",
                            "automation_capex",
                        )
                    },
                    annual_opex=a["opex"],
                    annual_saving_vs_previous=old["opex"] - a["opex"],
                    equity=e["total_equity_calls"],
                    irr=e["irr"],
                    min_dscr=e["min_dscr"],
                )
            )
    write_csv(path.parent / "staffing.csv", staffing)
    separate = path.parent / "Proposals"
    separate.mkdir(exist_ok=True)
    b = Book(path)
    opening(b, base, results, weights, files, offers, rows, first, stages)
    cash = defaultdict(list)
    for x in annual:
        if x["scenario"] == PRIMARY:
            cash[x["name"]].append(x)
    with path.with_name("origin-budget.csv").open("w") as f:
        writer = None
        for i, r in enumerate(rows):
            if b.n != 29 + 15 * i:
                raise ValueError("Chapter pagination")
            for line in allocation(results[r["name"], PRIMARY], weights):
                if writer is None:
                    writer = csv.DictWriter(
                        f, fieldnames=list(line), lineterminator="\n"
                    )
                    writer.writeheader()
                writer.writerow(line)
            proposal(
                b,
                i,
                r,
                results,
                detail,
                cash,
                weights,
                files,
                offers,
                first["funding"][r["name"]],
            )
            single = Book(separate / (r["name"] + ".pdf"), r["name"])
            proposal(
                single,
                0,
                r,
                results,
                detail,
                cash,
                weights,
                files,
                offers,
                first["funding"][r["name"]],
            )
            if single.n != 15 or single.y > 784:
                raise ValueError(r["name"])
            single.c.save()
    annex(b, files, first)
    gallery(b, files)
    from . import delivery_pages, reserve_pages, feeder_pages

    reserve_pages.pages(b, stages["review"], "chapter21")
    delivery_pages.pages(b, stages, files)
    feeder_pages.pages(b, *stages["feeders"], files, key="chapter23")
    delivery_pages.standalone(
        path.parent.parent / "Baghdad-stages" / "Delivery-and-costs.pdf", stages, files
    )
    if b.y > 784:
        raise ValueError(("Final page overflow", b.y))
    b.c.save()
    if (
        b.n
        != 329
        + len(PLATES)
        + delivery_pages.COUNT
        + reserve_pages.COUNT
        + feeder_pages.COUNT
    ):
        raise ValueError("Check book pagination")
    return sorted(files)
