"""Investment book. The company mandates precede the individual bids."""

import tomllib, csv
from math import ceil
from collections import defaultdict
from .inputs import HERE, ROOT
from .book import (
    CITY_PAGES,
    FIRST_CITY_PAGE,
    Book,
    SEA,
    SLATE,
    INK,
    WHITE,
    MIST,
    money,
    price,
    num,
)
from .dossiers import network
from .finance import P, fare, PROFILE
from .mobility import plan as service_plan, D, REGION
from .independent import PRIMARY, PRIORITIES, summary
from .capital import write_csv
from .comparison import comparison
from .visuals import (
    street,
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


def directory(names):
    """Ordered route and evidence sections for page links and individual extracts."""
    from . import reserve_pages, feeder_pages, cost_pages

    entries = [(n, "chapter" + str(i), CITY_PAGES) for i, n in enumerate(names)]
    entries.extend(
        [
            ("Technical annex", "chapter19", 15),
            ("Illustrated guide", "chapter20", len(PLATES)),
            ("Delivery evidence", "chapter21", cost_pages.COUNT + reserve_pages.COUNT),
            ("Feeder transport", "chapter22", feeder_pages.COUNT),
            ("Baghdad fieldwork", "chapter23", 6),
            ("Operating comparisons", "chapter24", 1),
        ]
    )
    page = FIRST_CITY_PAGE
    for name, key, length in entries:
        yield name, key, page, page + length - 1
        page += length


def index(b, entries, results, review, full_equity):
    b.page("Study directory", "Find a city or an engineering drawing", "contents", True)
    b.p(
        "Pages 1 to 30 are the Baghdad Phase 1 proposal. The following studies have separate land, fare and funding assumptions. Select a row or print the indicated pages to share one chapter.",
        11.2,
    )
    b.jump("Return to the Baghdad investment decision on page 1", "page1")
    for i, (n, key, start, end) in enumerate(entries):
        if i in (0, 19):
            b.box(43, b.y, 509, 20, INK)
            b.txt(
                54,
                b.y + 14,
                "FULL NETWORK STUDIES" if i == 0 else "SUPPORTING EVIDENCE",
                9,
                WHITE,
                True,
            )
            b.txt(540, b.y + 14, "PAGES", 9, WHITE, True, True)
            b.y += 20
        label = "Central Euphrates" if n == REGION else n
        if i < 19:
            kind = (
                "Larger city network"
                if n == "Baghdad"
                else (
                    "Joint regional alternative"
                    if n == REGION
                    else (
                        "Overlaps regional study"
                        if n in ("Najaf", "Karbala", "Hillah")
                        else (
                            "Needs public payment"
                            if results[n, PRIMARY]["availability"]
                            else "Independent city study"
                        )
                    )
                )
            )
        else:
            kind = (
                "Systems and safety",
                "Construction and vehicles",
                "Factory and works",
                "Access and connections",
                "Survey locations",
                "Metro operators",
            )[i - 19]
        y = b.y
        b.box(43, y, 509, 19.7, MIST if i % 2 == 0 else WHITE)
        b.txt(54, y + 13.6, label, 10.2, INK, True, width=197)
        b.txt(252, y + 13.5, kind, 9.7, SLATE, width=182)
        b.txt(
            540,
            y + 13.5,
            (f"{start} to {end}" if start != end else str(start)),
            10.2,
            SEA,
            True,
            True,
        )
        b.c.linkRect(
            label, key, (43, 842 - y - 19.7, 552, 842 - y), relative=0, thickness=0
        )
        b.y += 19.7
    b.y += 4
    b.jump("How the full networks differ from Phase 1 on page 32", "page32")

    b.page("Independent networks", "How to read a city proposal")
    b.p(
        "Each chapter describes one complete network. It has its own borrower, opening date, fleet and accounts. The figures describe what would happen if that whole network were built.",
        12.1,
    )
    b.h("Check the scope before comparing figures")
    full = results["Baghdad", PRIMARY]
    stage = review["pair"][0]
    first = review["alone"]
    (loan,) = first["facilities"]
    share = (loan["buyer"] + loan["bank"]) / loan["installed"]
    b.table(
        ["Baghdad only", "Phase 1", "Full network study"],
        [
            ["Route length", f"{stage['km']:.1f} km", f"{full['km']:.1f} km"],
            ["Where to find the account", "Pages 1 to 30", "Pages 33 to 47"],
            [
                "Daily paid trips",
                num(first["terms"]["daily"]),
                num(full["annual_paid_m"] * 1e6 / 365),
            ],
            ["Average fare", price(first["terms"]["ticket"]), price(full["ticket"])],
            ["Revenue days a year", "350", "365"],
            ["Income for loan payments", "Fares", "Fares and commercial use"],
            [
                "Loans as share of works",
                f"{share:.1%}",
                f"{full['loan']/full['installed']:.0%}",
            ],
            ["Equity through opening", money(loan["equity"]), money(full_equity)],
        ],
        [166, 148, 195],
        21.0,
        10.1,
    )
    b.p(
        "The larger Baghdad study already includes the four Phase 1 routes. It shows less equity because it assumes banks lend a much larger share. Phase 1 limits debt to what fares can repay with fewer riders and less solar power. Only the Phase 1 figures form the shareholder request.",
        11,
    )
    b.h("Fares and funding in the city chapters")
    b.p(
        "The city studies assume $1 to board, $0.20 per stop and a distance charge. They estimate a response to higher prices, with 95% collection. Check every assumption against local incomes, actual journeys and alternatives. Ask passengers what they would pay.",
        11,
    )
    b.p(
        "The city studies assume reduced initial payments on one loan. The last page of each chapter shows the effect of full repayments from opening. Any annual service payment needs separate approval from the authority. Central Euphrates overlaps the individual Karbala, Najaf and Hillah proposals.",
        11,
    )
    b.call(
        "Keep a proposal on hold if it needs an unapproved payment, cannot cover its debts or lacks a safe route. Do not add the city accounts into a national return."
    )
    b.link(
        "Independent demand, costs and loan checks", "cities/Iraq/data/independent.csv"
    )
    b.link(
        "National planning comparison",
        "cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md",
    )


def investment(b, i, n, a, e, without, higher):
    name = "Central Euphrates" if n == REGION else n
    b.navigation = "Full network study   /   " + name
    b.group(name + "   /   Full network", "chapter" + str(i))
    b.page(
        name,
        name + "  /  Full network",
        "chapter" + str(i),
        True,
    )
    fee = a["availability"]
    years = P["years"] - a["build"]
    b.p(
        f"Allow {a['build']} years to build {a['km']:,.1f} km and {years} years of service under a 35-year concession. "
        + (
            "This larger Baghdad study includes the Phase 1 routes. Its finances and fares belong only to the full network."
            if n == "Baghdad"
            else (
                "This unified network replaces the separate Karbala, Hillah and Najaf proposals."
                if n == REGION
                else (
                    "Consider this city on its own or as part of Central Euphrates. The two plans overlap."
                    if n in ("Karbala", "Hillah", "Najaf")
                    else "The local company would run driverless trains and carry its own debt."
                )
            )
        )
    )
    if n in PRIORITIES and not fee:
        b.call(
            f"The full railway assumes {num(a['annual_paid_m']*1e6/365)} daily paid trips averaging {price(a['ticket'])}. No public operating payment is included. Confirm demand, depot access and funding for the complete network."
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
        f"Shareholders pay {money(e['construction_cash'])} and the banks lend {money(a['loan'])}. With fees, development and reserves, investors contribute {money(e['total_equity_calls'])}. The annualised return includes construction time and all equity calls.",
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
    b.jump("Compare the scope of the city studies on page 32", "page32")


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
        f"For {num(a['opening_population'])} residents at opening, allow {D['journeys']} journeys per person daily and {a['rail_share']:.0%} rail use among trips within reach. At $1 plus $0.20 per stop and {price(a['km_rate'])}/km, retain {a['retention']:.1%} of demand and collect 95% of fares.",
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
                f"{irr:.2%}" if irr is not None else "No return",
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
            f"At {num(lo['annual_paid_m']*1e6/365)} and {num(hi['annual_paid_m']*1e6/365)} paid trips daily, the service would need {lo['rail_share']:.1%} and {hi['rail_share']:.1%} rail use. Allow {lo['fleet']} and {hi['fleet']} trains respectively. Peak service reaches {hi['max_tph']:.0f} trains per hour. "
            + (
                "The higher figure requires more than 30 trains per hour."
                if hi["frequency_hold"]
                else "Verify power and turnbacks."
            ),
            10,
        )
    else:
        b.p(
            f"Allow {a['annual_paid_m']*1e6/a['opening_population']:.0f} paid trips per resident each year including visitors. Validate ordinary weekday, weekend and seasonal travel separately.",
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
        "Assume five purchases per 100 paid journeys at $3.25 each, with no repeat count at transfers. "
        + (
            "These shops lose money. Consider smaller units."
            if a["station_net"] < 0
            else "Check queue lengths, accessible payment and safe night access."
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
        f"Allow one attendant per outlet for eight hours a day. The {r['sites']} station shops average {num(a['station_orders_m']*1e6/365/r['sites'])} orders a day at {price(a['station_sales']/a['station_orders_m'])}. Assume 180 separate orders at $3.50 per neighbourhood shop at {a['blocks']} sites between stations. Exclude parcel fees."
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
        "The lease option removes shop costs and collects station and street rents. If sales halve, staff and equipment still cost money. Compare net cash with signed rental offers before rolling out."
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
        "cities/Iraq/data/annual.csv",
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
                f"{e['irr']:.2%}" if e["irr"] is not None else "No return",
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
        f"With {P['inflation']:.0%} inflation, the real return is {(1+launch['irr'])/(1+P['inflation'])-1:.2%}. Require $1.30 per $1 due. Both lower debt cases lose 10% of trips. Walk reach excludes public fees. Returns exclude tax.",
        10.0,
    )
    b.h("SWOT for this concession")
    risk = offers[n, "matched overrun", "buyer"]
    swot(
        b,
        f"One team maintains {a['fleet']} standard trains and serves {r['sites']} stations.",
        f"Commit {money(launch['through_opening'])} before service. Building takes {a['build']} of the 35 concession years.",
        f"Check sales before fitting out {r['sites']} stations and {a['blocks']} street units.",
        f"A 10% overrun takes cash to {money(risk['through_opening'])}. Check soil, utilities and currency.",
        size=9.2,
    )
    prompt = loans["prompt repayment"]
    stress = offers[n, "matched lower", "buyer"]
    rate = f"{prompt['irr']:.1%}" if prompt["irr"] is not None else "unresolved"
    b.p(
        f"Pay interest during construction and full instalments from opening, with 10% fewer trips and no public fee. This needs {money(prompt['through_opening'])} cash and {money(prompt['bank'])} bank debt. Cover is {prompt['cover']:.2f}x. Equity IRR is {rate}.",
        10.1,
    )
    if a["availability"] or not prompt["screen"]:
        b.p(
            "On hold. Revisit the scope, finance and willingness to pay before requesting public support.",
            10.6,
        )
    else:
        b.p(
            f"Verify land rights and prices. Half demand could require {money(stress['later_calls'])} in later calls.",
            10.6,
        )
    b.link(
        "Compare borrowing structures and actual investor cash",
        "cities/Iraq/data/financing.csv",
    )


def report(path, base, results, detail, rows, annual, first, view, stages):
    weights = tomllib.loads(ORIGIN.read_text())
    if [sum(x.values()) for x in weights.values()] != [
        100 * P["uk_share"],
        100 * (1 - P["uk_share"]),
    ]:
        raise ValueError("Origin budget drift")
    files = {ORIGIN, SOURCE}
    from . import brief

    data = path.parent.parent / "data"
    offers = investor_cases(data, results, annual, rows)
    parallel(data, results, annual)
    first_folder = path.parent.parent / "First-lines"
    brief.brief(
        path.with_name("Investor-brief.pdf"), files, weights, first, view, stages
    )
    write_csv(
        first_folder / "origin-budget.csv",
        [
            row
            for k, v in first["candidate"].items()
            for row in allocation(v["terms"], weights)
        ],
    )
    write_csv(
        data / "independent.csv",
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
    write_csv(data / "demand.csv", checks)
    write_csv(data / "service.csv", service_rows)
    write_csv(data / "equipment.csv", equipment)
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
    write_csv(data / "staffing.csv", staffing)
    b = Book(path)
    brief.pages(b, files, weights, first, view, stages)
    entries = list(directory([r["name"] for r in rows]))
    index(
        b,
        entries,
        results,
        stages["review"],
        offers["Baghdad", PRIMARY, "buyer"]["through_opening"],
    )
    cash = defaultdict(list)
    for x in annual:
        if x["scenario"] == PRIMARY:
            cash[x["name"]].append(x)
    with (data / "origin-budget.csv").open("w") as f:
        writer = None
        for i, r in enumerate(rows):
            if b.n + 1 != entries[i][2]:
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
    b.navigation = None
    annex(b, files, stages["review"])
    gallery(b, files)
    from . import reserve_pages, feeder_pages, starter
    from . import cost_pages

    cost_pages.pages(b, stages, files, "chapter21")
    reserve_pages.pages(b, stages["review"])
    feeder_pages.pages(b, *stages["feeders"], files, key="chapter22")
    b.group("Baghdad fieldwork", "chapter23")
    b.navigation = "Baghdad   /   Field survey sections"
    from . import stage_publication

    starter.shortlist(b, first)
    starter.route(
        b,
        first,
        view,
        files,
        stage_publication.view()["geography"]["cases"]["extended"]["net"],
    )
    starter.stations(b, view, "M09")
    starter.stations(b, view, "T03")
    starter.worksite(b, view, files)
    starter.research(b)
    b.group("Operating comparisons", "chapter24")
    b.navigation = "Operator comparisons   /   Full Baghdad"
    comparison(b, results, offers)
    observed = [
        (key, start) for start, key, _ in b.outline if key.startswith("chapter")
    ]
    expected = [(key, start) for _, key, start, _ in entries]
    if observed != expected or b.n != entries[-1][-1] or b.y > 784:
        raise ValueError(("Check book directory", observed, expected, b.n, b.y))
    b.c.save()
    return sorted(files)
