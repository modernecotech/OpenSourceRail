"""Publish the separate concession offer alongside the retained city studies."""

import csv
import json
from pathlib import Path
from engineering.station_rail.common import digest

COMPANY = Path("cities/Iraq/Iraqi-Railway-Company")
COUNTRY = Path("cities/catalogue/west-asia/Iraq")
REGION = "Mid-Euphrates"
START = COMPANY.parent / "First-lines/summary.json"
STAGES = COMPANY.parent / "Baghdad-stages/plan.json"


def sources(root):
    return {
        path.as_posix(): digest(root / path)
        for path in (
            COMPANY / "independent.csv",
            COMPANY / "staffing.csv",
            COMPANY / "guideway.csv",
            COMPANY / "financing.csv",
            COMPANY / "demand.csv",
            COMPANY / "accounts.json",
            START,
            STAGES,
        )
    }


def offers(root):
    def rows(name):
        with (root / COMPANY / name).open() as f:
            return list(csv.DictReader(f))

    staffing = rows("staffing.csv")
    costs = {(r["network"], r["scenario"]): r for r in staffing}
    bids = rows("independent.csv")
    plans = rows("guideway.csv")
    layouts = {p["network"]: p for p in plans}
    loans = rows("financing.csv")
    open_cases = {(x["network"], x["case"]): x for x in loans}
    if len(open_cases) != len(loans):
        raise ValueError("Duplicated financing case")
    power = json.loads((root / COMPANY / "accounts.json").read_bytes())["independent"]
    high = {
        r["network"]: r
        for r in rows("demand.csv")
        if r["scenario"] == "matched range high"
    }
    names = {bid["network"] for bid in bids}
    if (
        len(names) != len(bids)
        or set(layouts) != names
        or len(plans) != len(names)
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
        layout = layouts[name]
        if (
            plan["first_service_year"] != bid["first_service_year"]
            or plan["sites"] != layout["stations"]
            or bid["original_fleet"] != layout["fleet"]
            or plan["irr"] != bid["irr"]
            or plan["equity"] != bid["total_equity_calls"]
            or not (root / COMPANY / "Proposals" / (name + ".pdf")).is_file()
        ):
            raise ValueError("Mismatched Iraq proposal for " + name)
        fee = float(bid["annual_service_fee_usd_m"])
        base = float(plan["annual_opex"])
        higher = float(more["annual_opex"])
        p = power[name]
        t = open_cases[name, "prompt repayment"]
        if (
            p["name"] != name
            or abs(p["installed"] - float(bid["installed_usd_m"])) > 1e-5
            or p["fleet"] != int(bid["fleet"])
        ):
            raise ValueError("Mismatched power case for " + name)
        result[name] = dict(
            solar=f"{p['solar_fraction']:.1%}",
            panel=f"{p['pv_mwp']:,.1f}",
            energy=f"{p['electricity_gwh']:,.1f}",
            grid=f"{p['imported_gwh']:,.1f}",
            area=f"{p['solar_m2']/10000:,.1f}",
            pack_years=p["battery_replacement"],
            high_tph=high.get(name, {}).get("max_tph"),
            prompt=f"With 10% fewer journeys, interest paid during construction and full repayment starting at opening, test ${float(t['through_opening']):,.1f}m in shareholder funds through opening. This gives {float(t['cover']):.2f}× cover and {float(t['irr']):.1%} equity IRR."
            + ("" if t["screen"] == "True" else " Hold this case for redesign."),
            routes=layout["services"],
            km=f"{float(layout['route_km']):,.1f}",
            ground=f"{float(layout['ground_km']):,.1f}",
            suburban=f"{float(layout['suburban_km']):,.1f}",
            ramps=f"{float(layout['ramp_km']):,.1f}",
            elevated=f"{float(layout['elevated_km']):,.1f}",
            credit=f"${float(layout['saving_base_usd_m']):,.1f}m",
            crossing=layout["crossing_groups"],
            walk=f"{float(layout['walk_people']):,.0f}",
            installed=f"${float(bid['installed_usd_m']):,.1f}m",
            reduction=f"{float(bid['price_reduction']):.1%}",
            cover=f"{float(bid['unsupported_dscr']):.2f}×",
            fare=f"${float(bid['mean_fare']):.2f}",
            terms=f"${float(bid['km_rate']):.2f}",
            estimate=f"${float(bid['central_installed_usd_m']):,.1f}m",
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


def opening(root, prefix):
    source = json.loads((root / START).read_bytes())
    plan = json.loads((root / STAGES).read_bytes())
    first, next_stage = plan["primary"]["facilities"]
    t = plan["primary"]["terms"]
    if plan["financial_close"] or plan["construction_release"] or t["stages"] != 2:
        raise ValueError("Review staged concession")
    staged = prefix.rsplit("/", 1)[0] + "/Baghdad-stages"
    x = source["candidate"]
    with (root / COMPANY / "financing.csv").open() as stream:
        loans = {(r["network"], r["case"]): r for r in csv.DictReader(stream)}
    m = loans["First", "sponsor 200 average ticket"]
    both = loans["Together", "sponsor 500 average ticket"]
    low = loans["Together", "low cost 200 test"]
    if (
        source["physical_acceptance"]
        or source["commercial_approval"]
        or x["First"]["field"]["lines"] != "M09"
        or x["Together"]["field"]["lines"] != "M09 + T03"
        or any(
            float(r["ticket"]) != 2
            or float(r["paid"]) != x[r["network"]]["field"]["paid"]
            or abs(float(r["installed"]) - x[r["network"]]["cost"]["installed"]) > 1e-6
            for r in [m, both]
        )
    ):
        raise ValueError("Check the new opening scope")
    return [
        f"**[Two rounds of capital for Baghdad]({staged}/README.md).** Seek ${first['anchor']:,.0f}m initially for {first['km']:.1f} km and another ${next_stage['anchor']:,.0f}m one year later to add {next_stage['km']:.1f} km. "
        f"At optimistic fixed prices these require ${first['total']:,.1f}m and ${next_stage['total']:,.1f}m including interest, fees and reserves. "
        f"Arrange ${first['partner']:,.1f}m and ${next_stage['partner']:,.1f}m in additional equity plus separate bank facilities. The founding investor's nominal pre-tax return is {t['lead_irr']:.2%} at equal share prices. "
        f"[Check the quarterly calls]({staged}/quarterly.csv) before ordering. The short openings and full Baghdad proposal overlap the staged option.",
        "",
        f"**First study in eastern Baghdad.** Survey [M09 and T03]({prefix}/README.md) together. Test a $2 net fare, without land sales, public operating payments or shop income. "
        f"M09 alone has {x['First']['cost']['sites']} stations over {x['First']['cost']['km']:.2f} km. It needs {int(m['minimum']):,} paid journeys per day with ${float(m['through_opening']):,.0f}m of shareholder capital. "
        f"At {float(m['paid']):,.0f} daily journeys the pre-tax return on that cash could reach {float(m['irr']):.2%}.",
        "",
        f"Both lines would reach {x['Together']['access']['short_walk']:,.0f} residents within 800 m on foot over {x['Together']['cost']['km']:.2f} km. "
        f"Test ${float(low['installed']):,.1f}m at optimistic local prices and ${float(both['installed']):,.1f}m at central prices. "
        f"With ${float(both['through_opening']):,.0f}m from shareholders at central prices, the pair needs {int(both['minimum']):,} paid trips per day. At {float(both['paid']):,.0f} the test gives {float(both['cover']):.2f}× cover and {float(both['irr']):.2%} equity IRR.",
        "",
        f"Confirm fares, transfers, component prices and the peak timetable. Both cases pay interest during construction and repay both loans from opening. [Fieldwork guide]({prefix}/Field-book.pdf) · [First routes]({prefix}/network.svg) · [Equipment and financing]({prefix}/Procurement-and-finance.pdf)",
        "",
    ]


def city(root, name):
    a = offers(root)[name]
    company = "../../../../Iraq/Iraqi-Railway-Company"
    route = (
        "../../../../Baghdad/concession"
        if name == "Baghdad"
        else "engineering/metropolitan"
    )
    pricing = (
        f"a {a['reduction']} reduction against the central {a['estimate']} budget"
        if a["reduction"] != "0.0%"
        else "the central estimate"
    )
    return [
        "## Private railway concession",
        "",
        f"[{name} investment proposal (PDF)]({company}/Proposals/{name}.pdf) · "
        f"[National comparison](../NATIONAL-BRIEF.md) · [Operating assumptions]({company}/README.md#driverless-service-after-2030)",
        "",
        *(opening(root, "../../../../Iraq/First-lines") if name == "Baghdad" else []),
        f"![{name} concession map]({route}/network.svg)",
        "",
        f"The [current proposal]({route}/README.md) has {a['routes']} services on {a['km']} km. "
        f"Of {a['suburban']} suburban km, {a['ground']} km could run on fenced ground. "
        f"The full line includes {a['ramps']} km of ramps and {a['elevated']} km of viaduct. "
        f"Survey {a['crossing']} crossing groups and confirm access for the {a['walk']} residents within a 1,300 m street walk.",
        "",
        f"At six-minute intervals, this layout saves an estimated {a['credit']} against the same service fully elevated at base prices. "
        f"[Stops]({route}/stations.csv) · [Towns and changes]({route}/settlements.csv) · [Civil works]({route}/guideway.csv) · [GIS]({route}/network.geojson)",
        "",
        *(
            [
                f"For a single concession serving all three cities and the villages between them, see the [Central Euphrates through services](../../../../Iraq/Mid-Euphrates/README.md). Choose one of these alternatives before commissioning a study.",
                "",
            ]
            if name in {"Hillah", "Najaf", "Karbala"}
            else []
        ),
        f"Build the trains locally, with six 400 kWh traction batteries per set, embedded controllers and bus components where their duty can be verified. "
        f"Charge through isolated contacts at stations. At the proposed frequency, {a['panel']} MWp of solar and stationary storage provide {a['solar']} of {a['energy']} GWh a year. "
        f"Buy {a['grid']} GWh from the grid. Seek {a['area']} ha of equivalent solar sites. Allow for pack replacement every {a['pack_years']} years. "
        f"[Review parts, charger limits and verification](../../../../Iraq/BATTERY.md) · [Equipment order]({company}/equipment.csv).",
        "",
        f"The proposed Iraqi Railway Company would open driverless service in {a['year']} under a 35-year concession including construction. "
        f"Electronic gates and help points support one security officer at each of {a['sites']} stations during 18 hours of service. "
        f"The roster allows {a['security']} full-time security roles with relief. Each station shop has one attendant for eight hours and monitored vending afterwards. "
        f"AI would help {a['office']} office staff prepare orders, schedules and accounts. People approve payments and supervise operations.",
        "",
        f"Test {a['population']} residents by opening and {a['share']} rail use for accessible journeys before distance pricing. "
        f"The [service study]({company}/service.csv) sizes {a['fleet']} trains including spares against {a['original']} at six-minute intervals. "
        f"The busiest line needs {a['tph']} departures an hour in each direction. Validate loads, junctions, power and depot capacity.",
        "",
        f"Opening annual operating cost is estimated at **{a['budget']}**, compared with {a['alternative']} for more staff on the same timetable, a **{a['saving']}** reduction. "
        f"Both cases include automation. The private bid requires {a['equity']} of shareholder cash and models a nominal pre-tax equity IRR of {a['irr']} with fares and operating prices rising {a['index']} annually after opening. {a['status']}",
        "",
        f"Test {a['daily']} paid journeys per day. A $1 entry fee plus $0.20 per stop and {a['terms']} per km gives a modelled average of {a['fare']}. "
        f"The bid allows {a['installed']} for construction and opening works, {pricing}. "
        f"Minimum debt cover without public service payments is {a['cover']}. Confirm passenger and shop demand, supplier prices, land rights and approvals.",
        "",
        f"The full bid assumes construction interest is added to debt and lower payments to the second bank for two years. {a['prompt']} "
        f"[Review the borrowing conditions](../../../../Iraq/FUNDING.md) and [alternative loans]({company}/financing.csv).",
        "",
        "The following outline retains its original route and estimate for comparison. Use the concession map above for the current investment proposal.",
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
            a["year"],
            a["daily"],
            a["fleet"],
            a["budget"],
            a["alternative"],
            a["saving"],
            a["equity"],
            a["irr"],
            a["payment"],
        ]

    def civil(name):
        a = data[name]
        folder = (
            "../../../Iraq/Mid-Euphrates"
            if name == REGION
            else (
                "../../../Baghdad/concession"
                if name == "Baghdad"
                else name + "/engineering/metropolitan"
            )
        )
        return [
            f"[{name}]({folder}/README.md)",
            a["km"],
            a["suburban"],
            a["ground"],
            a["ramps"],
            a["elevated"],
            a["credit"],
            a["installed"],
            a["reduction"],
            a["cover"],
        ]

    held = sum(a["payment"] != "None" for a in data.values())
    reductions = [name for name, a in data.items() if a["reduction"] != "0.0%"]
    return "\n".join(
        [
            "# Iraq railway concessions",
            "",
            f"[30-page investor brief]({company}/Investor-brief.pdf) · [Investment book]({company}/Investment-plan.pdf) · [Company and financing]({company}/README.md) · "
            f"[Staffing schedule]({company}/staffing.csv) · [Investor cash flows]({company}/investor-cash.csv)",
            "",
            "Assess each 35-year concession independently. Each Iraqi borrower pays its own development costs and debt. "
            "The Central Euphrates option (Mid-Euphrates) combines the Karbala, Hillah and Najaf networks into one local railway. E1, E2 and E3 continue through villages between city centres. The same fare covers transfers and E3 serves both airport approaches. Choose it in place of the three urban concessions.",
            "",
            "## Where to start",
            "",
            *opening(root, "../../../Iraq/First-lines"),
            "Use Hillah and Basra as comparisons. Count daily travel, inspect plots for depots and workshops and time access to schools, jobs, hospitals and bus routes. In Central Euphrates count everyday village demand separately from pilgrimage peaks.",
            "",
            "## City routes, suburban track and costs",
            "",
            "The Baghdad method links neighbourhoods, through routes and transfers. Longer sections can descend where there is space for fenced track and separate road and pedestrian crossings. Urban sections, difficult approaches and river spans remain raised.",
            "",
            f"[Equipment price schedule]({company}/equipment.csv) · [Track and cost register]({company}/guideway.csv) · [Method, surveys and limitations](../../../Iraq/METROPOLITAN.md)",
            "",
            "The first five distances are in km. Ground, ramps and elevated sections make up the route total. Savings compare the same six-minute service fully elevated and with ground sections at base prices. The bid includes the extra trains, infrastructure and shops for the demand test. The reduction shows how far the bid price is below its central estimate. Cover excludes any public payment.",
            "",
            table(
                [
                    "Route plan",
                    "Total",
                    "Suburban",
                    "Ground",
                    "Ramps",
                    "Elevated",
                    "Base saving",
                    "Installed bid",
                    "Reduction",
                    "Debt cover",
                ],
                [civil(name) for name in data],
            ),
            "",
            f"At the tested bids, {len(data)-held} choices clear the 12% equity and 1.30× debt coverage tests without an operating payment. "
            f"Require lower quotes for {', '.join(reductions)}. Keep Fallujah conditional on the most optimistic price case. No city carries another city's debt.",
            "",
            "## Where the trains get their power",
            "",
            "Buy mass-produced components, assemble steel cars in Iraq and test industrial controls on the railway. Six 400 kWh packs power each train. Charge at a stop through protected couplings. No pantograph or continuous traction rail is priced. Follow the [parts and duty calculations](../../../Iraq/BATTERY.md).",
            "",
            "The table uses each full bid’s train frequency. Hourly solar output and storage supply part of the annual electricity. Test each local grid for the remaining power and simultaneous charging. Include suitable roofs and solar sites in the land grant with depot access, factories and yards.",
            "",
            table(
                [
                    "Network",
                    "Solar MWp",
                    "Equivalent ha",
                    "Use GWh/yr",
                    "Solar share",
                    "Buy GWh/yr",
                    "Pack life, years",
                ],
                [
                    [
                        n,
                        *(
                            str(data[n][k])
                            for k in (
                                "panel",
                                "area",
                                "energy",
                                "solar",
                                "grid",
                                "pack_years",
                            )
                        ),
                    ]
                    for n in names + [REGION]
                ],
            ),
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
            f"Allow extra trains, power, depot and station works when demand rises. The three-million Mid-Euphrates test needs {data[REGION]['high_tph']} departures per hour on its busiest line. The five-million Baghdad test needs {data['Baghdad']['high_tph']}. The planning limit is 30. Check terminals, charging and crowd management in the field.",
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
                    "Opening",
                    "Paid trips/day",
                    "Fleet",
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
            "Full bids test 80% construction debt with capitalised interest and two reduced commercial payments. Shareholders cover the balance, fees and reserves. "
            "The two opening options pay current interest and full loan service from opening. An 85% buyer loan applies only to the confirmed export contract. Check buyer funding, separate local debt, guarantees and fees in the [funding proposal](../../../Iraq/FUNDING.md). No financing is committed.",
            "",
            "The [active eight-service Baghdad concession](../../../Baghdad/concession/README.md) replaces the earlier catalogue layout for this exercise. "
            "Keep the [historical outline programme](https://github.com/modernecotech/OpenSourceRail/blob/a2680811a26a72bcb273a9fabf09d8ed0e9bbfd3/cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) separate from these bids. "
            "The [public planning case](../../../Baghdad/README.md#how-baghdad-enters-the-national-accounts) and private concession cover overlapping works.",
            "",
        ]
    )
