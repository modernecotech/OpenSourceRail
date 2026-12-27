"""Investment book. The company mandates precede the individual bids."""

import tomllib, csv
from collections import defaultdict
from .inputs import HERE, ROOT
from .book import Book, SEA, SLATE, INK, WHITE, MIST, money, price, num
from .dossiers import network
from .finance import P, fare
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

    def total(k):
        return sum(a[k] for a in base)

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
        (f"{trial['irr']:.1%}", "Possible annual return"),
        ("35 years", "Concession term"),
    )
    b.h("A first concession, then a national business")
    b.p(
        "Build the company around passenger fares, station retail and local maintenance. Start with one competitive bid. The book presents 18 city opportunities and a regional alternative for the Mid-Euphrates."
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
        "Allocate each $100 of equipment, machinery and advice across two sourcing pools. The table shows proposed enquiry limits for the 18 city packages together. Iraqi and other suppliers would compete for the remaining 80%. The exercise excludes works outside the export package."
    )
    b.kpis(
        (money(total("contract")), "Combined package"),
        (money(total("uk_target")), "UK target"),
        (money(total("contract") - total("uk_target")), "Iraq or other"),
    )
    for group, items in weights.items():
        b.table(
            [group + " origin target", "Share", "Budget"],
            [
                [t, f"{pct}%", money(total("contract") * pct / 100)]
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
        ["18 networks at 70% occupancy", "Net rate per year", "Annual total"],
        [
            ["Advertising faces", "$6,000 each", money(total("ads"))],
            ["Shops and food units", "$12,000 each", money(total("shops"))],
            ["Other lettable space", "$40 per m²", money(total("other"))],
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
        j = 18 + 12 * i if i < 20 else 261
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
        "Pages 1-10 present the investment offer. Pages 11-15 explain the company and its contracts. Page 17 compares project funding. The regional alternative replaces the Karbala, Hillah and Najaf proposals. All values are planning assumptions in flat US dollars.",
        10,
    )
    b.link(
        "Supporting schedules, assumptions and model files",
        "https://github.com/modernecotech/OpenSourceRail/tree/main/cities/Iraq",
    )
    b.page("Investment book", "Portfolio funding and priorities")
    b.p(
        "These estimates exclude start-up costs and opening cash reserves. Use the investor schedule for the cost of starting with any one proposal. The regional option replaces three urban bids."
    )

    def compare(k):
        v = total(k)
        return [
            money(v),
            money(
                v
                + results["Mid-Euphrates", "central"][k]
                - sum(results[n, "central"][k] for n in ("Karbala", "Hillah", "Najaf"))
            ),
        ]

    b.table(
        ["Central estimate", "18 cities", "With regional bid"],
        [
            [t, *compare(k)]
            for t, k in [
                ("Installed capital", "installed"),
                ("Export package", "contract"),
                ("Target UK supply", "uk_target"),
                ("Loan draws", "loan"),
                ("Construction equity", "construction_equity"),
                ("Mature annual fares", "fares"),
                ("Annual operations", "opex"),
                ("Annual reserves", "reserve"),
                ("Annual debt in overlap", "annual_payment"),
                ("Equity NPV at 12%", "equity_npv"),
            ]
        ],
        [205, 144, 160],
        24,
    )
    b.h("First 90 days after a development mandate")
    b.p(
        "Days 1-30. Secure access for surveys and obtain lender feedback on the proposed borrower. Days 31-60. Count trips and invite matched quotations in Diwaniyah. Days 61-90. Reconcile scope with manufacturers and obtain an independent review of the ridership and credit case."
    )
    b.p(
        "Diwaniyah has the most room for prices to rise above the low estimate. It needs about 194,375 paid journeys a day once demand settles. Test that threshold before commissioning detailed design."
    )
    b.call(
        "UKEF lists £1bn to £2bn of country-wide appetite for Iraq, subject to location review. Seek support project by project. The portfolio totals do not represent available financing."
    )
    b.link("UKEF  /  Country cover and market risk appetite", COVER)


def proposal(b, i, r, results, detail, annual, weights, files, offers):
    n = r["name"]

    def case(k):
        return results[n, k]

    a = case("central")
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
        f"At full use we assume {r['trips']/1e6:.1f} million journeys a year. We plan for 75% of those trips and collect 95% of fares. Passengers pay $1 plus $0.20 per stop, even when changing trains."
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
                ("50%", case("half demand")),
                ("75%", a),
                ("100%", case("full demand")),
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
        f"To earn 12% at the current cost, the average fare would have to reach {price(a['hurdle_fare'])}. Some people might stop using the train at that price."
    )
    page("Stations and commercial income")
    ads = r["ad_km"] * P["ad_per_km"]
    shops = r["sites"] * P["shop_per_site"]
    area = r["sites"] * P["under_per_site_m2"]
    rent = a["shops"] + a["ads"] + a["other"]
    b.kpis(
        (str(r["sites"]), "Access sites"),
        (num(shops), "Proposed outlets"),
        (money(rent), "Net annual rent"),
    )
    b.table(
        ["Use", "Potential scale", "Unit / year", "Net at 70%"],
        [
            ["Viaduct advertising", f"{ads:.1f} km", "$6,000/km", money(a["ads"])],
            ["Shop and food leases", f"{shops} units", "$12,000", money(a["shops"])],
            ["Other commercial area", f"{area:,} m²", "$40/m²", money(a["other"])],
        ],
        [170, 122, 104, 113],
        28,
    )
    b.p(
        "Use one advertising face per eligible kilometre as a planning average. Test two outlets and a separate 150 m² parcel per site. Obtain signed access and lease boundaries before accepting these quantities."
    )
    station(b)
    b.p(
        f"Commercial income covers {rent/a['opex']:.1%} of annual railway operations. Removing it changes equity present value by {money(a['equity_npv']-case('no leases')['equity_npv'])}. Test utility bills and tenancy demand independently of ridership."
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
            for x in (case("7%"), a, case("7.5%"))
        ],
        [83, 136, 145, 145],
        23,
    )
    launch = offers[n, "central", "buyer"]
    b.call(
        f"If this city goes first, investors would need {money(launch['through_opening'])} by opening day, including start-up costs and cash reserves. They would need another {money(launch['later_calls'])}. Count the cost of setting up the company only once."
    )
    city_chart(b, n, a, cash)
    page("The 35-year cash schedule")
    b.p(
        "US$ millions. Net cash includes loans received, fees, loan payments and any unused reserves returned. Negative amounts mean investors must pay in. Receipts combine tickets and net leases.",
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
                        x["fares"] + x["commercial"],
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
    page("Investment decision and next enquiry")
    b.kpis(
        (money(a["equity_npv"]), "Equity NPV at 12%"),
        (f"{a['min_dscr']:.2f}x", "Lowest debt cover"),
        (price(a["steady_cash_per_trip"]), "Net cash / trip"),
    )
    b.table(
        ["Scenario", "Installed", "Annual cost", "Cover", "Equity NPV"],
        [
            [
                label,
                money(case(k)["installed"]),
                money(case(k)["opex"]),
                f"{case(k)['min_dscr']:.2f}x",
                money(case(k)["equity_npv"]),
            ]
            for k, label in [
                ("low cost", "Low costs"),
                ("central", "Central"),
                ("high cost", "High costs"),
                ("no leases", "No rent"),
                ("stress", "Combined stress"),
                ("opportunity", "Low cost, full use"),
            ]
        ],
        [127, 107, 95, 72, 108],
        23,
        10,
    )
    b.p(
        "Annual cost is operating expenditure. Stress uses high prices, half traffic, 7.5% and no rent. Low cost with full use also excludes rent at 7.5%. Coverage is the lowest annual cash after operations and reserves divided by debt service.",
        10,
    )
    if (n, "bid") in results:
        bid = case("bid")
        bad = case("bid downside")
        b.h("Ask for a firm price")
        b.p(
            f"At 7.5% with zero rent the installed ceiling is {money(bid['ceiling'])} if associated costs fall together. The {money(bid['installed'])} trial also needs annual operations at {money(bid['opex'])} and deposits at {money(bid['reserve'])}."
        )
        b.p(
            f"The railway needs {num(bid['required_paid_daily'])} paid trips a day once demand settles. The 75% case yields {money(bid['equity_npv'])} equity NPV and {bid['min_dscr']:.2f}x minimum cover. At 50% use, NPV falls to {money(bad['equity_npv'])}."
        )
        launch = offers[n, "bid", "buyer"]
        b.call(
            f"As the first project, this trial needs {money(launch['through_opening'])} by opening. After setting aside start-up costs and reserves, investors could earn {launch['irr']:.1%} pre-tax equity IRR and {money(launch['npv'])} NPV. Verify price and demand before award."
        )
    else:
        b.h("Why construction should wait")
        b.p(
            f"The low estimate still fails at 75% traffic, 7.5% borrowing and zero rents. The central price requires {a['required_profile']:.1%} of the trips we assumed at full use. That exceeds our highest estimate."
        )
        b.p(
            {
                "Baghdad": "Price one connected opening phase with its own depot, airport interfaces and protected crossings. Recheck network access and demand before allocating shared costs.",
                "Basra": "Compare a smaller opening service with a full network. Obtain separate bridge and utility bids and recalculate fleet and passenger transfers.",
                "Mosul": "Reprice crossing works and station access individually. Rebuild the alternative service graph before assigning any fare income to a smaller phase.",
                "Mid-Euphrates": "Test the airport line first and compare through ticket revenue with three independent networks. Reprice the depot and interchange works for that case.",
            }[n]
        )
        b.call(
            "Even the lowest price tested falls short. Ask for new quotes and passenger counts before committing money."
        )
    b.link(
        "Review all cost, demand and rate scenarios",
        "cities/Iraq/Iraqi-Railway-Company/scenarios.csv",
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
    b = Book(path)
    opening(b, base, results, weights, files, offers, deals)
    cash = defaultdict(list)
    for x in annual:
        if x["scenario"] == "central":
            cash[x["name"]].append(x)
    with path.with_name("origin-budget.csv").open("w") as f:
        writer = None
        for i, r in enumerate(rows):
            if b.n != 17 + 12 * i:
                raise ValueError("Chapter pagination")
            for line in allocation(results[r["name"], "central"], weights):
                if writer is None:
                    writer = csv.DictWriter(
                        f, fieldnames=list(line), lineterminator="\n"
                    )
                    writer.writeheader()
                writer.writerow(line)
            proposal(b, i, r, results, detail, cash, weights, files, offers)
    annex(b, files)
    gallery(b, files)
    if b.y > 784:
        raise ValueError(("Final page overflow", b.y))
    b.c.save()
    if b.n != 260 + len(PLATES):
        raise ValueError("Check book pagination")
    return sorted(files)
