"""The opening decision. All numbers come from the standalone route accounts."""

from itertools import accumulate
from math import ceil
from .book import Book, money, num, price, SEA, INK, MIST, WHITE, SLATE
from .basemap import contexts
from .visuals import bar_rows, curve, split
from .first_cash import O, F, OPEN, MAIN, station_rows
from .finance import P
from .funding import ASSUMPTIONS

REFERENCE = ASSUMPTIONS["references"]
from .inputs import PROFILE
from .capital import SEED, REQUEST

BENEFITS = OPEN["benefits"]
WORKSHOP = OPEN["workshop"]
SCORE = OPEN["review"]
FOLDER = "cities/Iraq/First-lines/"
COMPANY = "cities/Iraq/Iraqi-Railway-Company/"
BUYER = "https://www.gov.uk/guidance/buyer-credit-facility"
ORIGIN = "https://www.gov.uk/government/publications/ukefs-approach-to-foreign-content/ukefs-approach-to-foreign-content"
TRIAL = "Eastern Baghdad   /   Opening study"
CREDIT = "Eastern Baghdad   /   Money and risk"
MAP_CREDIT = "Map data © OpenStreetMap contributors, Natural Earth and Protomaps. Indicative routes only."


def trial(item, name, t=None):
    return next(
        r
        for r in item["scenarios"]
        if r["headway_s"] == (t or O["offer_interval_s"]) and r["trial"] == name
    )


def percent(x):
    return f"{x:.1%}" if x is not None else "No IRR"


def cover(x):
    return f"{x:.2f}x"


def shortlist(b, first):
    v = first["candidate"]
    m = v["First"]
    b.page("The choice of corridor", "Why start in eastern Baghdad?")
    b.p(
        f"We examined {num(first['windows'])} sections in 18 city plans. M09 has the most residents within walking distance. It puts homes, schools, clinics and shops within a short walk of the same line. The next step is to see where people actually go."
    )
    b.h("Residents within an 800 m walk of a proposed stop")
    tags = [
        ("Baghdad   /   M09", "First"),
        ("Baghdad   /   T03", "Crossing"),
        ("Baghdad   /   T02", "T02"),
        ("Basra   /   O", "Basra"),
        ("Baghdad   /   T01", "T01"),
        ("Hillah   /   H2", "Hillah"),
    ]
    bar_rows(
        b,
        [
            (f"{t}    {v[k]['cost']['km']:.1f} km", v[k]["access"]["short_walk"])
            for t, k in tags
        ],
        num,
        27,
    )
    b.p(
        "Each section runs for 8 to 12 km with 6 to 12 stops. We required four types of destination within 1.3 km, then compared the number of people within 800 m. Each resident counts once per option. These are sections of the proposed routes, including just part of the airport line T01.",
        10.8,
    )
    b.h("What could change the choice")
    b.p(
        "Crowded streets may carry little traffic along the line. Walk the paths and count trips in both directions. Keep Hillah in the comparison if simpler land access, a cheaper service or strong evidence from commuters changes its prospects.",
        11,
    )
    b.call(
        "These figures describe access. They cannot establish passenger demand, the price people will pay or permission to build."
    )
    b.link("Compare the strongest section in each city", FOLDER + "shortlist.csv")
    b.link("Inspect all sections and mapped destinations", FOLDER + "windows.csv")


def route(b, first, view, files):
    v = first["candidate"]
    m = v["First"]
    p = v["Together"]
    transfer = view["geography"]["cases"]["extended"]["net"]["transfers"][0]["id"]
    seq = [
        r["call"]
        for r in station_rows(view["geography"]["cases"]["extended"])
        if r["station"] == transfer
    ]
    b.page(TRIAL, "Two lines meet near Sadr City")
    b.p(
        "Follow M09 from the Hayy Sabah Nisan and Al-Baladiyat area towards Ur, serving eastern Baghdad near Sadr City. The orange route would give passengers a second direction of travel.",
        11,
    )
    b.map(view, list(contexts("Baghdad", files)))
    b.p(MAP_CREDIT, 9.5)
    b.h(f"Keep space for a transfer at M09 stop {seq[0]} and T03 stop {seq[1]}")
    b.p(
        f"Building T03 as well would add {num(p['access']['short_walk']-m['access']['short_walk'])} people within an 800 m walk. Survey both routes together. Protect space for accessible platforms, a transfer inside the gates and emergency exits. Neither alignment has land approval.",
        10.9,
    )
    b.p(
        f"Check nearby buildings at the transfer and at T03 stop 1. The next-best T03 section reaches just {num(p['access']['short_walk']-first['next_pair'])} fewer residents. Compare the land needed at both ends before retaining this route.",
        10.7,
    )
    b.link("Open the route drawing with terminal stop numbers", FOLDER + "network.svg")
    b.link("Download the lines and stations for GIS", FOLDER + "network.geojson")


def case_for(first, key="Together", suffix="average ticket"):
    budget = 200 if key == "First" else 500
    return first["funding"][key][f"sponsor {budget} {suffix}"]


def demand(b, first):
    v = first["candidate"]
    m, p = (v[k] for k in ("First", "Together"))
    a, z = (case_for(first, k) for k in ("First", "Together"))
    b.page(TRIAL, "How many people would buy a ticket?")
    b.p(
        "Use the same fare and a separate account for each opening. A passenger changing trains pays once. The two-line count removes the overlap between neighbourhoods."
    )
    b.table(
        ["What we could serve", "M09", "T03", "Both lines"],
        [
            [t, *[fmt(v[k][group][field]) for k in MAIN]]
            for t, group, field, fmt in [
                ("Route km", "cost", "km", lambda d: f"{d:.2f}"),
                ("Station sites", "cost", "sites", num),
                ("Within 800 m on foot", "access", "short_walk", num),
                ("Within 1.3 km on foot", "access", "long_walk", num),
                ("Paid trips tested per day", "field", "paid", num),
                ("Capacity at the tested peak", "field", "peak_limit", num),
                ("Installed, central rates", "cost", "installed", money),
            ]
        ],
        [200, 103, 103, 103],
        24,
    )
    b.h("From a map to a test of daily sales")
    b.p(
        f"Count residents within 800 m and half those from 800 m to 1.3 km. Start at 2.4 journeys each and 15% choosing and paying for rail. Apply a price response of -0.4 to the distance fare. Split the overlap equally and assume {p['itinerary']['change']:.0%} of riders change trains. Add no visitor or property uplift.",
        10.8,
    )
    b.p(
        f"Keep these volumes even when testing a lower $2.00 net average ticket. Allow 350 full sales days, 365 days of operation and 60%, 80% and 100% of volume in service years one to three. Survey commuters, market traders, students and people who rarely travel.",
        10.8,
    )
    b.call(
        f"With {money(a['through_opening'])} of investor cash, M09 needs {num(a['minimum'])} daily fares. Both lines with {money(z['through_opening'])} need {num(z['minimum'])}. These are tests for the passenger survey. No ticket sales have been observed."
    )
    b.link(
        "Inspect the independent cases and passenger thresholds",
        COMPANY + "financing.csv",
    )


def service(b, first):
    m = first["candidate"]["First"]
    c = m["cost"]
    s = m["service"]
    field = m["field"]
    leg = s["rolling_stock_lines"]["M09"]
    b.page(TRIAL, "How many trains would the line need?")
    b.kpis(
        (f"{leg['one_direction_running_and_dwell_s']/60:.1f} min", "M09 end to end"),
        (str(c["trains"]), "Six-car trains"),
        (
            num(O["places"] * O["usage"] * O["availability"] * c["peak"]),
            "Places / peak hour / way",
        ),
    )
    b.p(
        f"At {num(field['paid'])} paid trips a day, an 8% peak and 95% payment imply {num(field['paid']*.08/PROFILE['collection_fraction'])} riders in the busiest hour and direction. M09 needs {c['active']} trains in service and {s['reserve_trainsets']} spare. Compare the passenger threshold at $2 with what each timetable can carry.",
        10.9,
    )
    b.table(
        ["M09 interval", "Fleet", "Installed", "Need / day", "Limit / day"],
        [
            [
                f"{x['headway_s']/60:g} min",
                x["trains"],
                money(x["installed"]),
                num(
                    first["funding"]["First"][f"size 200 {x['headway_s']} s 15%"][
                        "minimum"
                    ]
                ),
                num(x["cap_8"]),
            ]
            for x in m["costs"]
        ],
        [104, 65, 107, 120, 113],
        23.5,
    )
    b.h("If the counts come back lower")
    a = first["funding"]["First"]["size 200 180 s 10%"]
    b.p(
        f"With about {num(a['paid'])} paid trips, the three-minute option uses 18 trains. Its minimum debt cover is {a['cover']:.2f} times with the same $200m investor limit. Match the fleet to measured demand and keep room to add trains.",
        10.7,
    )
    b.p(
        f"The six-car Baghdad design allows 700 places, 85% usable and 99% availability. The separate 276-place seated reference could handle {num(c['control_limit'])} paid trips per day. Even the larger train falls to {num(c['cap_10'])} if the peak share rises to 10%.",
        10.7,
    )
    b.call(
        f"Test {c['peak']}, {c['shoulder']} and {c['late']} trains per hour over four, eight and six hours. A {s['terminal_turnback_s']:.0f}-second turn every two minutes needs two positions at each end. Demonstrate crossovers, dwell, boarding, charging and recovery."
    )
    b.link("See timetable, fleet, power and installed costs", FOLDER + "costs.csv")


def budget(b, first):
    from .procurement import grouped

    m, p = (first["candidate"][k] for k in ("First", "Together"))
    c = p["cost"]
    low, mid, high = [grouped(p, k) for k in ("low", "base", "high")]
    b.page("Iraqi production   /   M09 and T03", "What would the first two lines cost?")
    b.kpis(
        (f"{c['km']:.2f} km", "Double-track route"),
        (str(c["trains"]), "Trains including spares"),
        (money(low["Installed total"] / c["km"]), "Optimistic per km"),
    )
    b.p(
        "Price the same service three ways. The first column assumes competitive orders for Chinese components, productive Iraqi workshops and straightforward ground. Confirm each allowance with delivered offers and a site investigation.",
        10.8,
    )
    b.table(
        ["Two lines, US dollars", "Optimistic", "Central", "Adverse"],
        [[k, *[money(t[k]) for t in (low, mid, high)]] for k in mid],
        [221, 95, 96, 97],
        21.6,
        10,
    )
    b.p(
        f"The central works out at {money(c['usd_m_per_km'])} per route km. This includes {c['cars']} cars, {c['sites']} stations, a depot, two access tracks, the factory, solar generation, buffers and automatic charging. The viaduct itself accounts for {money(c['elevated_civil']/c['km'])} per km before completion allowances.",
        10.7,
    )
    b.call(
        f"M09 alone ranges from {money(trial(m,'low cost')['installed'])} to {money(trial(m,'high cost')['installed'])} with {money(m['cost']['installed'])} central. Both bids assume public land at no rent. Add finance and opening liquidity separately."
    )
    b.link(
        "Every item by rate case, including the train and the depot",
        FOLDER + "buy-list.csv",
    )


def financing(b, first):
    from .funding import DIRECT, FULL

    m = first["funding"]["Together"]
    t = m[DIRECT]
    weak = m["five per cent at 2.00"]
    q = m[FULL]
    z = case_for(first)
    b.page(CREDIT, "Can 5% of the investment be equity?")
    b.p(
        f"Ask UK Export Finance to guarantee a bank loan on an eligible contract of {money(q['export'])}. The proposed UK content is {money(q['uk'])}. Keep {money(q['outside'])} of other construction outside the buyer-credit request. All three cases below fund the same {money(q['installed'])} railway.",
        11,
    )
    b.h("How the 85%, 10% and 5% proposal works")
    split(
        b,
        [
            ("Buyer loan", q["eligible_loan"]),
            ("Iraqi loan", q["iraqi_down"]),
            ("Investor", q["equity_down"]),
        ],
    )
    b.p(
        f"On the contract, ask for {money(q['eligible_loan'])} of export credit. The Iraqi buyer must pay {money(q['down_payment'])} directly. Seek written acceptance before using {money(q['iraqi_down'])} of separate commercial debt alongside {money(q['equity_down'])} cash.",
        10.6,
    )
    b.table(
        ["Both lines", "10% only", "5% works equity", "$500m limit"],
        [
            [k, *[money(x[j]) for x in (t, q, z)]]
            for k, j in [
                ("Buyer loan", "eligible_loan"),
                ("All Iraqi bank loans", "bank"),
                ("Investor share of works", "equity_works"),
                ("Construction interest", "construction_interest"),
                ("Investor cash to opening", "through_opening"),
            ]
        ],
        [182, 104, 122, 101],
        23,
        10,
    )
    b.p(
        f"At 5% works equity the bank must also lend {money(q['bank_local'])} towards local works. Fees, interest, liquidity and development bring the total cash call to {money(q['through_opening'])}. A $200m sponsor would still be {money(q['through_opening']-200)} short.",
        10.7,
    )
    cheap = m["low cost five per cent at 2.00 100%"]
    b.p(
        f"At $2 a trip, central prices and 95% debt leave {weak['cover']:.2f} times cover and {money(weak['later_calls'])} of later cash calls. The $500m case pays the 15% in cash and borrows locally for other works.",
        10.7,
    )
    b.call(
        f"If prices fall to {money(cheap['installed'])}, 5% works equity needs {money(cheap['through_opening'])} of cash by opening and {money(cheap['bank'])} of Iraqi bank debt. Cover rises to {cheap['cover']:.2f} times. Verify both the prices and the lending terms."
    )
    b.link(
        "UK Export Finance   /   Terms for buyer payments and lending",
        REFERENCE["repayment"],
    )


def profit(b, first):
    a = case_for(first, "First")
    z = case_for(first)
    b.page(CREDIT, "What could an investor earn?")
    b.p(
        "At $2.00 per paid journey, compare two alternative uses of investor cash. Pay construction interest as it falls due. Start both loan payments in the first service year. Give no credit for retail, grants or sale at expiry.",
        11.2,
    )
    b.table(
        ["At central prices", "M09", "Both lines"],
        [
            [k, *[fmt(x[j]) for x in (a, z)]]
            for k, j, fmt in (
                ("Paid journeys per day at full demand", "paid", num),
                ("Iraqi bank principal", "bank", money),
                ("Investor cash to opening", "through_opening", money),
                ("First operating cash after reserves", "first_available", money),
                ("First principal and interest payment", "first_service", money),
                ("Lowest debt cover", "cover", cover),
                ("Equity return per year, pre-tax", "irr", percent),
                ("Equity value today at 12%", "npv", money),
                ("Payback from award, years", "payback", num),
            )
        ],
        [251, 129, 129],
        21.8,
    )
    b.h("Cumulative investor cash, USD millions")
    curve(
        b,
        [
            (
                title,
                list(
                    accumulate(r["equity_cash"] for r in first["flows"][k, x["case"]])
                ),
            )
            for title, k, x in (("M09", "First", a), ("M09 and T03", "Together", z))
        ],
        106,
    )
    b.p(
        "Returns include every contribution from formation. The two curves represent alternative concessions. Use the actual investor cash after borrowing. The company bears costs, renewals, fees and debt payments before distribution.",
        10.5,
    )
    b.link("All 35 years and each source of finance", COMPANY + "loan-cash.csv")


def risks(b, first):
    a, z = [first["funding"][k] for k in ("First", "Together")]
    b.page(CREDIT, "What would change the decision?")
    b.p(
        "Ask lenders for at least 1.30 times cover in every repayment year. Require a positive value at a 12% equity hurdle and no cash calls after opening. Treat missing evidence as a reason to keep investigating.",
        11,
    )
    b.table(
        [
            "$2 ticket except where shown",
            "M09 cover",
            "M09 IRR",
            "Both cover",
            "Both IRR",
        ],
        [
            [
                label,
                *[
                    val
                    for x in (a["sponsor 200 " + k], z["sponsor 500 " + k])
                    for val in (cover(x["cover"]), percent(x["irr"]))
                ],
            ]
            for label, k in [
                ("Target demand", "average ticket"),
                ("10% fewer trips", "quieter"),
                ("25% fewer trips", "three quarters"),
                ("Only $1.50 collected", "tight budget"),
                ("15% currency loss", "conversion"),
                ("Bank at 11% over 10 years", "short bank"),
                ("No price inflation", "flat prices"),
                ("Freeze fares, costs rise", "fare freeze"),
            ]
        ],
        [185, 82, 75, 90, 77],
        22,
        9.8,
    )
    b.p(
        "Assume $200m for M09 or $500m for both lines. Request 7.5% for 15 years with equal principal on buyer credit and 9% for 20 years with level payments on the commercial loan. Rates are examples. Test shorter tenors separately.",
        10.6,
    )
    b.h("What rising prices can and cannot do")
    x = case_for(first)
    b.p(
        f"With 3% annual rises in fares and costs after opening, debt payments take {x['burden_3']:.1%} of two-line receipts in service year 3 and {x['burden_10']:.1%} in year 10. Principal repayments reduce interest too. Operating costs rise with fares and keep their share after demand settles.",
        10.7,
    )
    b.call(
        f"For a $200m sponsor and 25% fewer rides, seek a two-line offer within {money(bid_limit(first,'Together',200,0.75,2))}. If quotes exceed this, reduce the opening scope or raise more equity."
    )
    b.link(
        "Inspect bid limits for different passenger and price tests",
        COMPANY + "bid-limits.csv",
    )


def bid_limit(first, key, limit, volume, ticket):
    return next(
        r["maximum_tested_usd_m"]
        for r in first["ceilings"]
        if r["network"] == key
        and r["load"] == volume
        and r["limit"] == limit
        and r["ticket"] == ticket
    )


def fares(b, first):
    m, p = (first["candidate"][k] for k in ("First", "Together"))
    from .construction import FX

    trips = 2 * BENEFITS["commute_days"]
    b.page("Passenger prices", "Would families pay the fare?")
    b.p(
        "Start with $1 to enter and $0.20 per interval between stops. Test a distance charge and compare it with passes or a daily cap. A transfer carries no second entry charge. Measure cash collected after discounts and refunds.",
        11.4,
    )
    b.table(
        ["One paid journey", "M09", "Both lines"],
        [
            [description, *[fmt(t) for t in (m, p)]]
            for description, fmt in [
                ("Average distance", lambda t: f"{t['itinerary']['km']:.2f} km"),
                ("Average intervals", lambda t: f"{t['itinerary']['stops']:.2f}"),
                (
                    "With $0.20 per km",
                    lambda t: price(trial(t, "concession terms")["ticket"]),
                ),
                ("With $0.30 per km", lambda t: price(t["field"]["ticket"])),
                ("Net amount tested with lenders", lambda t: "$2.00"),
            ]
        ],
        [245, 132, 132],
        23,
    )
    b.h(f"A commuter making {trips} paid trips in a month")
    b.table(
        [
            "Average ticket",
            "Monthly bill",
            f"At IQD {num(FX)} / USD",
            "Household spend",
        ],
        [
            [
                price(v),
                price(v * trips),
                num(trips * v * FX) + " IQD",
                f"{trips*v*FX/BENEFITS['spending_household_month_iqd']:.1%}",
            ]
            for v in (0.75, 1.50, 2.0, p["field"]["ticket"])
        ],
        [113, 106, 145, 145],
        22,
    )
    b.p(
        "The household comparison uses Iraq’s household survey published in 2025 and a later currency conversion. It covers one commuter and gives no assurance about affordability for low-income workers, students or families with several travellers.",
        10.7,
    )
    b.call(
        f"At $1.50, the two-line test needs {num(case_for(first,'Together','tight budget')['minimum'])} paid journeys a day. Compare taxi occupancy, fuel, parking, time and access. Price any fare subsidy explicitly before agreeing a cap."
    )
    b.link(
        "Iraqi Ministry of Planning   /   Household expenditure survey",
        BENEFITS["source"],
    )
    b.link(
        "Central Bank of Iraq   /   Exchange-rate reference",
        "https://cbi.iq/news/view/3355",
    )


def social(b, m):
    field = m["field"]
    peak = field["paid"] * O["offer_peak"] / PROFILE["collection_fraction"]
    b.page("Public value", "What else could move this many people?")
    b.p(
        "Ask an independent team to price better buses, dedicated lanes, a protected surface railway where streets allow it and a viaduct. Compare the same trips, accessibility and operating hours, including time to walk and change.",
        11,
    )
    b.h("A first check on bus service")
    load = OPEN["trials"]["bus_average_load"]
    b.table(
        ["Illustrative service", "Places used", "Vehicles / h", "Seconds apart"],
        [
            [
                f"{q}-place bus at {load:.0%}",
                num(q * load),
                num(ceil(peak / q / load)),
                f"{3600/ceil(peak/q/load):.0f}",
            ]
            for q in O["bus_places"]
        ]
        + [
            [
                "M09 peak timetable",
                num(O["places"] * O["usage"] * O["availability"]),
                str(m["cost"]["peak"]),
                str(m["cost"]["headway_s"]),
            ]
        ],
        [177, 95, 115, 122],
        24,
    )
    b.p(
        f"To carry {num(peak)} people in one direction in the busiest hour, bus stops may need passing lanes or several routes. Measure dwell, signals, street width and passenger queues. Test an improved bus service first where it can offer similar access sooner.",
        10.9,
    )
    b.h("What time savings could mean")
    b.table(
        ["Minutes saved door to door", "Hours returned to travellers / year"],
        [
            [str(minutes), num(minutes * m["terms"]["annual_paid_m"] * 1e6 / 60)]
            for minutes in BENEFITS["minutes_saved"]
        ],
        [228, 281],
        23,
    )
    b.p(
        "Illustrative hours for paying users at full volume. Interview passengers who shift from cars, taxis and buses. Measure vehicle occupancy, fuel, grid energy, crashes and air quality. Include disruption, displacement, lost trading time and extra walking.",
        10.7,
    )
    b.call(
        "Compare public delivery with a concession over 35 years. Price land, subsidies and guarantees, including their downside. Keep social gains outside cash available for debt."
    )
    b.link(
        "World Bank   /   Urban Rail Development Handbook",
        "https://ppp.worldbank.org/library/urban-rail-development-handbook",
    )


def authority(b, m):
    l = m["land"]
    g = trial(m, "public works")
    b.page("Offer to the public authority", "What would Iraq grant and receive?")
    b.p(
        "Seek a 35-year right to build, operate and hand back an accessible railway. Ask for use of public land at no rent for the term. Confirm who can grant each right, how competing claims are heard and how residents and traders are compensated.",
        11.3,
    )
    b.table(
        ["Site search for M09", "Minimum planning provision"],
        [
            ["Route, ten stations and access", f"{m['cost']['km']:.2f} km on viaduct"],
            ["Depot, maintenance and storage", f"{num(l['depot_m2'])} m²"],
            ["Separate depot approach", f"{num(l['approach_m2'])} m²"],
            [
                "Solar sites before shade and access",
                f"{l['solar_m2']/10000:.1f} ha equivalent",
            ],
            ["Assembly floor", f"{num(l['vehicle_floor_m2'])} m²"],
            ["Precast yard", f"{num(l['precast_yard_m2'])} m²"],
        ],
        [253, 256],
        22.5,
    )
    b.p(
        "Include depots, factories, yards, station shops, advertising and permitted space below the railway in the same land agreement. Survey complete plots, utilities, safe approaches and relocation costs. Value public land in the public appraisal. No right to sell it is assumed.",
        10.7,
    )
    b.h("How the parties would share risk")
    b.p(
        "Government would clear title, coordinate utilities and set fare and access rules. The company would bear construction, performance, maintenance and agreed traffic risk. Separate any public shareholding from safety and fare oversight.",
        10.8,
    )
    b.p(
        f"A separate option asks the authority to deliver half the direct viaduct and station works, valued at {money(g['government_works'])}. Seek a budget vote and independent valuation. Deduct the contribution once. Compare this with paying only for verified service, with deductions for outages.",
        10.8,
    )
    b.call(
        "Write in audit rights, complaint routes, remedies, lender intervention and early termination. Define condition surveys and return the assets and commercial rights at expiry."
    )
    b.link(
        "World Bank   /   Financing a public-private partnership",
        "https://ppp.worldbank.org/finance-structures-ppp",
    )


def production(b, m, weights):
    a = m["terms"]
    c = m["cost"]
    l = m["land"]
    b.page("Industry and skills", "What would Iraq make locally?")
    b.p(
        f"Invite a linked OpenSourceRail company in the UK to manage common designs, training and export purchasing. On the proposed {money(a['contract'])} equipment and engineering package, seek {money(a['uk_target'])} from the UK and {money(a['contract']-a['uk_target'])} from Iraq and other suppliers.",
        11,
    )
    b.table(
        ["Proposed package", "Origin", "Share", "Budget"],
        [
            [k, origin, f"{v}%", money(a["contract"] * v / 100)]
            for origin, group in weights.items()
            for k, v in group.items()
        ],
        [244, 100, 64, 101],
        19.5,
        9.4,
    )
    b.p(
        "Ask each supplier for origin evidence, licences, spares, warranties and local training. Compare imported and assembled vehicles on delivered lifetime cost. The UK target is an enquiry budget. UKEF decides which content qualifies.",
        10.6,
    )
    w = WORKSHOP
    threshold = ceil(
        (w["fixed_m_per_year"] - w["approved_service_margin_m"])
        / w["contribution_m_per_car"]
    )
    b.h("When a shared workshop would pay")
    b.p(
        f"With {money(w['fixed_m_per_year'])} annual fixed costs and ${num(w['contribution_m_per_car']*1e6)} contribution per accepted car, a workshop needs {threshold} cars a year. M09 might order {c['cars']} over {l['production_years']} years. Confirmed orders today are zero. Start with service and repair. Delay tooling until binding volumes cover it.",
        10.7,
    )
    b.p(
        "Use common interfaces, independent acceptance and Iraqi university training. Recover shared capacity through audited orders once, without assuming export sales.",
        10.4,
    )
    b.link("UK Export Finance   /   Foreign content and eligibility", ORIGIN)


def scoring(b, first):
    v = first["candidate"]
    b.page("How to choose fairly", "What evidence earns the mandate?")
    b.p(
        "The map puts M09 first for investigation. Ask an independent panel with passenger, authority and investor representation to compare it with the pair, alternative cities and improved buses. Publish criteria before counting traffic."
    )
    b.table(
        ["Proposed criterion", "Weight", "Evidence to collect"],
        [
            [k, f"{value}%", e]
            for (k, value), e in zip(
                SCORE.items(),
                [
                    "Two-way counts, repeat trips and school terms",
                    "Walk, wait, travel and transfer for each group",
                    "Title, utilities, diversions and depot access",
                    "Offers, paying trips, power and loan coverage",
                    "Bus stops, pedestrian routes and transfers",
                    "Authority, land, permits and funded capacity",
                ],
                strict=True,
            )
        ],
        [163, 67, 279],
        30,
        10,
    )
    b.p(
        "Score 0 to 5 from verified evidence. Publish the reasons, divide each score by five and apply its weight. Mark missing evidence as open and withhold a total. Disclose conflicts and repeat the comparison at higher cost and lower demand.",
        11,
    )
    b.h("Why the ridership survey matters")
    a, p = (case_for(first, k) for k in ("First", "Together"))
    b.p(
        f"At $2 each, the first line needs {num(a['minimum'])} paid journeys a day with $200m of investor cash. Both lines together need {num(p['minimum'])} with $500m. Test whether enough households would pay repeatedly. Sample non-users too. Separate daily commuters, occasional trips and special events.",
        10.9,
    )
    b.call(
        "A high score cannot override unsafe crossings, inaccessible stations, a disputed depot, an unaffordable fare or an unfunded service. Resolve them or stop."
    )
    b.link("Open the station survey register", FOLDER + "stations.csv")


def shops(b, first, files):
    from .handbook import train_diagram

    m = first["candidate"]["First"]
    x = first["funding"]["First"]["shops 200 test"]
    from .comparison import EXAMPLES

    s = trial(m, "shops")
    t = m["terms"]
    b.page("Operating after 2030", "Run the train and the station shops")
    train_diagram(b, m["power"])
    b.p(
        f"On M09, charge at eight stations and run between them on batteries. No pantograph or continuous power rail. Solar would cover {m['power']['solar_fraction']:.1%} of annual use. Test battery life in summer, provide emergency power and agree grid backup.",
        10.8,
    )
    b.h("Help at the station and oversight from the control room")
    b.p(
        f"Design for driverless trains on protected tracks. Cover one security post at each station during service with {t['security_fte']} full-time equivalents across the line. Budget for {t['controller_fte']} control and {t['response_fte']} response staff, plus {t['admin_fte']} core office roles. Maintainers are separate. Prove safe degraded operation and increase staffing if needed.",
        10.8,
    )
    b.p(
        "An extra departure could run without waiting for a driver. AI could prepare stock orders, invoices and maintenance alerts. People remain responsible for safety decisions, assistance, accounting and emergency response.",
        10.8,
    )
    b.h("Keep the trading margin and accept the trading risk")
    b.p(
        f"Test convenience goods, coffee and hot sandwiches at each station. Allow one person for eight staffed hours and automated checkout. Trial extended hours only with safe access. Test railway businesses, lettings and advertising under suitable spans. This adds {money(s['net_other'])} a year after trading costs and moves M09 equity IRR from {percent(case_for(first,'First')['irr'])} to {percent(x['irr'])} at $2 a ride.",
        10.8,
    )
    b.link(
        "See charging layouts, solar charts and supplier prices",
        FOLDER + "Procurement-and-finance.pdf",
    )
    b.link("How Tokyo Metro organises station businesses", EXAMPLES[-1][-1])
    b.link(
        "Compare operators and staffing in the full investment plan",
        COMPANY + "Investment-plan.pdf",
    )


def decision(b):
    b.page("Mandate", "What happens in the first 90 days?")
    b.p(
        "Give a named team a written, non-binding mandate to gather evidence. Release funds in stages. A company, an investor group and a public authority should each be able to stop before construction.",
        11.3,
    )
    steps = [
        (
            "Days 1 to 15    /    Founders",
            "Check funds, beneficial ownership and conflicts. Name a lead and an independent reviewer. Set spending limits and specify who may speak for investors.",
        ),
        (
            "Days 16 to 30    /    City and transport teams",
            "Seek written survey permission. Walk M09 and T03, mark sites and crossings and agree the bus alternatives. Keep other cities in the comparison.",
        ),
        (
            "Days 31 to 55    /    Passenger research",
            "Count by stop and direction. Time real journeys. Test fares, access and transfers with households, schools, employers and traders.",
        ),
        (
            "Days 31 to 65    /    Industry and lenders",
            "Obtain separate construction, maintenance and credit terms. Test imported and Iraqi assembly options. Ask who would carry exchange loss and deferred interest.",
        ),
        (
            "Days 66 to 80    /    Independent challenge",
            "Compare public delivery and concessions. Price land and guarantees. Recheck demand, safety, funding and an affordable fare with weaker traffic.",
        ),
        (
            "Days 81 to 90    /    Board and public authority",
            "Choose whether to fund feasibility, revise the route or pause. Record conditions and dissent. Publish an accessible summary and the next spending limit.",
        ),
    ]
    for h, p in steps:
        b.h(h)
        b.p(p, 10.5)
    b.call(
        "The first request is permission to investigate. Any award, borrowing, equity subscription or construction requires a separate decision."
    )
    b.link("Opening evidence and fieldwork book", FOLDER + "Field-book.pdf")
    b.link("All city proposals and technical annex", COMPANY + "Investment-plan.pdf")


def stations(b, view, code):
    pair = view["geography"]["cases"]["extended"]
    rows = [r for r in station_rows(pair) if r["line"] == code]
    b.page("Fieldwork   /   Proposed stops", f"{code}    Where to walk and count")
    b.p(
        "Follow the stop numbers from the map. For every potential entrance, trace a wheelchair-accessible route to real destinations. Check the width of footways, traffic signals, shade, evening lighting and feeder stops.",
        11,
    )
    b.table(
        ["Stop", "km", "School", "Health", "Trade", "Civic", "Transit", "Building"],
        [
            [
                str(r["call"]) + (" *" if r["interchange"] else ""),
                f"{r['km']:.2f}",
                *[
                    num(r[k])
                    for k in ["education", "health", "trade", "civic", "transport"]
                ],
                "Check" if r["building_check"] else "",
            ]
            for r in rows
        ],
        [48, 55, 61, 65, 64, 59, 72, 85],
        22.5,
        9.6,
    )
    b.p(
        "The star marks the transfer. Columns count education, health, retail, public facilities and transport points within 1.3 km on mapped streets. Sites near more than one station appear more than once. Zero means no point in this extract. Confirm entrances and opening hours in person.",
        10.6,
    )
    b.h("Check the footprint before publishing a station name")
    b.p(
        "A building flag means a mapped structure lies within the indicative strip at the station centre. Survey the whole site even if this column is blank. The register includes nearby Arabic names, original map references and distances to example destinations.",
        10.7,
    )
    b.call(
        "Record passenger activity by direction in 15-minute periods. Count people changing modes separately. Keep a single journey identifier through the transfer and remove personal details from the record."
    )
    b.link("Open the station and destination register", FOLDER + "stations.csv")


def worksite(b, view, files):
    from .visuals import image
    from .illustrations import YARD

    pair = view["geography"]["cases"]["extended"]
    b.page(
        "Fieldwork   /   Civil engineering", "Where would construction disrupt streets?"
    )
    image(b, files, YARD + "two-fronts.png", 177)
    b.p(
        "Baghdad deck delivery study. Illustrative work fronts and access. Check actual traffic management and loading at each site.",
        9.5,
    )
    b.table(
        ["Line", "Buildings", "Local streets", "Main roads", "Water"],
        [
            [
                code,
                *[
                    len({r[3] for r in x["observations"] if r[2] == tag})
                    for tag in ("B", "street", "arterial", "W")
                ],
            ]
            for code, x in pair["profile"].items()
        ],
        [60, 117, 121, 121, 90],
        23,
    )
    b.p(
        "Counts are distinct map references by line. The building check extends nine metres to either side of the centreline. A hit calls for a visit. It does not establish a demolition or the need for a separate crossing structure.",
        10.7,
    )
    b.h("Inspect the first conflicts together")
    b.p(
        "Check the building at the transfer, the two by the first T03 stop and the canal approaches further east. Record title, utility diversions, foundation access, lifting space and safe pedestrian routes during construction. Cost a shifted entrance or revised alignment before considering displacement.",
        10.7,
    )
    b.call(
        "The opening routes remain on viaduct. Suburban savings in the longer networks are excluded here. Protect crossings and emergency access whenever trains descend to ground level."
    )
    b.link("Review each mapped feature by route distance", FOLDER + "site-checks.csv")


def banking(b, first):
    b.page("Finance   /   Due diligence", "How much should the factory bid?")
    lower = first["funding"]["Together"]["low cost 200 test"]
    b.p(
        f"The optimistic two-line estimate is {money(lower['installed'])}. This requires {money(lower['eligible_loan'])} from an export lender, {money(lower['bank'])} from an Iraqi lender and {money(lower['through_opening'])} of total investor cash. Seek a competitive offer for this scope. Verify parts, maintenance, duty and cycle life in the same tender.",
        11,
    )
    b.h("Highest installed amount tested that still passes")
    b.table(
        [
            "Net fare collected",
            "Demand",
            "M09 with $200m",
            "Pair with $200m",
            "Pair with $500m",
        ],
        [
            [
                price(v),
                f"{fraction:.0%}",
                *[
                    money(bid_limit(first, k, l, fraction, v))
                    for k, l in (("First", 200), ("Together", 200), ("Together", 500))
                ],
            ]
            for v in (1.5, 2.0)
            for fraction in (0.9, 0.75)
        ],
        [117, 70, 106, 108, 108],
        25,
        9.7,
    )
    b.p(
        "Move all prices between optimistic and central rates, including maintenance and renewals. Recalculate the export enquiry and bank loans each time. Stop at the central estimate even if a higher price would still pass. Demand is a share of the unverified daily passenger test.",
        10.6,
    )
    b.h("Obtain answers before seeking an award")
    b.p(
        "Check the buyer’s direct payment, proof of UK origin, local expenditure, premium, eligible borrower, currency, collateral, creditor ranking, completion guarantee and termination payment. Seek bank term sheets for 15-year buyer credit and an independent local tranche. Compare other export and domestic offers on the same service.",
        10.7,
    )
    b.p(
        "Ask whether electric rail qualifies for a longer climate term. The 22-year calculation is conditional. Ask for a current decision on country cover and site restrictions. A national risk appetite cannot be reserved by this proposal.",
        10.7,
    )
    b.call(
        "Do not count uncommitted funding. Require a repayment plan from the first operating year, a verified currency hedge and control over further borrowing."
    )
    b.link("UK Export Finance   /   Country cover", REFERENCE["country"])
    b.link(
        "OECD   /   Arrangement and climate sector conditions", REFERENCE["arrangement"]
    )


def research(b, first):
    m = first["candidate"]["First"]
    b.page("Fieldwork   /   Travel demand", "How to turn a map into a passenger study")
    b.p(
        "Begin with a small sample to size the main survey. Cover ordinary working days, Fridays and weekends, term time, school holidays and pilgrimage periods separately. Agree a sampling plan and confidence intervals before extrapolating.",
        11.1,
    )
    b.h("What to measure on each trip")
    for subject, line in [
        (
            "01    Origins and destinations",
            "Interview a representative sample of residents and non-residents, including people who seldom travel. Record purpose, group size, start and end zones, transfers, access needs, time of day and ability to use a feeder.",
        ),
        (
            "02    Real alternatives",
            "Time the full trip by bus, taxi, private car and walking. Record fares, shared taxi occupancy, parking, walking, waits and reliability. Test a dedicated bus lane against rail at matched access and service hours.",
        ),
        (
            "03    The choice at each price",
            "Offer realistic alternatives in random order, including no change. Check willingness to pay for a single ticket, weekly cap and reduced fare. Ask what riders would actually give up. Account for concessions and fare evasion.",
        ),
        (
            "04    Check the count",
            "Compare stated trips with independent boarding and traffic counts. Correct for repeated interviews and transfer boardings. Report uncertainty by direction and hour. Use a separate sample to check the resulting prediction.",
        ),
    ]:
        b.h(subject)
        b.p(line, 10.8)
    b.call(
        f"Return to the board with the measured paid trips, busiest section and time savings. At $2 average and $200m of investor cash, M09 needs {num(case_for(first,'First')['minimum'])} paid trips a day. A load above {num(m['field']['peak_limit'])} requires a new service plan at this peak concentration."
    )
    b.link("Compare fare and capacity sensitivities", FOLDER + "scenarios.csv")


def book(path, first, view, files, weights):
    m = first["candidate"]["First"]
    b = Book(path, "First lines")
    b.page(
        "Iraqi Railway Company    /    Field programme",
        "Baghdad’s first rail lines",
        "chapter0",
        True,
    )
    b.p(
        "A working guide for the survey teams, financiers and public partners considering M09 alone or together with a section of T03.",
        13.6,
    )
    b.kpis(
        (str(first["windows"]), "Sections tested"),
        (num(first["eligible"]), "Eligible by access"),
        (str(first["comparisons"]), "Connecting options"),
    )
    b.h("Take two routes to the street")
    b.p(
        f"M09 gives the most residents a short walk. Of the connecting sections we checked, the preferred T03 option adds only {num(first['candidate']['Together']['access']['short_walk']-first['next_pair'])} more nearby residents than the runner-up. Walk both alternatives. Price M09 independently and keep land for a connection under review.",
        11.1,
    )
    b.table(
        ["Team", "Work in this book", "Pages"],
        [
            ["Planning", "Choice of routes and closing the evidence gaps", "2 to 7"],
            ["Operations", "Passenger tests and train capacity", "8 to 9"],
            ["Investors", "Installed price, financing and cash flow", "10 to 14"],
            ["Public partners", "Fares, alternatives, land and industry", "15 to 18"],
            ["Board", "Selection criteria and next decision", "19 to 20"],
        ],
        [132, 290, 87],
        25,
    )
    b.call(
        "This is a test programme. This study has no survey sign-off, no land clearance or contract award and no measured passenger counts."
    )
    b.link("Review all candidate interchanges and endpoints", FOLDER + "pairs.csv")
    b.link("Read the investor brief", COMPANY + "Investor-brief.pdf")
    shortlist(b, first)
    route(b, first, view, files)
    for k in ("M09", "T03"):
        stations(b, view, k)
    worksite(b, view, files)
    research(b, first)
    demand(b, first)
    service(b, first)
    budget(b, first)
    financing(b, first)
    profit(b, first)
    risks(b, first)
    banking(b, first)
    fares(b, first)
    social(b, m)
    authority(b, m)
    production(b, m, weights)
    scoring(b, first)
    decision(b)
    if b.n != 20 or b.y > 784:
        raise ValueError("Survey book pagination")
    b.c.save()
