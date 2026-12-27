"""Publish the separate concession offer alongside the retained city studies."""

import csv
from pathlib import Path
from engineering.station_rail.common import digest

COMPANY = Path("cities/Iraq/Iraqi-Railway-Company")
COUNTRY = Path("cities/catalogue/west-asia/Iraq")
REGION = "Mid-Euphrates"


def sources(root):
    return {
        path.as_posix(): digest(root / path)
        for path in (COMPANY / "independent.csv", COMPANY / "staffing.csv")
    }


def offers(root):
    def rows(name):
        with (root / COMPANY / name).open() as f:
            return list(csv.DictReader(f))

    staffing = rows("staffing.csv")
    costs = {(r["network"], r["scenario"]): r for r in staffing}
    bids = rows("independent.csv")
    names = {bid["network"] for bid in bids}
    if (
        len(names) != len(bids)
        or len(costs) != len(staffing)
        or set(costs)
        != {
            (n, scenario)
            for n in names
            for scenario in ("independent", "matched more staff")
        }
    ):
        raise ValueError("Iraq concession schedules disagree")
    result = {}
    for bid in bids:
        name = bid["network"]
        plan = costs[name, "independent"]
        more = costs[name, "matched more staff"]
        if (
            plan["first_service_year"] != bid["first_service_year"]
            or plan["irr"] != bid["irr"]
            or plan["equity"] != bid["total_equity_calls"]
            or not (root / COMPANY / "Proposals" / (name + ".pdf")).is_file()
        ):
            raise ValueError("Mismatched Iraq proposal for " + name)
        fee = float(bid["annual_service_fee_usd_m"])
        base = float(plan["annual_opex"])
        higher = float(more["annual_opex"])
        result[name] = dict(
            demand=f"{float(bid['paid_daily']):,.0f} paid trips daily against a minimum of {int(bid['minimum_paid_daily']):,}",
            index=f"{float(bid['inflation']):.0%}",
            population=f"{float(bid['opening_population']):,.0f}",
            share=f"{float(bid['rail_share']):.0%}",
            fleet=bid["fleet"],
            original=bid["original_fleet"],
            tph=f"{float(bid['max_tph']):.0f}",
            daily=f"{float(bid['paid_daily']):,.0f}",
            year=plan["first_service_year"],
            sites=plan["sites"],
            office=plan["admin_fte"],
            security=plan["security_fte"],
            shops=plan["station_staff"],
            budget=f"${base:,.2f}m",
            alternative=f"${higher:,.2f}m",
            saving=f"{1-base/higher:.1%}",
            equity=f"${float(plan['equity']):,.1f}m",
            irr=f"{float(plan['irr']):.2%}",
            payment=f"${fee:,.0f}m" if fee else "None",
            status=(
                f"**On hold.** The return requires an unapproved annual service payment of ${fee:,.0f}m."
                if fee
                else f"The bid assumes no public operating payment. Test {float(bid['paid_daily']):,.0f} paid trips daily against a minimum of {int(bid['minimum_paid_daily']):,}."
            ),
        )
    return result


def city(root, name):
    a = offers(root)[name]
    company = "../../../../Iraq/Iraqi-Railway-Company"
    return [
        "## Private railway concession",
        "",
        f"[{name} investment proposal (PDF)]({company}/Proposals/{name}.pdf) · "
        f"[National comparison](../NATIONAL-BRIEF.md) · [Operating assumptions]({company}/README.md#driverless-service-after-2030)",
        "",
        f"The proposed Iraqi Railway Company would open driverless service in {a['year']} under a 35-year concession including construction. "
        f"Electronic gates and help points support one security officer at each of {a['sites']} stations during 18 hours of service. "
        f"The roster allows {a['security']} full-time security roles with relief. Each station shop has one attendant for eight hours and monitored vending afterwards. "
        f"AI would help {a['office']} office staff prepare orders, schedules and accounts. People approve payments and supervise operations.",
        "",
        f"Test {a['population']} residents by opening and {a['share']} rail use for accessible journeys before distance pricing. "
        f"The [service study]({company}/service.csv) sizes {a['fleet']} trains including spares against {a['original']} originally. "
        f"The busiest line needs {a['tph']} departures an hour in each direction. Validate loads, junctions, power and depot capacity.",
        "",
        f"Opening annual operating cost is estimated at **{a['budget']}**, compared with {a['alternative']} for more staff on the same timetable, a **{a['saving']}** reduction. "
        f"Both cases include automation. The private bid requires {a['equity']} of shareholder cash and models a nominal pre-tax equity IRR of {a['irr']} with fares and operating prices rising {a['index']} annually after opening. {a['status']}",
        "",
        "These projections depend on lower construction prices, unverified passenger and shop demand, land rights and independent approval. The engineering estimates below retain their original assumptions.",
        "",
    ]


def national(root, cities):
    from .render import table

    data = offers(root)
    names = sorted(row["city"]["name"] for row in cities)
    if set(data) != set(names) | {REGION}:
        raise ValueError("Check Iraqi city coverage")
    company = "../../../Iraq/Iraqi-Railway-Company"

    def row(name):
        a = data[name]
        study = "../../../Iraq/Mid-Euphrates" if name == REGION else name
        return [
            f"[{name}]({study}/README.md)",
            f"[PDF]({company}/Proposals/{name}.pdf)",
            a["year"],a["daily"],a["fleet"],
            a["budget"],
            a["alternative"],
            a["saving"],
            a["equity"],
            a["irr"],
            a["payment"],
        ]

    return "\n".join(
        [
            "# Iraq railway concessions",
            "",
            f"[Investment book]({company}/Investment-plan.pdf) · [Company and financing]({company}/README.md) · "
            f"[Staffing schedule]({company}/staffing.csv) · [Investor cash flows]({company}/investor-cash.csv)",
            "",
            "Assess each 35-year concession independently. Each Iraqi borrower pays its own development costs and debt. "
            "The Mid-Euphrates option connects Karbala, Hillah and Najaf with towns and airports. Choose it in place of the three urban concessions.",
            "",
            "## What changes after 2030",
            "",
            "Driverless trains run under protected control. Each station has electronic gates, help points and one security officer throughout service. "
            "Railway shops have one attendant for eight hours, then automated vending. AI assists a small office with stock, invoices and staffing. "
            "Retain controllers, mobile response, maintenance and rescue. Require trials of accessible assistance, emergency exits and service recovery before award.",
            "",
            "Both staffing cases include the same trains, fares and technology. The higher case doubles station security and office staffing and covers shops for 18 hours. "
            f"Savings compare opening budgets in US dollars. Fares and operating prices rise {data['Baghdad']['index']} annually after opening. "
            "Pages 2 and 3 of the book compare practices in London, Sydney, Dubai and Tokyo.",
            "",
            "## From daily journeys to train orders",
            "",
            f"[Demand and cost ranges]({company}/demand.csv) · [Service by line]({company}/service.csv)",
            "",
            "Project population to opening and test 2.4 one-way journeys per resident per day. Estimate access from mapped destinations, then test rail share, visitors, induced trips and price response. "
            "Allow extra trains, power, depot and station works when demand rises. The three-million Mid-Euphrates test needs 34 departures per hour on its busiest line and exceeds the 30-train planning limit.",
            "",
            "## Independent bids",
            "",
            "Equity includes every shareholder contribution. IRR is the projected nominal pre-tax annual return on that cash. "
            "**Study Baghdad and the Mid-Euphrates first.** Both high-demand cases clear the return and loan tests without public operating payments.",
            "",
            f"Baghdad tests {data['Baghdad']['demand']}. Mid-Euphrates tests {data[REGION]['demand']}. "
            "Verify ordinary travel, fares and supplier prices. These returns apply to complete networks. Each first line needs its own budget.",
            "",
            table(
                [
                    "Plan",
                    "Bid",
                    "Opening","Paid trips/day","Fleet",
                    "Annual cost",
                    "More staff",
                    "Saving",
                    "Equity",
                    "IRR",
                    "Annual public payment",
                ],
                [row(name) for name in names + [REGION]],
            ),
            "",
            "## What the authority and lenders would need",
            "",
            "Seek rent-free use of routes, stations, depots, factories and yards for the concession term. The company would trade at stations and under viaducts and lease other units. "
            "Compare net margins with rents and test half sales. Confirm fares, land, passenger demand and supplier quotes before relying on the lower bid prices.",
            "",
            "OpenSourceRail UK would target 20% UK equipment and advice and 80% Iraqi or other supply within the proposed export package. "
            "The separate borrowing plan combines buyer credit and bank debt for 80% of construction. Shareholders cover the balance, fees and reserves. No financing is committed.",
            "",
            "The [active eight-service Baghdad plan](../../../Baghdad/METROPOLITAN-NETWORK.md) replaces the earlier catalogue layout for this exercise. "
            "Keep the [historical outline programme](https://github.com/modernecotech/OpenSourceRail/blob/a2680811a26a72bcb273a9fabf09d8ed0e9bbfd3/cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) separate from these bids. "
            "The [public planning case](../../../Baghdad/README.md#how-baghdad-enters-the-national-accounts) and private concession cover overlapping works.",
            "",
        ]
    )
