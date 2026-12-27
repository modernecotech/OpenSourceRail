"""Investment book. The company mandates precede the individual bids."""

import tomllib, csv
from collections import defaultdict
from .inputs import HERE, ROOT
from .book import Book, SEA, SLATE, INK, WHITE, MIST, money, price, num
from .dossiers import network
from .finance import P, fare
from .independent import PRIMARY, summary
from .capital import write_csv
from .pitch import pitch
from .visuals import passenger, funding_guide, city_chart, split, station, bar_rows
from .illustrations import gallery, PLATES
from .capital import REQUEST, SOURCE, SEED, investor_cases, parallel
from .annex import annex
from .chapters import engineering_pages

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
    fee = a["loan"] * P["fee"]
    b.table(
        ["Capital at financial close", "USD millions"],
        [
            ["Equipment and advisory package", money(a["contract"])],
            ["Other installed works", money(a["installed"] - a["contract"])],
            ["Financing fee allowance", money(fee)],
            ["Total uses before construction interest", money(a["installed"] + fee)],
            ["Loan draws against the package", money(a["loan"])],
            ["Buyer contribution within equity", money(a["contract"] - a["loan"])],
            [
                "Total construction equity incl. contribution",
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


def opening(b, base, results, weights, files, offers, deals):
    trial = offers["Diwaniyah", "bid", "buyer"]
    names = [a["name"] for a in base] + ["Mid-Euphrates"]

    pilot = results["Diwaniyah", PRIMARY]

    def page(title):
        b.page("Company and mandate", title)

    b.page(COMPANY, COMPANY, "company", True)
    b.p(
        "A proposal for a private Iraqi company to build and run city railways, starting in Diwaniyah.",
        14,
    )
    image = ROOT / "docs/images/v06/v06-hero-elevated-station.webp"
    files.add(image)
    b.image(image, 282)
    b.p(
        "OpenSourceRail v0.6 architectural illustration    /    Concept only, city fleets differ",
        9.5,
    )
    b.kpis(
        (money(SEED), "Founding budget"),
        (f"{trial['irr']:.1%}", "Diwaniyah trial IRR"),
        ("35 years", "Concession term"),
    )
    b.h("One investment decision for each city")
    b.p(
        "Choose one concession. Its own passengers, costs and contracts determine its return. No city pays the debts of another. Diwaniyah illustrates how the Iraqi operator and OpenSourceRail UK could work together."
    )
    b.call(
        "The pre-tax return shown requires a 58% cut in construction costs and 76 million paid trips a year. At current estimates no network meets both financial tests. Start with surveys and quotes."
    )
    passenger(b, files)
    funding_guide(b, results, offers, deals)
    pitch(b, results, offers, deals)
    page("An Iraqi operator for the full concession")
    b.p(
        "The founders would form an Iraqi holding company. Each winning bid would have a separate Iraqi project company, asset register, bank accounts and financing agreements. A city would receive one accountable operator for service quality, maintenance and passenger complaints."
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
                "Connect asset records, work orders, staffing and supervised equipment status. Keep protected train control and movement authority independent of business systems.",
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
        "Allocate each $100 of equipment, machinery and advice across two sourcing pools. The table shows proposed enquiry limits for the proposed Diwaniyah contract. Iraqi and other suppliers would compete for the remaining 80%. The exercise excludes works outside the export package."
    )
    b.kpis(
        (money(pilot["contract"]), "Diwaniyah package"),
        (money(pilot["uk_target"]), "UK target"),
        (money(pilot["contract"] - pilot["uk_target"]), "Iraq or other"),
    )
    for group, items in weights.items():
        b.table(
            [group + " origin target", "Share", "Budget"],
            [
                [t, f"{pct}%", money(pilot["contract"] * pct / 100)]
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
    a = results["Diwaniyah", "bid"]
    b.p(
        "Diwaniyah lower-cost trial before formation and liquidity reserves. A buyer-credit lender would finance up to 85% of an eligible export contract. Here sponsors fund the buyer contribution and all remaining capital and fees. See page 10 for the co-lending alternative."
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
        "Collect $1 at entry and $0.20 per station interval travelled, including the destination. Charge one entry across a linked transfer. Provide accessible gates, cash reloads, exit reconciliation and a process for missed taps."
    )
    b.table(
        ["Example journey", "Intervals", "One way", "22 return days"],
        [
            [s, str(k), price(fare(k)), price(44 * fare(k))]
            for s, k in [
                ("Next station", 1),
                ("Short journey", 3),
                ("Three plus two after transfer", 5),
                ("Longer commute", 10),
                ("Cross-city trip", 15),
            ]
        ],
        [200, 88, 95, 126],
        25,
    )
    b.h("Commercial rights to request")
    b.p(
        "Tender a chain of 24-hour convenience shops, coffee counters and fast-food outlets. Reserve separate parcels for parcel collection, sheltered cycle storage and other services. License viaduct signs only where access, visibility, structural loads and clearances allow."
    )
    b.table(
        ["Diwaniyah at 70% occupancy", "Net rate per year", "Annual total"],
        [
            [
                "Advertising faces",
                "$6,000 each",
                money(results["Diwaniyah", "central"]["ads"]),
            ],
            [
                "Shops and food units",
                "$12,000 each",
                money(results["Diwaniyah", "central"]["shops"]),
            ],
            [
                "Other lettable space",
                "$40 per m²",
                money(results["Diwaniyah", "central"]["other"]),
            ],
        ],
        [230, 150, 129],
        27,
    )
    b.p(
        "Assume tenant-funded fit-out. Protect emergency routes and inspection access. Ask for guaranteed net rents after utilities, staffing, vacancy, reinstatement and any public revenue share."
    )
    b.call(
        "Benchmark the complete household journey against car and taxi costs. Test discounts and any public reimbursement before committing to fare levels."
    )
    b.page("Investment book", "City proposals and technical annex", "contents", True)
    b.p(
        "Select a network below. Each chapter includes its route plan, operating assumptions, origin budgets, financing, cash flows and conditions for proceeding.",
        10.5,
    )
    for i, n in enumerate(names + ["Technical annex", "Illustrated guide"]):
        y = b.y
        j = 18 + 13 * i if i < 20 else 280
        b.box(43, y, 509, 23, MIST if i % 2 else WHITE)
        b.txt(54, y + 16, f"{i+1:02}    {n}", 11, INK, True)
        label = (
            "City proposal"
            if i < 18
            else (
                "Regional alternative"
                if i == 18
                else "System and evidence" if i == 19 else "Engineering drawings"
            )
        )
        b.txt(410, y + 16, label, 10, SLATE, False, True)
        b.txt(540, y + 16, str(j), 11, SEA, True, True)
        b.c.linkRect(
            n,
            "chapter" + str(i),
            (43, 842 - y - 23, 552, 842 - y),
            relative=0,
            thickness=0,
        )
        b.y += 24
    b.y += 12
    b.p(
        "Pages 1-10 present the investment offer. Pages 11-15 explain the company and its contracts. Page 17 explains the individual bids. The regional alternative replaces the Karbala, Hillah and Najaf proposals. All values are planning assumptions in flat US dollars.",
        10,
    )
    b.link(
        "Supporting schedules, assumptions and model files",
        "https://github.com/modernecotech/OpenSourceRail/tree/main/cities/Iraq",
    )
    b.page("Investment book", "What would make a bid worth signing?")
    b.p(
        "Each proposal has its own Iraqi borrower, loan and bank account. Each pays the full cost of starting the company. Investors can choose one project without committing to any other railway."
    )
    b.h("Start with the ticket price")
    b.p(
        "Keep the $1 entry charge and $0.20 per stop. Assume no income from shops or advertising until tenants sign. Ask suppliers for a price covering the full service, including trains, staffing and replacements."
    )
    b.h("Check the passenger count")
    b.p(
        "Start with 75% of the trips the service model suggests. Basra and Mosul need stronger demand at the low price. Their proposals test 95%. We collect fares on 95% of journeys in either case. Neither percentage comes from passenger surveys."
    )
    b.h("Where fares fall short")
    b.p(
        "Even at full modelled demand and low prices, Baghdad and Mid-Euphrates need a different contract. Each proposal shows the annual fee its authority would have to pay for reliable service at 75% demand. The fee starts only when trains run and depends on meeting agreed standards."
    )
    b.p(
        "We calculate the fee needed to reach a 12% investor return and at least $1.30 available for each $1 due to the bank. We round up to the next million dollars. No authority has agreed to pay. Check affordability, deductions and legal powers before negotiating."
    )
    b.call(
        "Do not award a concession until independent reviewers confirm the price, passenger counts, safety case, land rights and funding. A positive calculation alone cannot establish a viable business."
    )
    b.link(
        "World Bank  /  How service payments work",
        "https://ppp.worldbank.org/structuring-ppp-contract",
    )
    b.link(
        "Download the separate financial terms for each proposal",
        "cities/Iraq/Iraqi-Railway-Company/independent.csv",
    )


def investment(b, i, n, a, original, e, without):
    b.page(
        "Iraqi Railway Company",
        n + "  /  Investment proposal",
        "chapter" + str(i),
        True,
    )
    fee = a["availability"]
    years = P["years"] - a["build"]
    b.p(
        f"An Iraqi project company would build and run {a['km']:,.1f} km of railway under its own 35-year concession. Allow {a['build']} years to build and {years} years to carry passengers. No other city guarantees the debt."
    )
    if fee:
        b.call(
            f"On hold. This bid depends on the authority paying {money(fee)} each operating year for reliable service. Fares alone leave a shortfall of {money(-without['npv'])} against the investor target. No payment has been agreed."
        )
    elif a["load"] > 0.75:
        b.call(
            "Conditional on strong demand. At 75% of the planned trips the return falls short. Obtain independent passenger counts and a firm low-price bid before investing."
        )
    else:
        b.call(
            "Seek binding quotes and passenger counts. Fares alone could cover the railway at the proposed price. No public operating payment or commercial rent is assumed."
        )
    b.kpis(
        (f"{e['irr']:.2%}", "Pre-tax annual IRR"),
        (money(e["through_opening"]), "Investor cash to open"),
        (f"Year {e['payback_year']}", "Cash recovered"),
    )
    b.h("What the operator must deliver")
    b.table(
        ["Annual cash after traffic settles", "USD millions"],
        [
            ["Tickets at $1 plus $0.20 per stop", money(a["fares"])],
            ["Required public service payment", money(fee)],
            [
                "Running costs and equipment replacement fund",
                money(a["opex"] + a["reserve"]),
            ],
            [
                "Bank repayment for the first 15 service years",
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
        f"The bid assumes {num(a['annual_paid_m']*1e6/365)} paid journeys a day once demand settles. Building for {money(a['installed'])} means cutting {1-a['installed']/original['installed']:.1%} from the {money(original['installed'])} estimate. Operating and replacement costs must also fall. No supplier has committed to these prices."
    )
    b.p(
        "Request rent-free land for the line, stations, depots, factories and yards. OpenSourceRail UK would coordinate a 20% UK supply target. Iraqi and other suppliers would compete for 80%. A bank loan at 7.5% with UK Export Finance support is proposed. Neither funding nor land is secured.",
        10.5,
    )
    b.link(
        "Company background, financing examples and illustrated technical annex",
        "cities/Iraq/Iraqi-Railway-Company/Investment-plan.pdf",
    )


def proposal(b, i, r, results, detail, annual, weights, files, offers):
    n = r["name"]

    def case(k):
        return results[n, k]

    a = case(PRIMARY)
    launch = offers[n, PRIMARY, "buyer"]
    investment(b, i, n, a, case("central"), launch, offers[n, "fares alone", "buyer"])
    lines, points, d = network(r, detail, files)
    engineering_pages(b, i, r, a, lines, points, d, results, files)

    def page(t):
        b.page(n, t)

    page("Passenger market and fares")
    b.kpis(
        (f"{a['stops']:.2f}", "Average stops travelled"),
        (price(a["ticket"]), "Mean fare"),
        (num(a["annual_paid_m"] * 1e6 / 365), "Paid trips / day"),
    )
    b.p(
        f"At full use we assume {r['trips']/1e6:.1f} million journeys a year. We plan for {a['load']:.0%} of those trips and collect 95% of fares. Passengers pay $1 plus $0.20 per stop, even when changing trains."
    )
    b.table(
        ["Demand assumed", "Paid trips / year", "Fares / year", "Cash / trip"],
        [
            [
                label,
                f"{x['annual_paid_m']:.2f}m",
                money(x["fares"]),
                price(x["steady_cash_per_trip"]),
            ]
            for label, x in [
                ("50%", case("matched lower")),
                *([("75%", case("matched standard"))] if a["load"] > 0.75 else []),
                (f"Proposal {a['load']:.0%}", a),
                ("100%", case("matched full")),
            ]
        ],
        [133, 127, 132, 117],
        28,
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
    if n not in ("Baghdad", "Mid-Euphrates"):
        pop = d["city"]["population_retained_unaccepted"]
        b.p(
            f"The population estimate is {num(pop)}. Once travel settles, the plan assumes {a['annual_paid_m']*1e6/pop:.0f} paid trips per resident a year before accounting for visitors. Verify local population, competing modes and actual willingness to pay."
        )
    else:
        b.p(
            "Separate residents, airport staff, visitors and exceptional events in the survey. Match entry and exit data across services before counting any passenger as an additional fare."
        )
    b.call(
        f"At this price, at least {num(a['investor_minimum_daily'])} paid journeys a day are needed for 12% and 1.30 times loan cover. Cash per trip is after costs, reserves and debt. "
        + (
            "It includes the proposed annual service fee. The fare alone is insufficient."
            if a["availability"]
            else "The bid relies on fares alone. Survey passengers before relying on the trip count."
        )
    )
    page("Stations and commercial income")
    ads = r["ad_km"] * P["ad_per_km"]
    shops = r["sites"] * P["shop_per_site"]
    area = r["sites"] * P["under_per_site_m2"]
    rents = case("central")
    rent = rents["shops"] + rents["ads"] + rents["other"]
    b.kpis(
        (str(r["sites"]), "Access sites"),
        (num(shops), "Proposed outlets"),
        (money(rent), "Net annual rent"),
    )
    b.table(
        ["Use", "Potential scale", "Unit / year", "Net at 70%"],
        [
            ["Viaduct advertising", f"{ads:.1f} km", "$6,000/km", money(rents["ads"])],
            [
                "Shop and food leases",
                f"{shops} units",
                "$12,000",
                money(rents["shops"]),
            ],
            ["Other commercial area", f"{area:,} m²", "$40/m²", money(rents["other"])],
        ],
        [170, 122, 104, 113],
        28,
    )
    b.p(
        "Use one advertising face per eligible kilometre as a planning average. Test two outlets and a separate 150 m² parcel per site. Obtain signed access and lease boundaries before accepting these quantities."
    )
    station(b)
    b.p(
        f"These leases could cover {rent/a['opex']:.1%} of annual running costs. The investor calculation excludes this income. Confirm tenant demand and electricity costs before signing leases."
    )
    b.call(
        "Ask tenants to price 24-hour operation, waste collection, separate fire access and reinstatement. Keep maintenance routes and accessible exits outside every lease."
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
        f"The procurement target is {money(a['uk_target'])} UK origin. A preliminary 20% calculation on {money(a['loan'])} in loan draws gives {money(a['indicative_uk_on_support'])}. Obtain UKEF confirmation of recognised content and support scope."
    )
    b.call(
        "Require comparable delivered prices, machine capacity, service tooling, software rights, training hours and imported input declarations. These budgets are provisional allocations."
    )
    page("Construction capital and borrowing")
    b.kpis(
        (str(build) + " years", "Construction"),
        (str(P["years"] - build) + " years", "Service"),
        ("15 years", "Debt repayment"),
    )
    funding(b, a)
    b.p(
        f"Draw {money(a['loan']/build)} at each year end. Construction interest adds {money(a['opening_debt']-a['loan'])} to the balance at opening. Repayment starts in concession year {build+1} and finishes in year {build+P['term']}. Confirm separate cover or funding for interest."
    )
    b.h("How much difference does the interest rate make?")
    b.table(
        ["Rate", "Opening loan", "Payment / year", "Equity NPV"],
        [
            [
                f"{x['rate']:.2%}",
                money(x["opening_debt"]),
                money(x["annual_payment"]),
                money(x["equity_npv"]),
            ]
            for x in [*(case("matched " + str(rate)) for rate in P["rates"][:-1]), a]
        ],
        [83, 136, 145, 145],
        23,
    )

    b.call(
        f"Investors would need {money(launch['through_opening'])} by opening day, including start-up costs and cash reserves. This includes the full {money(SEED)} development budget. The table above excludes opening reserves and development costs."
    )
    city_chart(b, n, a, cash)
    page("The 35-year cash schedule")
    b.p(
        "US$ millions. Net cash includes loans received, fees, loan payments and any unused reserves returned. Negative amounts mean investors must pay in. Receipts include fares and any required public fee.",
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
                        x["fares"] + x["service_fee"],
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
        f"Annual deposits pay renewal and exit bills of {money(sum(x['renewal_or_exit'] for x in cash))} in total. The model releases {money(cash[-1]['release'])} at expiry. No land or asset sale is credited.",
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
                ("50% demand", "matched lower"),
                *([("75% demand", "matched standard")] if a["load"] > 0.75 else []),
                ("Full demand", "matched full"),
                *([("Fares alone", "fares alone")] if a["availability"] else []),
                ("Build +10%", "matched overrun"),
                ("Original estimate", "central"),
            ]
            for e in [offers[n, k, "buyer"]]
        ],
        [129, 103, 86, 65, 126],
        24,
    )
    b.p(
        "The annual return (IRR) includes company formation and opening reserves. NPV measures how much investors gain or lose against a 12% return in today’s dollars. Cover compares cash after operating costs and renewals with bank payments. The minimum target is 1.30.",
        10.5,
    )
    b.p(
        "Demand tests keep the proposed costs, rate and any service payment fixed. Investors fund any building overrun. The original estimate uses 75% demand, central costs, 7.25% interest and potential rent. All figures exclude tax and inflation.",
        10.5,
    )
    b.h("How much is at risk?")
    stress = offers[n, "matched lower", "buyer"]
    b.p(
        f"At 50% demand investors would need {money(stress['later_calls'])} more after opening. At the proposed demand they could receive {money(launch['positive_cash']-launch['total_equity_calls'])} above their contributions over 35 years before discounting. This includes unused reserves and no proceeds from land sales."
    )
    if fee := a["availability"]:
        b.call(
            f"Hold the bid. The fee totals {money(fee*(P['years']-build))} over the service term. It assumes full performance with no deductions. Require a funded, enforceable contract or redesign a smaller railway."
        )
    else:
        b.call(
            f"Proceed only to price and demand checks. Verify {num(a['annual_paid_m']*1e6/365)} paid journeys a day and the full cost of safe operation. Reject any bid that misses the return or loan test."
        )
    b.link(
        "Review annual investor cash including formation and opening reserves",
        "cities/Iraq/Iraqi-Railway-Company/investor-cash.csv",
    )


def report(path, base, results, detail, rows, annual):
    weights = tomllib.loads(ORIGIN.read_text())
    if [sum(x.values()) for x in weights.values()] != [
        100 * P["uk_share"],
        100 * (1 - P["uk_share"]),
    ]:
        raise ValueError("Origin budget drift")
    files = {ORIGIN, SOURCE}
    offers = investor_cases(path.parent, results, annual, rows)
    deals = parallel(path.parent, results, annual)
    write_csv(
        path.parent / "independent.csv",
        [
            summary(
                results[n, PRIMARY],
                offers[n, PRIMARY, "buyer"],
                results[n, "central"],
                offers[n, "fares alone", "buyer"],
            )
            for r in rows
            for n in [r["name"]]
        ],
    )
    separate = path.parent / "Proposals"
    separate.mkdir(exist_ok=True)
    b = Book(path)
    opening(b, base, results, weights, files, offers, deals)
    cash = defaultdict(list)
    for x in annual:
        if x["scenario"] == PRIMARY:
            cash[x["name"]].append(x)
    with path.with_name("origin-budget.csv").open("w") as f:
        writer = None
        for i, r in enumerate(rows):
            if b.n != 17 + 13 * i:
                raise ValueError("Chapter pagination")
            for line in allocation(results[r["name"], PRIMARY], weights):
                if writer is None:
                    writer = csv.DictWriter(
                        f, fieldnames=list(line), lineterminator="\n"
                    )
                    writer.writeheader()
                writer.writerow(line)
            proposal(b, i, r, results, detail, cash, weights, files, offers)
            single = Book(separate / (r["name"] + ".pdf"), r["name"])
            proposal(single, 0, r, results, detail, cash, weights, files, offers)
            if single.n != 13 or single.y > 784:
                raise ValueError(r["name"])
            single.c.save()
    annex(b, files)
    gallery(b, files)
    if b.y > 784:
        raise ValueError(("Final page overflow", b.y))
    b.c.save()
    if b.n != 279 + len(PLATES):
        raise ValueError("Check book pagination")
    return sorted(files)
