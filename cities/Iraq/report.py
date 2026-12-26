"""Render the investment committee reader from the same scenarios as the CSV."""

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from .finance import P, fare
from .regional import CITIES

NAVY = "#102f42"
TEAL = "#006f6b"
GOLD = "#e9ad48"
PAPER = "#f6f5ef"
RED = "#a23e27"
WHITE = "#ffffff"


def report(path, base, bids, results, detail):
    c = Canvas(str(path), pagesize=(595, 842), invariant=1)
    c.setTitle("Iraqi Railway Company | Private concession investment plan")
    c.setAuthor("OpenSourceRail | Iraq planning study")

    def rect(x, y, w, h, color):
        c.setFillColor(HexColor(color))
        c.rect(x, 842 - y - h, w, h, stroke=0, fill=1)

    def text(x, y, s, size=11, color=NAVY, bold=False, right=False):
        font = "Helvetica-Bold" if bold else "Helvetica"
        w = c.stringWidth(s, font, size)
        if (x - w if right else x) < 0 or (x if right else x + w) > 594:
            raise ValueError(s)
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        (c.drawRightString if right else c.drawString)(x, 842 - y, s)

    def para(y, s, width=501, x=46, size=11, color=NAVY):
        for line in simpleSplit(s, "Helvetica", size, width):
            text(x, y, line, size, color)
            y += size * 1.4
        return y

    def title(y, s):
        text(46, y, s, 15, TEAL, True)

    def page(i, section, heading):
        if i > 1:
            c.showPage()
        rect(0, 0, 595, 842, PAPER)
        text(
            46, 42, "IRAQI RAILWAY COMPANY     /     " + section.upper(), 9, TEAL, True
        )
        rect(46, 56, 503, 1, TEAL)
        text(46, 101, heading, 25, NAVY, True)
        rect(46, 788, 503, 1, NAVY)
        text(
            46,
            808,
            "OPENSOURCERAIL     /     INVESTMENT STUDY                                      26 DEC 2026",
            9,
        )
        text(549, 808, f"{i:02d}   /   07", 9, TEAL, True, True)

    def table(y, cols, rows, h=23, size=10):
        for i, row in enumerate(rows):
            rect(46, y, 503, h, NAVY if not i else WHITE if i % 2 else "#e4edeb")
            for j, (x, v) in enumerate(zip(cols, row, strict=True)):
                text(
                    x,
                    y + h * 0.68,
                    v,
                    size,
                    WHITE if not i else NAVY,
                    not i or j == 0,
                    j > 0,
                )
            y += h
        return y

    def money(x):
        return f"${x:,.1f}m".replace("$-", "-$")

    def bn(x):
        return f"${x/1000:,.2f}bn"

    def total(k):
        return sum(a[k] for a in base)

    def row(name, key="central"):
        return results[name, key]

    d = row("Diwaniyah")
    b = bids["Diwaniyah"]
    bad = row("Diwaniyah", "bid downside")
    m = row("Mid-Euphrates")
    page(1, "Decision paper", "Iraqi Railway Company")
    rect(46, 126, 503, 222, NAVY)
    text(65, 167, "A 35-year private rail concession", 23, WHITE, True)
    text(
        65,
        194,
        "One entry charge across connected services. A separate bid for each network.",
        12,
        WHITE,
    )
    for x in range(80, 550, 85):
        rect(x, 279, 9, 69, "#608792")
        rect(x - 12, 276, 33, 10, "#608792")
    rect(46, 269, 503, 8, GOLD)
    for x in (85, 188, 291, 394):
        c.setFillColor(HexColor(WHITE))
        c.roundRect(x, 577, 99, 36, 8, fill=1, stroke=0)
        for n in range(5):
            rect(x + 7 + n * 18, 236, 13, 13, TEAL)
        rect(x + 5, 256, 89, 3, TEAL)
    title(387, "Decision requested")
    para(
        412,
        "Fund a limited demand survey and supplier enquiry in Diwaniyah. Withhold construction equity. At central prices, none of the 18 city proposals meets both the 12% pre-tax equity hurdle and 1.30 times minimum debt coverage.",
    )
    for x, v, label in [
        (46, bn(total("installed")), "18 city installations"),
        (224, money(b["ceiling"]), "Diwaniyah cost ceiling"),
        (406, f"${b['ticket']:.2f}", "Mean pilot fare"),
    ]:
        text(x, 509, v, 22, TEAL, True)
        text(x, 530, label, 10)
    title(580, "The investment question")
    para(
        606,
        f"Can contractors deliver the same five Diwaniyah lines below {money(b['ceiling'])} while cutting operating and replacement costs too? The central estimate is {bn(d['installed'])}. The ceiling depends on about 76 million paying trips a year and a loan that has yet to be negotiated.",
    )
    para(
        704,
        "The proposed Iraqi operator would take demand risk. A proposed UK OpenSourceRail company would manage design and export procurement. Land rights, finance, fares, supplier origin and physical acceptance all require independent confirmation.",
        size=10,
    )
    page(2, "First procurement", "What would make Diwaniyah pay?")
    para(
        134,
        "Diwaniyah allows the largest relative move from the low estimate toward central costs before the investment test fails. Seek prices for 61.7 route-km, five lines and 84 trainsets. Retain the full service, accessible stations and safety scope.",
    )
    items = [
        ("Installed cost", "installed"),
        ("Construction equity incl. fee", "construction_equity"),
        ("Annual fare receipts", "fares"),
        ("Annual operations", "opex"),
        ("Annual renewal deposit", "reserve"),
        ("Annual loan payment", "annual_payment"),
        ("Equity present value at 12%", "equity_npv"),
        ("Minimum debt cover", "min_dscr"),
        ("Cash per paid trip", "steady_cash_per_trip"),
    ]

    def val(x, k):
        if k == "min_dscr":
            return f"{x[k]:.2f}x"
        if k == "steady_cash_per_trip":
            return f"${x[k]:.2f}"
        return money(x[k])

    table(
        203,
        [54, 337, 436, 541],
        [["USD", "Central", "Target bid", "Lower traffic"]]
        + [[label, *[val(x, k) for x in (d, b, bad)]] for label, k in items],
        24,
    )
    para(
        467,
        "The target and lower-traffic cases both use 7.5% debt and exclude all rent. The target uses 75% of the assumed trip profile. Lower traffic uses 50%. Cash per trip is measured after operating costs, reserves and debt in a mature repayment year, before tax and equity recovery.",
        size=10,
    )
    title(552, "A bid price is only half the test")
    para(
        578,
        f"The trial uses {b['bid_weight']:.1%} of the distance from low to central costs across capital, operations and each renewal year. It leaves a margin below the ceiling. No contractor has offered these terms. Mature traffic must reach {b['required_paid_daily']:,.0f} paid journeys per day to clear both tests.",
    )
    para(
        684,
        "Commission household and station interviews, count ordinary and pilgrimage days separately, and compare door-to-door travel cost with taxis and cars. Require independent ridership review before a binding offer. The trial cash surplus per passenger does not represent a dividend.",
    )
    page(3, "Network selection", "Eighteen city concessions")
    para(
        132,
        "Central cases use a 7.25% loan and illustrative rents. The last column shows the installed ceiling at 7.5% without rents as all costs move together. A dash means even the low case fails that test.",
        size=10,
    )
    table(
        187,
        [54, 214, 293, 368, 461, 541],
        [["City", "Route km", "Cost $m", "Ticket", "Cash / trip", "Limit $m"]]
        + [
            [
                a["name"],
                f"{a['km']:.1f}",
                f"{a['installed']:,.0f}",
                f"${a['ticket']:.2f}",
                f"${a['steady_cash_per_trip']:.2f}".replace("$-", "-$"),
                f"{bids[a['name']]['ceiling']:,.0f}" if a["name"] in bids else "-",
            ]
            for a in base
        ],
        23,
    )
    title(665, "Baghdad sets the largest funding challenge")
    a = row("Baghdad")
    para(
        689,
        f"The eight-service network has 256 sites and 227 trainsets. Its six-minute service uses the city's 700-place train. The model assumes {a['stops']:.1f} intervals per journey. Validate long-trip demand before relying on a ${a['ticket']:.2f} average fare. The combined land and utility allowance stays in the estimate pending a split.",
        size=10,
    )
    page(4, "Regional alternative", "Mid-Euphrates railway")
    para(
        132,
        "Join Karbala, Hilla (Hillah) and Najaf under one timetable and ticket. Replace the three standalone bids in any portfolio that takes this option. Through passengers pay the entry charge once.",
    )
    rect(46, 196, 503, 249, WHITE)

    def xy(n):
        lat, lon = detail["points"][n]
        return 85 + (lon - 44) * 460, 225 + (32.63 - lat) * 290

    for route, color in zip(detail["routes"], [TEAL, "#b65b2b"]):
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(4)
        for start, end in zip(route["stops"], route["stops"][1:]):
            x, y = xy(start)
            u, v = xy(end)
            c.line(x, 842 - y, u, 842 - v)
    for name in detail["points"]:
        x, y = xy(name)
        c.setFillColor(HexColor(NAVY))
        c.circle(x, 842 - y, 5, fill=1, stroke=0)
        dx, dy = {
            "Karbala": (-36, -10),
            "Karbala Airport": (-94, 4),
            "Najaf": (-36, 13),
            "Al Hindiyah": (2, -13),
        }.get(name, (11, 4))
        text(x + dx, y + dy, name, 10, NAVY, True)
    text(364, 228, "AIRPORT LINE", 10, TEAL, True)
    text(364, 250, "TOWNS LINE", 10, "#b65b2b", True)
    para(
        307,
        "Indicative links only. North is up. Survey the terminal entrances, river crossings and transfer walks.",
        148,
        364,
        10,
    )
    table(
        462,
        [54, 275, 369, 458, 541],
        [["Regional service", "Route km", "One way", "Running sets", "End fare"]]
        + [
            [
                label,
                f"{r['km']:.1f}",
                f"{r['minutes']:.0f} min",
                str(r["active"]),
                f"${fare(len(r['legs_km'])):.2f}",
            ]
            for label, r in zip(["Airport line", "Towns line"], detail["routes"])
        ],
    )
    para(
        561,
        f"Every 15 minutes in each direction for 18 hours. Allow {detail['fleet']} regional sets including spare trains. The additions need {bn(detail['increment']['base']['capital'])} before UK sourcing adjustments. Including the three city systems gives {bn(m['installed'])} installed and {money(m['opex'])} annual operations.",
    )
    title(650, "Keep the regional option in development")
    para(
        676,
        f"Annual fare receipts of {money(m['fares'])} leave too little for the {money(m['reserve'])} reserve and {money(m['annual_payment'])} loan payment. Count connecting passengers once in a regional survey. Test an airport-first phase against the existing road journey before reserving land.",
    )
    page(5, "Commercial plan", "One ticket and a station business")
    para(
        135,
        "Charge $1 on entry and $0.20 for every station interval travelled. A passenger travelling three stops, changing trains and travelling two more pays $2.00. Record the linked trip at exit. Offer cash reloads and accessible gates.",
    )
    for i, n in enumerate([1, 3, 5, 10, 15]):
        y = 219 + i * 30
        text(46, y, str(n) + (" stop" if n == 1 else " stops"), 11)
        rect(124, y - 11, 86, 13, NAVY)
        rect(210, y - 11, 86 * (fare(n) - 1), 13, TEAL)
        text(540, y, f"${fare(n):.2f}", 11, NAVY, True, True)
    para(
        373,
        "Dark blue shows entry. Green shows distance charged by stops. A five-stop return on 22 workdays costs $88 per month before feeder travel. Test this against local disposable income and shared taxi fares. Price any concessionary pass and identify its funding.",
        size=10,
    )
    title(466, "Lease commercial rights for the concession term")
    table(
        488,
        [54, 396, 541],
        [
            ["Net income assumption", "Annual unit rate", "18 cities / year"],
            ["Viaduct advertising", "$6,000 per route-km", money(total("ads"))],
            ["Two kiosks per access site", "$12,000 per unit", money(total("shops"))],
            ["150 m² under each site", "$40 per m²", money(total("other"))],
        ],
        26,
    )
    para(
        625,
        "Assume 70% occupancy and tenant-funded fit-out. Tender 24-hour convenience shops, coffee and fast food as a chain. Lease separate space for lockers, parcels and cycle parking. Survey footfall and obtain minimum rents before pledging income.",
    )
    para(
        718,
        "Require public consent for subleases and signs. Protect sight lines, structural inspection, emergency access, fire separation and step-free passenger routes. No land sale or residual property value is assumed.",
        size=10,
    )
    page(6, "Capital and procurement", "How the money would move")
    para(
        133,
        "An Iraqi project company would sign each concession, collect fares, maintain the assets and return them at expiry. OpenSourceRail UK would coordinate design, training, supplier competitions and export documentation. Iraqi firms would build, assemble and maintain locally.",
    )
    title(219, "Diwaniyah target bid")
    table(
        241,
        [54, 410, 540],
        [
            ["Source or use", "Calculation", "USD"],
            ["Equipment and advice", "Proposed export contract", money(b["contract"])],
            ["UK sourcing target", "20% of that package", money(b["uk_target"])],
            [
                "Buyer contribution (15%)",
                "Included in equity",
                money(0.15 * b["contract"]),
            ],
            ["Loan draws", "85% of contract", money(b["loan"])],
            [
                "Balance at opening",
                "Draws plus accrued interest",
                money(b["opening_debt"]),
            ],
            [
                "Construction equity",
                "All residual costs and fee",
                money(b["construction_equity"]),
            ],
        ],
        24,
    )
    para(
        437,
        "Obtain UK bids for traction converters, signalling, brake controls, test equipment and engineering services. Request bills of material, origin declarations, UK hours, imported inputs and delivered prices. Compare equivalent local bids and preserve repair rights.",
    )
    title(527, "Check eligibility before relying on credit")
    para(
        553,
        "UKEF applies its usual 80:20 content test to the support requested. UK invoicing alone cannot establish origin. Buyer credit can cover up to 85% of the contract, subject to review. Obtain written confirmation of eligible content, borrower security, location, environmental and social review, fees and currency protection.",
    )
    para(
        671,
        f"The 18 city cases imply {bn(total('loan'))} in loan draws. UKEF lists £1bn to £2bn of Iraq market risk appetite. This is country-wide, with no allocation to this proposal. Seek a pilot mandate only and refinance or resize each subsequent bid separately.",
        size=10,
    )
    page(7, "Underwriting", "Conditions for an investment vote")
    title(146, "1   Secure the concession")
    para(
        172,
        "Before bidding, Iraqi counsel should confirm the awarding authority, 35-year term including construction, rent-free land schedule, utility and relocation responsibilities, commercial rights, fare indexation, early termination, lender step-in and handback standards.",
    )
    title(263, "2   Verify the price and traffic together")
    para(
        289,
        "Within 90 days of a study mandate, obtain an origin-audited tender, a ground and utilities investigation plan, airport agreements, independent traffic counts and a priced service timetable. Obtain separate safety and accessibility assessments. Do not reduce operating scope to meet the ceiling.",
    )
    title(380, "3   Test debt and equity independently")
    para(
        406,
        "Use equal year-end draws over five construction years, nine for Baghdad. Capitalise interest, then amortise over 15 years. Allow a 2% loan fee and 10% uplift on the UK share. First and second operating years earn 60% and 80% of mature receipts. Reserve cash ahead of renewals and release any surplus at expiry.",
    )
    para(
        503,
        "Reject any bid with negative equity present value at 12% or annual cash available below 1.30 times debt service. Model tax, working capital, insurance, financing premium, dinar depreciation, delays and lender reserves before approval. All study figures use flat US dollars and pre-tax cash.",
    )
    title(607, "Evidence and supporting schedules")
    links = [
        (
            "UKEF   /   Foreign content policy",
            "https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content",
        ),
        (
            "UKEF   /   Buyer Credit Facility",
            "https://www.gov.uk/guidance/buyer-credit-facility",
        ),
        (
            "UKEF   /   Iraq country cover",
            "https://www.gov.uk/guidance/country-cover-policy-and-indicators",
        ),
        (
            "Iraq National Investment Commission   /   Najaf to Karbala corridor",
            "https://investpromo.gov.iq/wp-content/uploads/2024/03/1.-Najaf-Karbala-Rev.-8.2.2024.pdf",
        ),
        (
            "OpenSourceRail   /   Iraq cost inputs, city comparisons and annual cash flows",
            "https://github.com/modernecotech/OpenSourceRail/tree/main/cities/Iraq",
        ),
    ]
    for i, (label, url) in enumerate(links):
        y = 637 + i * 24
        text(46, y, label, 10, TEAL, True)
        c.linkURL(url, (46, 842 - y - 3, 542, 842 - y + 10))
    c.save()
