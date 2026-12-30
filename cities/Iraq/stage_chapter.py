"""Phase 1 programme, production and financial risks for the shared brief."""

from .book import money, num, price, INK, SEA, SLATE, MIST, WHITE, GOLD
from reportlab.lib.utils import simpleSplit
from .stage_publication import URL
from . import raises, installation, reserve_system as rs
from math import fsum

RUST = "#a14625"
BLUE = "#396397"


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


def contrast(review, name="Order1", trial="central", funding="proposed"):
    (x,) = [
        r
        for r in review["tables"]["finance-tests"]
        if (r["network"], r["test"], r["structure"]) == (name, trial, funding)
    ]
    return x


def bar(b, entries, height=25):
    value = max(t[1] for t in entries)
    for label, v, color in entries:
        b.txt(44, b.y + height * 0.66, label, 9.4, INK, True, width=168)
        b.box(224, b.y + 5, 243, height - 10, MIST)
        b.box(224, b.y + 5, max(0.25, 243 * v / value), height - 10, color)
        b.txt(552, b.y + height * 0.66, money(v), 10, INK, True, True, width=80)
        b.y += height
    b.y += 10


def timeline(b, s):
    """All dates start at a single financial close."""
    top = b.y
    x0 = 192
    step = 355 / 54
    b.box(43, top, 509, 230, WHITE)
    b.txt(52, top + 18, "MONTH FROM CLOSE", 9, SLATE, True)
    for k in range(0, 55, 6):
        x = x0 + k * step
        b.txt(x - 4.7, top + 18, str(k), 9, SLATE, True)
        b.box(x, top + 24, 0.5, 195, MIST)

    def task(row, label, spans):
        y = top + 30 + row * 24
        b.txt(52, y + 10, label, 10, INK, True, width=133)
        for start, finish, col in spans:
            b.box(x0 + start * step, y, (finish - start) * step, 13, col)

    task(0, "Sites and utilities", [(0, s["routes"][0]["site"], BLUE)])
    task(1, "Prepare factory", [(0, s["series_start"], SEA)])
    task(
        2,
        f"Build {sum(r['new_sets'] for r in s['routes'])} trains",
        [(s["series_start"], s["series_finish"], SEA)],
    )
    task(3, "Qualify first train", [(s["series_start"], s["type_proving"], BLUE)])
    for n, r in enumerate(s["routes"], 4):
        task(
            n,
            r["line"] + f"   /   month {r['earn_month']}",
            [
                (r["site"], r["integrated_start"], SEA),
                (r["integrated_start"], r["earn_month"], GOLD),
                (r["earn_month"], 54, INK),
            ],
        )
    b.y += 240
    for j, (caption, c) in enumerate(
        [
            ("Construction", SEA),
            ("Parallel work", BLUE),
            ("Commissioning", GOLD),
            ("Fare collection", INK),
        ]
    ):
        left = 45 + j * 127
        b.box(left, b.y, 10, 8, c)
        b.txt(left + 15, b.y + 8, caption, 9.9, INK, True)
    b.y += 27
    b.table(
        ["Service milestone", *[r["line"] for r in s["routes"]]],
        [
            [
                "Trains ready for integration",
                *[f"Month {r['stock']:.1f}" for r in s["routes"]],
            ],
            [
                "Commissioning begins",
                *[f"Month {r['integrated_start']}" for r in s["routes"]],
            ],
        ],
        [177, 83, 83, 83, 83],
        20.5,
        10.1,
    )


def campus_diagram(b, space):
    """Stacked net areas matched to the floor order, plus an unscaled site strip."""
    top = b.y
    a = space["areas"]
    b.box(43, top, 509, 174, WHITE)
    b.txt(
        54,
        top + 18,
        "INDOOR FLOOR ALLOCATION    /    " + num(space["floor_m2"]) + " m²",
        9,
        SLATE,
        True,
    )
    blocks = [
        ("Frame cells", a["frames"], SEA),
        ("Assembly", a["assembly"] + a["subassembly"], INK),
        ("Test / repair", a["integration"], RUST),
        (
            "Kits, packs, frames",
            a["incoming"] + a["batteries"] + a["frames_in_queue"],
            BLUE,
        ),
        ("Aisles and services", a["support"] + a["cross_aisles"], "#687f86"),
        ("Unassigned floor", a["free_bays"], GOLD),
    ]
    x = 54
    for j, (label, area, colour) in enumerate(blocks):
        w = 487 * area / space["floor_m2"]
        b.box(x, top + 28, w, 41, colour)
        if w > 21:
            b.txt(x + 5, top + 53, str(j + 1), 11, INK if j == 5 else WHITE, True)
        x += w
        col = j // 3
        y = top + 86 + (j % 3) * 22
        b.box(55 + col * 247, y - 9, 9, 9, colour)
        b.txt(70 + col * 247, y, label, 9.7, INK, True)
        b.txt(290 + col * 247, y, num(area) + " m²", 9.7, SLATE, True, True)
    b.txt(
        54,
        top + 158,
        "Separate land for the proving strip, dispatch sidings, service roads and future expansion.",
        9.8,
        SLATE,
    )
    b.y += 187


def wages_page(b, review):
    wages = review["wages"]
    field = review["pair"][0]["delivery"]["installation"]
    t = installation.TERMS
    b.p(
        "Keep experienced installers with the railway from the first lift to handover. Guarantee strong pay, train people before the first lifts and promote proven crews to lead the next sites.",
        12,
    )
    b.table(
        ["Eight-hour shift", "Market IQD", "Basic IQD", "Retention", "Paid¹ USD"],
        [
            [
                x["trade"].replace("_", " ").title(),
                num(x["observed_iqd"]),
                num(x["basic_iqd"]),
                num(x["retention_iqd"]),
                price(x["worker_usd"]),
            ]
            for x in wages
        ],
        [136, 98, 95, 91, 89],
        26,
        10,
    )
    b.p(
        f"¹ Proposed daily average before individual deductions. Double the October 2026 Baghdad rate. Add {t['retention']:.0%} of basic pay for staying through agreed milestones and {t['extra_shift_premium']:.0%} extra on {t['unsocial_share']:.0%} of shifts. Verify local terms in each city. Standard hours and rest still apply.",
        10.6,
    )
    b.h("What Phase 1 pays for")
    b.table(
        ["Identified work", "USD millions"],
        [
            [
                "Guaranteed pay on " + num(field["active_hours"]) + " person-hours",
                money(field["guarantee_m"]),
            ],
            [
                "Retention and shift supplements",
                money(field["retention_m"] + field["extra_shifts_m"]),
            ],
            [
                "Employer costs, site transport and overhead",
                money(
                    field["all_in_pay_m"]
                    - field["retention_m"]
                    - field["guarantee_m"]
                    - field["extra_shifts_m"]
                ),
            ],
            [
                "Less pay already in equipment and works rates",
                money(-field["covered_m"]),
            ],
            ["Net labour to add", money(field["labour_m"])],
            ["Moving complete cars from factory to depot", money(field["transport_m"])],
            [
                "Total addition after design, assurance, risk and sourcing",
                money(field["installed_m"]),
            ],
        ],
        [363, 146],
        21.5,
        10,
    )
    b.call(
        "Pay verified time and reward skill and continuity. Protect stop-work decisions. Never link a bonus to hiding a defect, skipping an inspection or beating a lifting window."
    )
    b.p(
        "These are construction and factory allowances. Obtain payroll schedules from subcontractors. Verify wages and paydays, induction, leave, transport and cooling breaks. Operating staff have their own annual budget.",
        10,
    )


def factory_page(b, review):
    o = review["pair"][0]
    works = o["delivery"]["vehicle"]["works"]
    s, z = works["plan"], works["site"]
    options = review["founding"]["manufacturing"]["contracts"]
    company = options["Order1"]
    factory = company["items"]["works"]["installed_m"]
    offer = company["life"]["prices"]["local_proof_and_service"]["delivered_unit_usd"]
    b.kpis(
        (num(s["assembly_bays"]), "Assembly bays"),
        (f"{z['land_m2']/10000:.1f} ha", "Site with expansion"),
        (money(factory), "Fixed factory setup"),
    )
    campus_diagram(b, z)
    b.h("What if the factory has fewer orders?")
    b.table(
        [
            "First contract",
            "Trains ordered",
            "Works capacity",
            "Fixed cost per car",
            "At half order",
        ],
        [
            [
                title,
                num(item["production"]["sets"]),
                num(item["production"]["capacity_sets"]),
                f"${num(item['per_car']['ordered']['fixed_setup_usd_car'])}",
                f"${num(item['per_car']['half_order']['fixed_setup_usd_car'])}",
            ]
            for title, item in (
                ("Two lines", options["Ready"]),
                ("Three lines", options["ThreeLines"]),
                ("Phase 1", company),
            )
        ],
        [100, 98, 98, 121, 92],
        20.5,
        9.85,
    )
    b.p(
        f"The {money(factory)} plant includes production equipment. Making {num(o['cars'])} cars adds {money(company['items']['manufacture']['installed_m'])} before spares and delivery. The two-line option keeps the three-line factory to open sooner. Half orders round down to whole trains.",
        10.9,
    )
    b.p(
        f"Plan for {s['capacity_sets']} trains in {s['days']} working days. The {o['fleet']}-train order finishes near day {s['order_day']:.0f}. Store {z['storage_cars']} car kits and {z['storage_sets']} trains. Seek {z['installed_mva']:.0f} MVA. One block out leaves {z['remaining_kw']/1000:.1f} MW against {z['estimated_peak_kw']/1000:.2f} MW peak. Verify power and factory output before signing.",
        10.9,
    )
    b.p(
        f"An imported six-car train would have to cost about ${offer/1e6:.2f}m delivered with initial spares to match local costs over the term. This assumes equal performance and upkeep, with testing and service equipment retained in Iraq. Ask for binding quotes.",
        10.9,
    )
    b.link(
        "Inspect the plant quantities, crew capacity and power calculation",
        "cities/Iraq/Baghdad-stages/PRODUCTION.md",
    )


def bill(b, review):
    a = review["pair"][0]
    base = review["cases"]["Order1"][rs.PREFERRED]
    one = review["alone"]["facilities"][0]
    from .affordability import stage_bill

    bill = stage_bill(a)
    b.kpis(
        (f"${one['installed']/a['km']:.2f}m", "Installed per kilometre"),
        (f"${one['total']/a['km']:.2f}m", "Funded per kilometre"),
        (num(base["spare"]), "Reserve trains"),
    )
    keys = {
        "Guideway, track and site works": "Guideway, track and sites",
        "Trains and onboard batteries": "Trains with batteries",
        "Stations and access": "Stations and access",
        "Power, charging and storage": "Power and storage",
        "Depots, workshops and factory": "Depots and factory",
        "Installation, payroll and parallel sites": "Installation and crews",
        "Control, recovery and peak service": "Controls and recovery",
        "Design, tests, freight, sourcing and risk": "Design, freight and risk",
    }
    if set(bill) != keys.keys():
        raise ValueError("Label every Phase 1 budget item")
    groups = sorted(
        (
            (label, bill[k], SEA if i % 2 == 0 else BLUE)
            for i, (k, label) in enumerate(keys.items())
        ),
        key=lambda x: -x[1],
    )
    bar(b, groups, 24)
    b.p(
        "Stations include lifts, stairs, platform doors and lighting. The power budget covers solar panels and stationary storage. Escalators require a separate price. Design costs include commissioning, sourcing and a contingency allowance.",
        10.6,
    )
    b.h("What the depot connections cost")
    access = a["programme_bid"]["depot_access"]
    b.p(
        f"The depot budget includes {money(access['direct_m'])} for {access['links']} track connections, switches and signals. The actual length, construction method and land required could change this figure.",
        10.9,
    )
    b.h("Capacity where a failure would stop the service")
    b.p(
        f"Use {base['active']} trains at the peak in both directions. Provide a standby module at each of {base['faces']} charging faces and hold {pct(base['critical_fraction'])} spares on selected systems. Reserve depot land for {base['land_sets']} sets. The order does not build every future bay.",
        10.8,
    )
    b.link("Check the Phase 1 bill of quantities", URL + "bills.csv")


def risks(b, review):
    swot(
        b,
        "One local factory serves all four lines. The company can train people once and share crews, parts and equipment.",
        "Equity falls due before fares arrive. Secure standby funds. Verify civil quantities, wage coverage and heat loads.",
        "Open each line with its minibuses. Increase shop hours when customer demand justifies the cost.",
        "Ground, power, import delays and safety holds can block the schedule. Keep a funded fallback.",
        10.2,
    )

    b.h("Conditions for an operating concession")
    for who, task in [
        (
            "Authority",
            "Secure the corridor, depot and factory sites. Protect the street, crossings, passenger access and the right to object.",
        ),
        (
            "Company",
            "Show that the railway can run with an unavailable charger or train. Fund rectification, emergency response and renewals.",
        ),
        (
            "Banks",
            "Agree loan draw dates and the cash needed if traffic falls. Resolve foreign exchange risk on debt paid from dinar fares.",
        ),
        (
            "Independent assessor",
            "Witness braking, evacuation, emergency power and cooling trials on the proposed train. Record limits and outstanding defects.",
        ),
    ]:
        b.txt(44, b.y + 11, who, 10.9, SEA, True)
        b.y += 17
        b.p(task, 10.9)
    b.call(
        "A shareholder may bid to supply equipment. Require disclosure and abstention before the award vote. Independent reviewers should compare bids and publish reasons. The safety assessor decides separately."
    )

    b.h("Before a stock exchange exit")
    b.p(
        "Ask Iraqi counsel to check the company form, share transfers, any lock-ups and lender and concession limits on changes of control. Protect service obligations if a founder leaves.",
        10.9,
    )
    b.p(
        "Regular-market rules include at least 100 shareholders, equity at least equal to paid-in capital and distributable profits from operations in the preceding two financial years. A cash forecast cannot establish eligibility. Confirm current rules, approvals, audited accounts and buyer demand.",
        10.9,
    )
    b.link(
        "Iraqi Securities Commission   /   Regular market, Rule 6 (Arabic)",
        raises.RULES["listing"]["rules"],
    )


def sensitivity(b, review):
    """Explain exposure and remedies without a second offer or a menu of cases."""
    t = review["alone"]["terms"]
    downside = contrast(review, trial="lower demand")
    joint = contrast(review, trial="both")
    late = contrast(review, trial="joint cost delay")
    delayed = contrast(review, trial="crew delay")
    b.p(
        f"The projected {t['irr']:.2%} equity return depends on opening on time, attracting paying passengers and keeping construction within budget. The company should secure three protections before taking construction risk.",
        11.9,
    )
    b.h("1    Count real passengers and agree fares")
    b.p(
        f"If paid journeys run 10% below plan, the equity return falls to {downside['irr']:.2%}. Cash left for loan payments falls to {downside['cover']:.2f} times the amount due. Agree fares with the authority and verify demand before committing capital.",
        11.3,
    )
    b.h("2    Secure power and a reserve of cash")
    b.p(
        f"With 10% fewer trips and 25% less solar generation, annual cover is {joint['cover']:.4f}× against a {raises.MIN_COVER:.2f}× minimum. The first six months give {joint['first_six_months_cover']:.3f}×. Retain the {money(joint['first_payment_surplus_m'])} quarter 17 surplus against quarter 18’s {money(joint['second_payment_gap_m'])} gap. Agree test dates and access to the {money(review['alone']['facilities'][0]['debt_reserve'])} reserve with lenders.",
        11.3,
    )
    b.h("3    Limit the cost of late delivery")
    b.p(
        f"Slower installation could raise funding to {money(delayed['funding_m'])}. Downside cover would fall to {delayed['annual_downside_cover']:.3f}×. Revisit borrowing and equity before placing orders.",
        11.3,
    )
    b.h("When several problems coincide")
    b.p(
        f"With delays, construction inflation, fewer journeys and less solar power, funding rises to {money(late['funding_m'])}. If all payments and credit are revised before close, {money(late['equity_m'])} of equity could earn {late['irr']:.2%}. If investors have already paid the first two calls, the same amount earns {late['after_two_calls_irr']:.2%}. The extra cash earns no interest while work slips.",
        11.1,
    )
    b.call(
        f"A late change can put the return below the {raises.HURDLE:.0%} investment target. Set contractor liability for defects and delay. Cap the company’s contingency and seek a new vote for any excess."
    )
    b.link("Cash flow and supporting calculations", URL + "finance-tests.csv")
