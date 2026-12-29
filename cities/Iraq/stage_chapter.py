"""The same ten investment and cash pages in the brief and the reference."""

from .book import money, num, price, INK, SEA, SLATE, MIST, WHITE, GOLD
from reportlab.lib.utils import simpleSplit
from .basemap import contexts
from .stage_publication import URL, view, year_end_renewals
from .stage_orders import orders, NETWORK
from .raises import PEAK
from .funding import ASSUMPTIONS

RUST = "#a14625"
BLUE = "#396397"
LINKS = ASSUMPTIONS["references"]


def tag(v):
    return f"{v:,.1f}" if abs(v) >= 0.05 else "0"


def pct(v):
    return f"{v:.1%}" if v is not None else "Review"


def series_chart(b, rows, fields, legend, *, height=103):
    """Stack the two parts of each cash amount. State the total above each bar."""
    top = b.y
    span = 504 / len(rows)
    cols = SEA, GOLD
    totals = [sum(row[k] for k in fields) for row in rows]
    b.box(43, top, 509, height + 69, WHITE)
    for i, t in enumerate(legend):
        left = 57 + 240 * i
        b.box(left, top + 11, 10, 7, cols[i])
        b.txt(left + 16, top + 18, t, 9.4, INK, True, width=215)
    baseline = top + height + 43
    for j, (row, amount) in enumerate(zip(rows, totals, strict=True)):
        x = 46 + span * j
        y = baseline
        for k, c in zip(fields, cols, strict=True):
            dy = row[k] * height / max(totals)
            y -= dy
            b.box(x + 0.18 * span, y, span * 0.64, dy, c)
        b.txt(x + 0.8 * span, y - 5, tag(amount), 9.3, INK, True, True, width=span - 7)
        b.txt(
            x + span * 0.5 - 9, baseline + 16, "Y" + str(row["year"]), 9.2, SLATE, True
        )
    b.y += height + 84


def swot(b, strengths, weaknesses, opportunities, threats, size=10):
    """A printed two-by-two with an action attached to each investment risk."""
    for row in (
        ("Strengths", strengths, "Weaknesses", weaknesses),
        ("Opportunities", opportunities, "Threats", threats),
    ):
        cells = [
            (row[i], simpleSplit(row[i + 1], "Helvetica", size, 226)) for i in (0, 2)
        ]
        leading = size * 1.26
        h = 32 + max(len(lines) for _, lines in cells) * leading
        for col, (head, lines) in enumerate(cells):
            x = 43 + 257 * col
            color = RUST if col else SEA
            b.box(x, b.y, 252, h, WHITE if col else MIST)
            b.box(x, b.y, 3, h, color)
            b.txt(x + 12, b.y + 16, head, 10.7, color, True)
            for j, line in enumerate(lines):
                b.txt(x + 12, b.y + 18 + (j + 1) * leading, line, size, INK)
        b.y += h + 5
    b.y += 8


def timeline(b, facilities):
    top = b.y
    b.box(43, top, 509, 142, WHITE)
    for i in range(10):
        x = 156 + i * 39
        b.txt(x + 6, top + 19, "Y" + str(i + 1), 9, SLATE, True)
        b.box(x, top + 23, 0.7, 88, MIST)
    for i, f in enumerate(facilities):
        s = f["start"] / 4
        n = f["opening"] / 4 - s
        y = top + 28 + i * 42
        b.txt(55, y + 17, "Stage " + str(i + 1), 11, INK, True)
        b.box(156 + s * 39, y, n * 39 - 1, 26, SEA)
        b.txt(165 + s * 39, y + 17, "Build and test", 10, WHITE, True)
        b.box(156 + (s + n) * 39, y, (10 - s - n) * 39 - 1, 26, GOLD)
        b.txt(164 + (s + n) * 39, y + 17, "In service", 10, INK, True)
    b.txt(
        55,
        top + 128,
        "35 years from the first close. A later order has fewer years to earn its return.",
        10,
        SLATE,
    )
    b.y += 156


def chapter(b, p, files, first):
    start = b.n
    plan = p["full"]
    a, both = p["order"]
    t = plan["terms"]
    case = p["cases"]
    f, g = plan["facilities"]
    years = plan["annual"]
    own = plan["investors"]
    issue = p["issue"]
    limits = p["limits"]
    peak = limits["buyer_peak"]
    escalated = case["build inflation"]["facilities"]
    bridge = case["advance invoices"]
    late = max(plan["quarterly"], key=lambda x: x["before_reimbursement"])
    pro1, pro2 = case["pro rata bank"]["facilities"]
    maxbank = case["all local debt"]
    alone = p["first"]["terms"]
    bd = p["boundary"]
    index = 0

    def page(title):
        nonlocal index
        index += 1
        b.page(f"Baghdad    /    Capital plan    /    {index:02}", title)

    def detail(label, key):
        return [label, money(f[key]), money(g[key])]

    def link(label, key):
        b.link(label, URL + key)

    page("Two investment decisions, a year apart")
    b.p(
        "Invite a lead investor to form the Iraqi company with $200m, then seek another $200m from a second investor after a year. Set a $2bn funding limit for each stage of one Baghdad concession.",
        12,
    )
    b.kpis(
        (money(f["total"]), "Stage 1 including finance"),
        (money(g["total"]), "Stage 2 including finance"),
        (f"{both['km']:.1f} km", "If both proceed"),
    )
    audit = p["delivery"]
    opening = audit["packages"][0]
    dates = audit["calendars"]
    first_date, second_date = dates["two closes"]
    sooner, sooner_ring = dates["earlier resized loans"]
    accelerated = audit["cash"]["earlier resized loans"]
    timeline(b, plan["facilities"])
    b.h("What the investors must secure before each order")
    b.table(
        ["Sources in US dollars", "Stage 1", "Stage 2 addition"],
        [
            detail("First subscription", "anchor"),
            detail("Other equity commitments", "partner"),
            detail("Proposed export buyer loan", "buyer"),
            detail("Iraqi or syndicated bank loan", "bank"),
            detail("Total funding", "total"),
        ],
        [221, 143, 145],
        22,
        10,
    )
    b.p(
        f"Obtain written commitments for the entire first order before starting works. If Stage 2 falls through, proceed only with all Stage 1 loans and equity secured. Its estimated annual return on all equity is {pct(alone['irr'])}. The founder receives {pct(alone['lead_irr'])} if everyone buys shares at the same price.",
        10.8,
    )
    b.call(
        "Confirm the proposed fixed prices and passenger volumes. First release $150,000 for governance within a $1.5m diligence cap. Protect the remaining subscription until the conditions are met."
    )
    link("Read the full capital plan and supporting schedules", "README.md")

    page("The railway these two orders could buy")
    b.p(
        "Complete the M09 and M15 rings and run T03 towards Abu Ghraib and Khan Bani Saad. The second order adds the outer ring M16, the airport line T01 and a shorter urban connection, U01.",
        11,
    )
    b.map(view(), list(contexts("Baghdad", files)))
    b.p(
        "Concept alignment. Streets and land uses © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.3,
    )
    b.table(
        ["After each opening", "Stage 1", "Both stages"],
        [
            [
                "Route km  /  ground km",
                *[f"{x['km']:.1f}   /   {x['ground']:.1f}" for x in (a, both)],
            ],
            [
                "Stations  /  trains",
                *[f"{x['sites']}   /   {x['fleet']}" for x in (a, both)],
            ],
            ["Residents within an 800 m walk", num(a["near"]), num(both["near"])],
            [
                "Mature paid journeys per day",
                num(f["additional_paid"]),
                num(t["daily"]),
            ],
            [
                "Solar contribution to electricity",
                *[pct(x["solar_gwh"] / x["load_gwh"]) for x in (a, both)],
            ],
        ],
        [240, 130, 139],
        20.3,
        9.8,
    )
    from .starter import capture_warning

    b.p(
        "Survey the shorter eastern sections within Stage 1. " + capture_warning(first),
        10.3,
    )
    link("Explore the six routes and locate the 202 stations", "network.svg")

    page("How far would $2 billion go?")
    b.p(
        f"Stage 1 allows ${opening['installed_per_km']:.2f}m per route km installed and ${opening['funded_per_km']:.2f}m through opening. Ask for the railway, depots, yards, factory and solar land on the same 35-year concession.",
        11,
    )
    b.table(
        ["Where the money goes", "Stage 1", "Stage 2 addition"],
        [
            detail("Build, fit out and test", "installed"),
            detail("Interest before passengers board", "interest"),
            detail("Lender fees at signing", "fee"),
            detail("Allowance for insurance", "premium"),
            detail("Fees on undrawn loans", "undrawn_fee"),
            detail("Half the peak annual debt payment", "debt_reserve"),
            detail("Three months of operations", "working"),
            detail("Formation and field studies", "seed"),
            detail("Total including liquidity", "total"),
            ["Room left within $2bn", money(-f["gap"]), money(-g["gap"])],
        ],
        [233, 135, 141],
        22,
        10,
    )
    b.h("What the first construction order buys")
    packs = opening["packages"]
    resources = opening["resources"]
    b.table(
        ["Direct package", "Quantity", "Per unit", "Total"],
        [
            [
                "Stations and access",
                f"{opening['site_count']} sites",
                price(packs["stations"]["average_usd"] / 1e6) + "m",
                money(packs["stations"]["direct_m"]),
            ],
            [
                "Trains with spares",
                f"{opening['fleet']} sets",
                price(packs["trains"]["average_usd"] / 1e6) + "m",
                money(packs["trains"]["direct_m"]),
            ],
            [
                "Depots, before control",
                f"{opening['depots']} depots",
                price(opening["depot_m"] / opening["depots"]) + "m",
                money(opening["depot_m"]),
            ],
            [
                "Train works and tooling",
                f"{num(opening['hall_m2'])} m²",
                "One campus",
                money(opening["factory_m"]),
            ],
            [
                "Control and rescue",
                "Shared",
                "Included once",
                money(opening["control_m"] + opening["recovery_m"]),
            ],
        ],
        [190, 107, 110, 102],
        19.5,
        9.8,
    )
    b.p(
        f"The bill includes {money(resources['road_plant_m'])} for road haulage and crane work, and {money(resources['machine_hire_m'])} for train factory hire. Some operators come with the plant. Verify crew rates, fuel, standby and service vehicles before signing.",
        10.4,
    )
    b.p(
        f"Allow {resources['identified_hours']/1e6:.2f} million hours across construction and train production. The train steelwork and assembly rates need a pilot. Obtain separate bids for site labour, training and commissioning.",
        10.4,
    )
    b.call(
        f"Only {money(-f['gap'])} remains in Stage 1. At 3% yearly construction inflation the orders rise to {money(escalated[0]['total'])} and {money(escalated[1]['total'])}. Get fixed bids or fund the difference."
    )
    link(
        "Inspect the package drawings, machinery and paid hours",
        "Delivery-and-costs.pdf",
    )

    page("What could UK credit unlock?")
    b.p(
        "Ask OpenSourceRail UK to document each export order and prove the UK origin of goods and services. Invite an Iraqi bank to arrange the local loan with other lenders.",
        11.2,
    )
    b.table(
        ["Proposed terms", "Stage 1", "Stage 2 addition"],
        [
            detail("Export contract to verify", "contract"),
            detail("Within it, UK value at 20%", "uk"),
            [
                "Other supply within the contract",
                money(f["contract"] - f["uk"]),
                money(g["contract"] - g["uk"]),
            ],
            detail("15% buyer cash on signature", "deposit"),
            detail("85% possible buyer loan", "buyer"),
            detail("Works outside the package", "local"),
            detail("Separate bank borrowing", "bank"),
        ],
        [224, 140, 145],
        23,
        10,
    )
    b.h("Could 10% bank funding and 5% equity work?")
    b.p(
        f"On the first export contract that would be {money(f['ten_percent'])} from a bank and {money(f['five_percent'])} in equity. Ask UKEF whether the buyer may borrow part of its contribution. Here the buyer pays the entire 15% in cash. A guarantee protects the lender. The company still owes every payment.",
        10.8,
    )
    b.p(
        "Even if all $2bn qualified, a $1.7bn loan would leave $300m down. A $200m cheque falls $100m short. Only part of the proposed railway is export work.",
        10.7,
    )
    b.call(
        f"Enquire separately about eligible local costs. The OECD ceiling for Iraq would be {money(f['local_ceiling'])} and {money(g['local_ceiling'])} on these packages. No such support is counted. Each order needs a fresh decision."
    )
    b.p(
        f"Even if banks lent against all local works, the two orders would still need {money(maxbank['terms']['additional'])} beyond the two subscriptions. Cover falls to {maxbank['terms']['coverage']:.2f}x, below the 1.30x limit.",
        10.1,
    )
    b.p(
        f"The two buyer loans need {money(t['buyer'])} of commitments. Outstanding principal peaks at {money(peak['buyer_balance'])} at the end of quarter {peak['q']}. Verify country capacity and the locations with UKEF at both closes. No funds are reserved.",
        10.3,
    )
    b.link("UKEF buyer credit, eligibility and lender responsibilities", LINKS["buyer"])
    b.link("Direct payment from the buyer's own resources", LINKS["repayment"])
    b.link(
        "Check UKEF’s country guidance and location conditions for Iraq",
        LINKS["country"],
    )
    link(
        "Read the origin, country and OECD limits and the proposed UK work", "README.md"
    )

    page("When would investors pay in?")
    b.p(
        "Invite Iraqi industrial groups and infrastructure funds to commit the other equity. Call it at the start of each construction year. Keep subscriptions for each order in separate accounts.",
        11.3,
    )
    b.h("Equity due at the start of each year   /   $m")
    series_chart(
        b,
        years[:8],
        ("anchor", "partner"),
        ("Lead and second investors", "Other equity participants"),
    )
    b.table(
        ["Year", "Stage 1 calls", "Stage 2 calls", "Total paid in", "To date"],
        [
            [
                str(j + 1),
                *[
                    tag(
                        sum(z["anchor"] + z["partner"] for z in rows[j * 4 : j * 4 + 4])
                    )
                    for rows in plan["accounts"]
                ],
                tag(x["equity"]),
                tag(sum(y["equity"] for y in years[: j + 1])),
            ]
            for j, x in enumerate(years[:8])
        ],
        [65, 109, 109, 113, 113],
        20.8,
        9.6,
    )
    b.p(
        f"At month 12, draw {money(years[1]['partner'])} for the first order alongside the second investor's $200m. Without other shareholders, Stage 1 exhausts its available cash during quarter {f['first_unfunded']}, even with the planned loans. Stage 2 would run short in quarter {g['first_unfunded']} from formation.",
        10.8,
    )
    b.call(
        "Require evidence of funds, notice periods, a replacement investor and the right to defer the next order. Agree how missed payments affect votes and ownership."
    )
    link("Check the two construction accounts quarter by quarter", "tranches.csv")

    page("Following the money through opening")
    b.p(
        f"At the first close, pay {money(f['cash_at_close'])} for formation, the export deposit, lender fees and the premium allowance. At the second close allow {money(g['cash_at_close'])}. Pay for completed work quarterly. Keep certified invoices, proof of origin and bank statements together.",
        11.1,
    )
    b.h("Construction and lending   /   $m")
    b.table(
        ["Year", "Equity", "Buyer loan", "Bank loan", "Works", "Interest", "Other"],
        [
            [
                str(x["year"]),
                *[
                    tag(x[k])
                    for k in (
                        "equity",
                        "buyer_draw",
                        "bank_draw",
                        "works",
                        "build_interest",
                    )
                ],
                tag(sum(x[k] for k in ("formation", "fees", "premium", "undrawn_fee"))),
            ]
            for x in years[:8]
        ],
        [44, 72, 89, 84, 78, 76, 66],
        20,
        9.4,
    )
    b.p(
        f"Commit the bank loans at each close. Use local works equity first and start bank draws in quarters {f['first_bank_draw']} and {g['first_bank_draw']}. Lending on every invoice from day one would take the orders to {money(pro1['total'])} and {money(pro2['total'])}. Both would exceed $2bn.",
        10.3,
    )
    b.p(
        f"Pay contractors directly on loan draw dates. Paying invoices first could leave a {money(late['before_reimbursement'])} gap in quarter {late['q']}. A separate 90-day credit line for each order adds {money(bridge['terms']['all_in']-t['all_in'])} in fees and interest. Both orders then exceed $2bn.",
        10.4,
    )
    b.h("How much of the closing balance is free?   /   $m")
    b.table(
        ["Year", "To build", "Working + debt", "Renewals", "Free", "Total cash"],
        [
            [
                str(x["year"]),
                *[
                    tag(x[k])
                    for k in (
                        "end_cash",
                        "liquidity",
                        "renewal_balance",
                        "available",
                        "cash",
                    )
                ],
            ]
            for x in years[5:9]
        ],
        [49, 80, 116, 87, 78, 99],
        21,
        9.3,
    )
    b.p(
        f"Year 8 ends with {money(years[7]['cash'])}. Of this, {money(years[7]['available'])} is accumulated operating surplus. Keep it until the second stage opens. With lender consent, using year 7 surplus for construction could reduce the year 8 equity call by {money(case['reuse surplus']['terms']['retained'])}. Keep the commitment available until the money arrives.",
        10.7,
    )
    link(
        "Reconcile opening cash, receipts, payments and earmarked balances",
        "quarterly.csv",
    )

    page("Can passenger fares cover the debt?")
    weakest = min(
        (q for q in case["90% traffic"]["quarterly"] if q["service"] > 0),
        key=lambda q: q["cfads"] / q["service"],
    )
    b.p(
        f"Test {num(f['additional_paid'])} paid journeys a day on the first three lines, rising to {num(t['daily'])} on all six. Charge an average $2 after passes and discounts. Give each new group of riders three years to reach full volume, starting at 60% and then 80%.",
        11,
    )
    b.h("Fares after operations and renewal deposits   /   $m")
    selected = [years[i - 1] for i in (7, 8, 9, 10, 11, 15, 20, 25, 28)]
    bars = [
        dict(year=x["year"], surplus=x["cfads"] - x["service"], service=x["service"])
        for x in selected
    ]
    series_chart(
        b,
        bars,
        ("service", "surplus"),
        ("Paid to the two lenders", "Left after loan payments"),
        height=85,
    )
    b.table(
        ["Year", "Fares", "Running", "Renewals", "Loans due", "Cover"],
        [
            [
                str(x["year"]),
                *[tag(x[k]) for k in ("receipts", "operating", "provision", "service")],
                f"{x['cover']:.2f}x",
            ]
            for x in selected[:7]
        ],
        [45, 96, 91, 96, 102, 79],
        20,
        9.5,
    )
    b.p(
        "Pay the 7.5% buyer loan half-yearly over 15 years and the 9% bank loan quarterly over 20. Start when each order opens. Fares and costs rise 3% a year. Both loans end by year 28.",
        10.6,
    )
    b.call(
        f"With 10% fewer trips, annual cover falls to {case['90% traffic']['terms']['coverage']:.2f}x. Quarter {weakest['q']} generates {money(weakest['cfads'])} against {money(weakest['service'])} due. Retain cash for the gap. Stage 2 alone covers {case['90% traffic']['facilities'][1]['incremental_cover']:.2f}x in this test and {g['incremental_cover']:.2f}x at full demand."
    )
    b.p(
        f"The year 35 transfer budget of {money(years[-1]['renewal_bill'])} includes {money(year_end_renewals(plan))} for new traction batteries on the second fleet. Check the agreed condition of the trains at handback.",
        10.2,
    )
    link("Open all 35 years of cash flows and debt balances", "annual.csv")

    page("What would a $200m stake earn?")
    lead = own["start_investor"]
    founder, _, entrant, _ = issue["groups"][4:]
    b.p(
        "Pay the founding investor according to the shares held when the company distributes cash. Later investors buy shares as their commitments are called. The price they pay changes the founder's ownership and return.",
        11.3,
    )
    b.kpis(
        (f"{lead['fraction']:.2%}", "Founder after new issues"),
        (f"{lead['irr']:.2%}", "Annual founder return"),
        ("Year " + str(int(lead["payback_year"])), "Cash recovered by"),
    )
    b.h("If all investors pay the same price per share")
    b.table(
        ["Investor", "Paid in", "Share", "Year 9 cash", "Annual IRR"],
        [
            [
                who,
                money(v["paid"]),
                f"{v['fraction']:.2%}",
                money(v["fraction"] * years[8]["paid_out"]),
                f"{v['irr']:.2%}",
            ]
            for who, k in [
                ("Founder", "start_investor"),
                ("Second investor", "second_investor"),
                ("Later subscribers", "partner"),
                ("All shareholders", "all"),
            ]
            for v in (own[k],)
        ],
        [135, 104, 71, 102, 97],
        23,
        9.6,
    )
    b.p(
        f"First possible payout in year 9 is {money(years[8]['paid_out'])}, including earlier retained cash. Year 10 is {money(years[9]['paid_out'])}. IRR measures the annual return on each investor's actual payment dates. It excludes tax and any exit sale. The first dividend is unusually large.",
        10.8,
    )
    b.h("What should the second investor pay per share?")
    b.p(
        f"At one price the founder loses {money(-issue['groups'][0]['gain'])} of present value by expanding. Test a price of {issue['midpoint']:.2f} times the first issue for Stage 2 shares. The founder would retain {founder['fraction']:.2%} and earn {founder['irr']:.2%} annually. The second investor would earn {entrant['irr']:.2%}. Total railway cash stays the same.",
        10.8,
    )
    b.call(
        "At 10% lower demand, no price preserves the early investors’ present value while giving the second investor 12%. Check demand and obtain an independent valuation at the second close."
    )
    link(
        "Compare the two issue prices, ownership and value by investor",
        "issues.csv",
    )

    page("Baghdad SWOT and financial risks")
    swot(
        b,
        "Three connected routes share local production, spares and maintenance. The loan test relies on fares alone.",
        f"First-of-kind assembly and a narrow margin. One quarter at full borrowing costs {money(opening['full_draw_quarter_m'])} in interest.",
        "Secure sites and test faster assembly. Pilot shops and advertising before borrowing against them.",
        "Survey utility conflicts and heat exposure. Secure currency cover for dinar fares and US dollar debt.",
    )
    b.h("What could change the investment?    /    $m")
    tests = [
        ("two closes", "Proposed two orders"),
        ("first only", "Second raise fails"),
        ("second delayed", "One year later"),
        ("90% traffic", "10% fewer journeys"),
        ("75% traffic", "25% fewer journeys"),
        ("collection loss", "15% lost in conversion"),
        ("build inflation", "Works rise 3% a year"),
        ("fixed fares", "Freeze ticket prices"),
        ("higher rate", "11% bank rate"),
        ("no buyer loan", "No buyer loan"),
        ("higher receipt", "$2.50 with fewer trips"),
        ("longer export term", "22-year export enquiry"),
    ]
    b.table(
        ["Condition", "Stage 1", "Stage 2", "Cover", "Lead IRR", "Result"],
        [
            [
                name,
                tag(case[key]["facilities"][0]["total"]),
                tag(case[key]["facilities"][1]["total"]) if c["stages"] == 2 else "—",
                f"{c['coverage']:.2f}x",
                pct(c["lead_irr"]),
                (
                    "Pass"
                    if c["screen"]
                    else "Over $2bn" if not c["within_envelopes"] else "Fails"
                ),
            ]
            for key, name in tests
            for c in (case[key]["terms"],)
        ],
        [157, 78, 73, 59, 72, 70],
        19.2,
        9.2,
    )
    b.p(
        "Hold loans fixed for traffic, currency, rate and inflation tests. Resize for fare and term changes. Test a 4% loss of trips per 10% fare rise. Cover measures annual cash per dollar of debt service.",
        10.2,
    )
    b.p(
        f"Count at least {num(t['first_threshold'])} daily paid trips for 1.30x cover. A $2.50 fare allows a bigger loan and higher fees. Hold the loans fixed and Stage 1 needs {money(case['higher receipt fixed loans']['facilities'][0]['total'])}. Without indexation, the founder earns {case['no indexing']['terms']['lead_irr']:.2%}.",
        10.5,
    )
    b.call(
        "Require passenger counts, signed prices, site rights and independent safety review before releasing the construction money."
    )
    link("Review all funding tests, including failed structures", "tests.csv")

    page("Which lines justify a second raise?")
    b.p(
        "Compare the next order with finishing the first three lines alone. The table discounts all shareholder cash flows to formation at 12% a year. A positive addition means the extension creates value at that rate.",
        11,
    )
    items = []
    for key, c in case.items():
        if key != "two closes" and not key.startswith("add "):
            continue
        r = c["terms"]
        scheme = orders()[PEAK][r["option"]]
        h = c["facilities"][-1]
        items.append(
            [
                " + ".join(scheme["codes"][len(NETWORK["first"]) :]),
                f"{h['km']:.1f}",
                num(h["additional_paid"]),
                tag(h["total"]),
                tag(r["npv"] - alone["npv"]),
            ]
        )
    b.table(
        ["Extension", "km", "New trips/day", "Cost ($m)", "Added value ($m)"],
        items,
        [142, 50, 103, 88, 126],
        23,
        9.7,
    )
    b.h("Test M16, T01 and U01 as the full second order")
    b.p(
        f"The outer ring, the airport line and U01 add an estimated {money(bd['incremental_npv'])} of value. Count at least {num(bd['required_extra'])} extra paid trips a day at maturity to match stopping after Stage 1. The test assumes {num(g['additional_paid'])}. Count airport workers, residents and passengers separately.",
        10.9,
    )
    b.p(
        "The shorter M16 and U01 option gives the greatest financial value but leaves out the airport. Protect T01 and seek an airport commitment if the passenger evidence is weak. Keep T02 and T04 for later funding decisions.",
        10.9,
    )
    b.h("Could service open one year earlier?")
    b.p(
        f"Allow {first_date['duration']//12} years to build and test Stage 1 and {second_date['duration']//12} years from the second close for Stage 2. M16 alone takes {second_date['deck']-second_date['site']:.1f} months of deck work. Ask for {sooner['duration']//12} and {sooner_ring['duration']//12} years with the same trains, depots and factory, and {sooner['stations']['teams']} first-order station teams instead of {first_date['stations']['teams']}. Keep six months for trials.",
        10.6,
    )
    b.p(
        f"Recheck loans. At 90% traffic, unchanged borrowing gives {audit['cash']['earlier fixed loans']['cover']:.3f}x cover. Resize it to restore 1.30x. Call {money(accelerated['annual_equity_first_m'])} at formation and {money(accelerated['annual_equity_second_m'])} at month 12. The founder could earn {accelerated['lead_irr']:.2%} before acceleration costs.",
        10.6,
    )
    b.call(
        "Authorise the 90-day survey. Protect the first commitments. Choose one Baghdad programme because the short, staged and full networks overlap."
    )
    link(
        "See site dates, labour and plant, and what each bid must cover", "DELIVERY.md"
    )
    if b.n != start + 10 or b.y > 784:
        raise ValueError(("Capital chapter pagination", b.n, b.y))
