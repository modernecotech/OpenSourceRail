"""The same ten investment and cash pages in the brief and the reference."""

from .book import money, num, price, INK, SEA, SLATE, MIST, WHITE, GOLD
from reportlab.lib.utils import simpleSplit
from .basemap import contexts
from .stage_publication import URL, view
from . import raises, installation, industrial, reserve_system as rs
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


def timeline(b, orders):
    """A keyed activity diagram with a common date origin."""
    first, next_ = [o["programme_bid"] for o in orders]
    top = b.y
    left = 189
    dx = 355 / 60

    def at(month):
        return left + dx * month

    b.box(43, top, 509, 235, WHITE)
    for month in range(0, 61, 6):
        x = at(month)
        b.box(x, top + 29, 0.5, 188, MIST)
        b.txt(x - 4, top + 19, str(month), 9, SLATE, True)
    b.txt(53, top + 19, "MONTH FROM CLOSE", 9, SLATE, True)
    for j, (label, a, z, c) in enumerate(
        (
            ("Site and utilities", 0, first["routes"][0]["site"], BLUE),
            ("Build and prove factory", 0, first["series_start"], SEA),
            (
                "Produce first 135 sets",
                first["series_start"],
                first["series_finish"],
                SEA,
            ),
            ("Fleet type proving", first["series_start"], first["type_proving"], BLUE),
            ("Stage 2 sites and works", next_["start"], next_["completion"], BLUE),
            ("Next vehicle order", next_["series_start"], next_["series_finish"], SEA),
        )
    ):
        y = top + 30 + j * 20
        b.txt(53, y + 10, label, 9.4, INK, True, width=130)
        b.box(at(a), y, dx * (z - a), 12, c)
    for j, t in enumerate(first["routes"]):
        y = top + 150 + 22 * j
        b.txt(
            53,
            y + 11,
            t["line"] + "   /   fares at " + str(t["earn_month"]),
            9.6,
            INK,
            True,
        )
        b.box(at(t["site"]), y, dx * (t["integrated_start"] - t["site"]), 14, SEA)
        b.box(
            at(t["integrated_start"]),
            y,
            dx * (t["earn_month"] - t["integrated_start"]),
            14,
            GOLD,
        )
        b.box(at(t["earn_month"]), y, dx * (60 - t["earn_month"]), 14, INK)
    b.y += 244
    b.p(
        "Teal shows production or construction. Blue marks parallel work. Gold marks integrated trials. Navy is conditional passenger service.",
        9.8,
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
        "A skilled installer should be able to stay with the railway through the next order. Guarantee strong pay, train people before the first lifts and promote proven crews to lead the next sites.",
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
    b.h("What Stage 1 pays for")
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
                "Total addition after design, tests, risk and sourcing",
                money(field["installed_m"]),
            ],
        ],
        [363, 146],
        21.5,
        10,
    )
    b.call(
        "Pay verified time and reward skill and continuity. Protect stop-work decisions. Never link a bonus to hiding a defect, skipping a test or beating a lifting window."
    )
    b.p(
        "These are construction and factory allowances. Obtain payroll schedules from subcontractors. Verify wages and paydays, induction, leave, transport and cooling breaks. Operating staff have their own annual budget.",
        10,
    )


def factory_page(b, review):
    o = review["pair"][0]
    works = o["delivery"]["vehicle"]["works"]
    s, z, bill = works["plan"], works["site"], works["bill"]
    v = industrial.T
    b.kpis(
        (num(s["assembly_bays"]), "Assembly bays"),
        (f"{z['land_m2']/10000:.1f} ha", "Site with expansion"),
        (money(bill["direct_m"]), "Direct works allowance"),
    )
    campus_diagram(b, z)
    b.h("Buy the plant once. Order trains as needed.")
    b.p(
        f"The first {o['fleet']} trains need {o['cars']} cars. Staff and equip for {s['capacity_sets']} sets in two production years. At the proposed pace the order finishes on working day {s['order_day']:.0f}. The higher test ends on day {s['final_day']:.0f} of {s['days']} with one assembly bay, one end-test lane and one set road unavailable.",
        11,
    )
    b.p(
        f"Hold {z['storage_cars']} full car kits and {z['frame_buffer']} coated frames. Keep {z['storage_sets']} whole trains off the test roads. Allow {z['carriers']} internal carriers, {z['pack_docks']} battery work positions and a separate {v['trial_track_m']/1000:.1f} km proving strip. Obtain binding slots for machining, coating, cranes and static tests.",
        11,
    )
    b.p(
        f"The {z['installed_mva']:.0f} MVA connection must feed an estimated {z['estimated_peak_kw']/1000:.2f} MW peak. One block out leaves {z['remaining_kw']/1000:.1f} MW. Emergency sets provide {z['shutdown_kw']/1000:.1f} MW for safe shutdown. The construction bill buys {z['production_kwh']/1e6:.1f} GWh independently of future railway solar power.",
        11,
    )
    b.link(
        "Inspect the plant quantities, crew capacity and power calculation",
        "cities/Iraq/Reserves/README.md",
    )


def chapter(b, p, files, first):
    start = b.n
    review = p["review"]
    plan, alone = review["both"], review["alone"]
    t, stand = plan["terms"], alone["terms"]
    one, two = plan["facilities"]
    a, both = review["pair"]
    schedules = [o["programme_bid"] for o in (a, both)]
    s, u = schedules
    years = plan["annual"]
    cost = a["rates"]["optimised"]["build"]
    base = review["cases"]["Order1"][rs.PREFERRED]
    central = contrast(review)

    def page(title):
        b.page(f"Baghdad    /    Commercial proposal    /    {b.n-start+1:02}", title)

    def link(label, path):
        b.link(label, "cities/Iraq/Reserves/" + path)

    page("Two investment decisions, a year apart")
    b.p(
        "Finance three complete routes in Baghdad. Release passenger services as each route proves ready. A second subscription can fund a further order once land, service evidence and capital commitments justify it.",
        12,
    )
    b.kpis(
        (money(one["total"]), "Stage 1 funding"),
        (money(two["total"]), "Stage 2 addition"),
        (pct(stand["irr"]), "Stage 1 equity IRR"),
    )
    b.table(
        ["Sources and uses", "First order", "Second order"],
        [
            [name, money(one[k]), money(two[k])]
            for name, k in (
                ("Installed railway", "installed"),
                ("Interest during construction", "interest"),
                ("Premium allowance", "premium"),
                ("Working capital", "working"),
                ("Debt reserve", "debt_reserve"),
                ("Founding / second subscription", "anchor"),
                ("Other investors", "partner"),
                ("Buyer credit requested", "buyer"),
                ("Iraqi banks requested", "bank"),
                ("Total funding including charges", "total"),
            )
        ],
        [245, 125, 139],
        22,
        10,
    )
    b.p(
        "Include fees, formation and reserves. The last four sources fund the works and those charges. The term is 35 years from first close.",
        10.4,
    )
    separate = contrast(review, "Order2", trial="both", funding="incremental cover")
    b.p(
        f"The extension alone covers only {two['incremental_cover']:.2f}x its debt service. If lenders require each stage to stand alone under stress, limit new Iraqi debt on the extension to {money(separate['local_m'])} and raise {money(separate['equity_m'])} in equity for it.",
        10.5,
    )
    b.call(
        f"Both requests exceed the original $2bn limit, by {money(one['gap'])} and {money(two['gap'])}. Obtain new commitments or resize the works. Neither order is ready to sign."
    )
    b.link("See incremental sources, fees, origin and deposits", URL + "facilities.csv")

    page("The railway these two orders could buy")
    b.p(
        "M09 and M15 form two rings. T03 connects the rings to outer neighbourhoods. M16, T01 and U01 are the second investment decision. Use protected surface sections where crossing risk permits.",
        10.8,
    )
    b.map(view(), list(contexts("Baghdad", files)))
    b.p(
        "Streets and land uses © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.3,
    )
    b.table(
        ["Cumulative network", "First order", "With extension"],
        [
            [
                "Route km  /  ground km",
                *[f"{x['km']:.1f}   /   {x['ground']:.1f}" for x in (a, both)],
            ],
            [
                "Stations  /  trains",
                *[f"{x['sites']}   /   {x['fleet']}" for x in (a, both)],
            ],
            ["Within an 800 m walk", num(a["near"]), num(both["near"])],
            ["Paid journeys per day", num(stand["daily"]), num(t["daily"])],
            [
                "Solar share of annual use",
                *[pct(x["solar_gwh"] / x["load_gwh"]) for x in (a, both)],
            ],
        ],
        [225, 132, 152],
        20,
        9.5,
    )
    b.p(
        "The separate full Baghdad proposal includes more suburban lines. Its 2.5 million journeys are a planning target for that larger system.",
        10.2,
    )

    page("Open each line when it is ready")
    timeline(b, (a, both))
    b.table(
        ["From close", "Deck", "Connected", "Stock¹", "Trials", "Fares²"],
        [
            [
                x["line"],
                tag(x["deck"]),
                tag(x["rail"]),
                tag(x["stock"]),
                x["integrated_start"],
                x["earn_month"],
            ]
            for x in s["routes"]
        ],
        [109, 70, 96, 74, 82, 78],
        24,
        10,
    )
    b.p(
        "¹ Trains released for route integration. ² First possible fare after the month shown. Run the 12-month type programme on the pilot circuit alongside series production. Keep individual acceptance, two months of float and six months of integrated trials. The investor carries any fleet rework.",
        10.6,
    )
    b.p(
        f"Deploy {s['fronts']} road fronts, one launcher pair, {s['yards']} casting yards, {s['track_teams']} track crews and {s['station_plan']['teams']} station teams. Release utilities by district. Train crews and test controls before taking the first passengers. Allow {money(s['installed_addition_m'])} for concurrency.",
        10.6,
    )
    b.call(
        f"Trips need an independent safety decision, an accessible depot and a working interchange. Resolve {num(s['held'])} held bays. If proving starts after final delivery, plan on month {max(x['wait_for_last'] for x in s['routes'])} for the last line."
    )
    link("Review the dates, access conditions and responsibilities", "concurrent.csv")

    page("A factory built for the next order")
    factory_page(b, review)
    page("Pay skilled workers to stay")
    wages_page(b, review)

    page("What the first order includes")
    b.kpis(
        (f"${one['installed']/a['km']:.2f}m", "Installed per kilometre"),
        (f"${one['total']/a['km']:.2f}m", "Funded per kilometre"),
        (num(base["spare"]), "Reserve trains"),
    )
    groups = [
        ("Raised civil works", cost["elevated_civil"], SEA),
        ("Trains with spares", cost["vehicles"], BLUE),
        (
            "Power and storage",
            cost["line_traction_supply"] + cost["grid_charging_buffers"],
            SEA,
        ),
        ("Station packages", cost["stations_access"], BLUE),
        ("Labour and car delivery", cost["field_installation"], SEA),
        ("Track and walkways", cost["track_walkways"], BLUE),
        (
            "Factory, depots and rescue",
            cost["tooling_recovery"]
            + cost["factory_completion"]
            + cost["depots_control"],
            SEA,
        ),
        ("Parallel work fronts", cost["parallel_delivery"], BLUE),
    ]
    groups.append(
        (
            "Other works and additions",
            one["installed"] - fsum(v for _, v, _ in groups),
            SLATE,
        )
    )
    bar(b, groups, 22)
    b.p(
        "Direct packages plus the remaining works, design, tests, contingency and sourcing sum to installed cost. The station order covers step-free lifts, stairs, platform doors and lighting. Solar and batteries sit in the power account. Escalators need a separate choice.",
        10.6,
    )
    b.h("Capacity where a failure would stop the service")
    b.p(
        f"Use {base['active']} trains at the peak in both directions. Provide a standby module at each of {base['faces']} charging faces and hold {pct(base['critical_fraction'])} spares on selected systems. Reserve depot land for {base['land_sets']} sets. The order does not build every future bay.",
        10.8,
    )
    b.p(
        f"Allow {base['pv_mwp']:.1f} MWp and {base['stationary_mwh']:.1f} MWh. A quarter less solar yield cuts solar coverage from {pct(base['normal_share'])} to {pct(base['degraded_share'])}. Protect trains and emergency reserves before supplying shops or electric minibuses.",
        10.6,
    )
    b.link("Check quantities and prices for each order", URL + "bills.csv")

    page("What could UK credit unlock?")
    b.p(
        "The Iraqi company would own the concession and employ local teams. A proposed UK OpenSourceRail company would source machinery, engineering and selected equipment, transfer the production methods and document supplier origin.",
        11.7,
    )
    b.table(
        ["Proposed package", "First order", "Second order"],
        [
            [label, *[money(x[k]) for x in (one, two)]]
            for label, k in (
                ("Export contract for review", "contract"),
                ("UK content target", "uk"),
                ("15% contract contribution", "deposit"),
                ("85% buyer loan", "buyer"),
                ("Works outside that contract", "local"),
                ("If the bank supplies 10%", "ten_percent"),
                ("5% still due on the contract", "five_percent"),
                ("Other works still to fund", "works_gap_after_split"),
            )
        ],
        [245, 120, 144],
        24,
        10.2,
    )
    b.p(
        "The proposed 20% UK share is measured on the eligible package. Trace every item. The balance can include Iraqi and other-origin supply subject to acceptance. Keep local wages and civil works outside the request unless expressly approved.",
        10.8,
    )
    b.call(
        f"The proposed buyer loan covers {one['buyer']/one['installed']:.1%} of installed Stage 1. A lender guarantee would still leave the company owing the debt. No 100% project financing is assumed."
    )
    b.p(
        "The cash plan pays the full deposit in equity. A bank split would require written approval and its own debt-service calculation. Confirm country cover, borrower security, content, premium, tenor and the repayment date if part of the railway opens early.",
        10.6,
    )
    b.link(
        "UK Export Finance   /   Buyer Credit Facility",
        "https://www.gov.uk/guidance/buyer-credit-facility",
    )

    page("When would investors pay in?")
    series_chart(
        b,
        years[:5],
        ("anchor", "partner"),
        ("Lead and second subscriptions", "Other equity calls"),
        height=92,
    )
    b.table(
        ["Year / USD m", "Works", "Buyer draw", "Iraqi draw", "Equity", "Uses"],
        [
            [
                x["year"],
                *[
                    tag(x[k])
                    for k in ("works", "buyer_draw", "bank_draw", "equity", "uses")
                ],
            ]
            for x in years[:5]
        ],
        [104, 75, 92, 84, 75, 79],
        23,
        9.8,
    )
    b.p(
        f"Commit {money(years[0]['equity'])} in year one, including the $200m anchor. At signing {money(one['cash_at_close'])} falls due. Without the other subscriptions, the first order runs out of cash during quarter {one['first_unfunded']}.",
        11,
    )
    b.p(
        f"At month 12 the first order calls {money(alone['annual'][1]['equity'])}. If the second is approved, the combined call rises to {money(years[1]['equity'])}, including the new $200m. Issue no work beyond committed funds.",
        11,
    )
    b.call(
        f"Pay contractors on certified draw dates. If the company pays first, it could need up to {money(t['temporary_shortfall'])} of temporary cash across the two closes. Obtain a bridge offer before signing."
    )
    b.link("Quarterly invoices, debt, cash and distributions", URL + "quarterly.csv")

    page("What could a $200m founder earn?")
    b.p(
        "Returns use the dates and amounts investors actually subscribe and the dividends they receive. The loans help buy the railway. Lenders receive interest and principal before dividends.",
        12,
    )
    b.table(
        ["35-year concession", "First order only", "With extension"],
        [
            [label, *[fmt(x[key]) for x in (stand, t)]]
            for label, key, fmt in (
                ("Equity subscriptions", "equity", money),
                ("Minimum debt cover", "coverage", lambda v: f"{v:.3f}x"),
                ("All shareholder IRR", "irr", pct),
                ("Lead investor IRR", "lead_irr", pct),
                ("Founder ownership", "lead_fraction", pct),
                ("Equity present value gain", "npv", money),
            )
        ],
        [225, 145, 139],
        25,
        10.3,
    )
    b.p(
        f"Conditional nominal returns before tax. Discount equity at {pct(raises.HURDLE)}. The proposed $2 average fare and operating costs both rise {pct(raises.CPI)} annually from full opening. Fixed contractual debt can become easier to service. Wage inflation, currency and fare controls can reverse that result.",
        10.7,
    )
    b.h("What early service could contribute")
    rot = review["pair"][0]["programme_bid"]["battery_rotation"][0]
    b.p(
        f"Allow {money(central['early_gross_m'])} in fares before all three routes open. After running costs and renewal funding, {money(central['early_net_m'])} remains. Count 60% of ramped fares and no retail income. Rotate the {rot['assigned']} M09 trains. Using only {rot['working']} would reach {rot['fixed_cycles']:,.0f} cycles by month {rot['first_renewal_month']}, above the {rot['cycle_limit']:,} allowance.",
        10.8,
    )
    b.call(
        f"Equal-price shares dilute the founder. The second order adds {money(t['increment_npv'])} in modelled equity value at the assumed hurdle. Ask each investor to price the second issue independently."
    )
    b.link("Investor payments and distributions", URL + "subscriptions.csv")

    page("Baghdad SWOT and funding risks")
    swot(
        b,
        "A common factory and three busy corridors. Build and test a pilot before approving repeat production.",
        "Equity falls due before fares arrive. Secure standby funds. Verify civil quantities, wage coverage and heat loads.",
        "Launch each approved line and its feeders. Prove ridership, then offer another subscription.",
        "Ground, power, import delays and safety holds can block the schedule. Keep a funded fallback.",
        10.2,
    )

    def scenario(name, label, structure="proposed"):
        x = contrast(review, trial=name, funding=structure)
        return [label, money(x["funding_m"]), f"{x['cover']:.3f}x", pct(x["irr"])]

    b.table(
        ["Stage 1 sensitivity", "Funding", "Cover", "Equity IRR"],
        [
            scenario("central", "Preferred programme"),
            scenario("no interim fares", "No early sales"),
            scenario("after last train", "Sequential proving"),
            scenario("previous timing", "Former cash dates"),
            scenario("crew delay", "25% more crew time"),
            scenario("build inflation", "3% construction inflation"),
            scenario("both", "Less sun and demand"),
            scenario("both", "Reduced loans, same shock", "bank buffer"),
            scenario("joint cost delay", "Combined delay and costs"),
        ],
        [213, 109, 78, 109],
        21,
        9.8,
    )
    reserve = contrast(review, trial="both", funding="bank buffer")
    b.p(
        f"With 10% fewer rides and 25% less sunlight, cover falls below {raises.MIN_COVER:.2f}x. Ask for {money(reserve['local_m'])} of local debt and {money(reserve['equity_m'])} equity for a safer opening. The final row adds slower work, sequential proving and rising construction costs.",
        10.4,
    )
    b.call(
        "Authorise a 90-day investigation. Tender parallel work, verify the street and station counts, and obtain written land and loan terms. Keep the second order optional."
    )
    link("Inspect each stress, equity requirement and funding gap", "finance-tests.csv")
    if b.n - start != 10 or b.y > 784:
        raise ValueError(("Capital chapter pagination", b.n, b.y))
