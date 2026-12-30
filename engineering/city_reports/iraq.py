"""Read the Baghdad investigation and the separate Iraqi city studies."""

import csv
import json
from math import fsum, isclose
from pathlib import Path

from engineering.station_rail.common import digest

IRAQ = Path("cities/Iraq")
COMPANY = IRAQ / "Iraqi-Railway-Company"
DATA = IRAQ / "data"
COUNTRY = Path("cities/catalogue/west-asia/Iraq")
REGION = "Mid-Euphrates"
REGIONAL_CITIES = {"Hillah", "Najaf", "Karbala"}
STAGES = IRAQ / "Baghdad-stages/plan.json"
SCHEDULES = (
    STAGES,
    STAGES.parent / "quarterly.csv",
    STAGES.parent / "cooling.csv",
    DATA / "accounts.json",
    DATA / "independent.csv",
    DATA / "service.csv",
    DATA / "staffing.csv",
    DATA / "guideway.csv",
    DATA / "financing.csv",
    DATA / "demand.csv",
    DATA / "supply.csv",
    DATA / "networks.csv",
)

# The book starts with the entire brief, then the index and a scope note.
BRIEF_PAGES = 30
INDEX_PAGE = BRIEF_PAGES + 1
SCOPE_PAGE = INDEX_PAGE + 1
FIRST_CITY = SCOPE_PAGE + 1
CITY_PAGES = 15
ANNEX_PAGE = 318
BRIEF = COMPANY.relative_to(IRAQ) / "Investor-brief.pdf"
BOOK = COMPANY.relative_to(IRAQ) / "Investment-plan.pdf"


def sources(root):
    return {path.as_posix(): digest(root / path) for path in SCHEDULES}


def book_link(prefix, title, page):
    return f"[{title}]({prefix}/{BOOK}#page={page})"


def chapter_link(prefix, offer, label=""):
    first = offer["chapter_start"]
    pages = f"{first}–{first + CITY_PAGES - 1}"
    return book_link(prefix, f"{label}, pages {pages}" if label else pages, first)


def rows(root, name, directory=DATA):
    with (root / directory / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def offers(root):
    """Keep the file order for pagination, independently of catalogue ordering."""
    for publication in (BRIEF, BOOK):
        if not (root / IRAQ / publication).is_file():
            raise ValueError(f"Missing Iraq publication {publication}")

    staffing = rows(root, "staffing.csv")
    costs = {(r["network"], r["scenario"]): r for r in staffing}
    bids = rows(root, "independent.csv")
    services = {}
    for row in rows(root, "service.csv"):
        if row["scenario"] == "independent":
            services.setdefault(row["network"], []).append(row)
    plans = rows(root, "guideway.csv")
    layouts = {p["network"]: p for p in plans}
    loans = rows(root, "financing.csv")
    open_cases = {(x["network"], x["case"]): x for x in loans}
    if len(open_cases) != len(loans):
        raise ValueError("Duplicated financing case")
    accounts = json.loads((root / DATA / "accounts.json").read_bytes())
    power = accounts["independent"]
    high = {
        r["network"]: r
        for r in rows(root, "demand.csv")
        if r["scenario"] == "matched range high"
    }
    names = {bid["network"] for bid in bids}
    if (
        len(names) != len(bids)
        or not {"Baghdad", REGION}.issubset(high)
        or accounts["physical_acceptance"]
        or set(power) != names
        or set(services) != names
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
    if FIRST_CITY + CITY_PAGES * len(bids) != ANNEX_PAGE:
        raise ValueError("Check Iraq chapter count against the book index")
    for index, bid in enumerate(bids):
        name = bid["network"]
        plan = costs[name, "independent"]
        more = costs[name, "matched more staff"]
        layout = layouts[name]
        if (
            bid["cost_basis"] != "optimised"
            or plan["first_service_year"] != bid["first_service_year"]
            or plan["sites"] != layout["stations"]
            or bid["original_fleet"] != layout["fleet"]
            or plan["irr"] != bid["irr"]
            or plan["equity"] != bid["total_equity_calls"]
            or bid["case"] != "independent"
            or not isclose(
                float(bid["annual_fares_usd_m"]),
                float(bid["paid_daily"]) * float(bid["mean_fare"]) * 365 / 1_000_000,
            )
        ):
            raise ValueError("Mismatched Iraq proposal for " + name)
        fee = float(bid["annual_service_fee_usd_m"])
        base = float(plan["annual_opex"])
        higher = float(more["annual_opex"])
        p = power[name]
        t = open_cases[name, "prompt repayment"]
        if (
            p["name"] != name
            or p["cost_basis"] != bid["cost_basis"]
            or p["active_trains"] + p["spare_trains"] != p["fleet"]
            or abs(p["installed"] - float(bid["installed_usd_m"])) > 1e-5
            or p["fleet"] != int(bid["fleet"])
            or not isclose(float(t["installed"]), p["installed"], abs_tol=1e-5)
            or not isclose(float(t["ticket"]), float(bid["mean_fare"]))
            or not isclose(float(t["paid"]), 0.9 * float(bid["paid_daily"]))
            or t["commitment"] != "False"
            or t["eligibility_confirmed"] != "False"
        ):
            raise ValueError("Mismatched power or financing case for " + name)
        lines = services[name]
        if (
            len(lines) != len({row["line"] for row in lines})
            or len(lines) != int(layout["services"])
            or sum(int(row["active"]) for row in lines) != p["active_trains"]
            or not isclose(
                fsum(float(row["route_km"]) for row in lines),
                float(layout["route_km"]),
                abs_tol=1e-6,
            )
            or not isclose(
                fsum(float(row["paid_daily"]) for row in lines),
                float(bid["paid_daily"]),
                abs_tol=1e-6,
            )
        ):
            raise ValueError("Mismatched concession services for " + name)
        result[name] = dict(
            chapter_start=FIRST_CITY + CITY_PAGES * index,
            irr=f"{float(bid['irr']):.2%}",
            lines=lines,
            build=p["build"],
            extra_office=more["admin_fte"],
            more_cover=f"{float(more['min_dscr']):.2f}",
            roster_cover=f"{float(plan['min_dscr']):.2f}",
            feed=f"${p['minibus_m']:.2f}m",
            field=f"{p['field_hours']:,.0f}",
            paid_field=f"${p['field_pay_m']:.2f}m",
            transfer=f"${p['vehicle_transfer_m']:.2f}m",
            factory_site=f"{p['factory_plot_m2']/1e4:.1f}",
            storage=f"{p['stationary_mwh']:,.1f}",
            active=p["active_trains"],
            spare=p["spare_trains"],
            per_km=f"${p['installed']/float(layout['route_km']):,.2f}m",
            commercial=f"${float(bid['annual_commercial_usd_m']):,.1f}m",
            shop_area=f"{float(bid['commercial_m2']):,.0f}",
            solar=f"{p['solar_fraction']:.1%}",
            panel=f"{p['pv_mwp']:,.1f}",
            energy=f"{p['electricity_gwh']:,.1f}",
            grid=f"{p['imported_gwh']:,.1f}",
            area=f"{p['solar_m2']/10000:,.1f}",
            pack_years=p["battery_replacement"],
            high=high.get(name),
            prompt=(
                "A stricter borrowing case assumes 10% fewer journeys. Interest falls due during construction "
                "and full repayments start at opening. "
                f"In that case shareholders would need ${float(t['through_opening']):,.1f}m by opening. "
                f"Minimum debt cover would be {float(t['cover']):.2f}×."
                + (
                    ""
                    if t["screen"] == "True"
                    else " That case falls short of the financing requirements."
                )
            ),
            routes=layout["services"],
            km=f"{float(layout['route_km']):,.1f}",
            ground=f"{float(layout['ground_km']):,.1f}",
            suburban=f"{float(layout['suburban_km']):,.1f}",
            ramps=f"{float(layout['ramp_km']):,.1f}",
            elevated=f"{float(layout['elevated_km']):,.1f}",
            credit=f"${float(layout['saving_optimised_usd_m']):,.1f}m",
            crossing=layout["crossing_groups"],
            walk=f"{float(layout['walk_people']):,.0f}",
            installed=f"${float(bid['installed_usd_m']):,.1f}m",
            cover=f"{float(bid['unsupported_dscr']):.2f}×",
            fare=f"${float(bid['mean_fare']):.2f}",
            terms=f"${float(bid['km_rate']):.2f}",
            minimum=f"{int(bid['minimum_paid_daily']):,}",
            index=f"{float(bid['inflation']):.0%}",
            population=f"{float(bid['opening_population']):,.0f}",
            share=f"{float(bid['rail_share']):.1%}",
            fleet=bid["fleet"],
            original=bid["original_fleet"],
            tph=f"{float(bid['max_tph']):.0f}",
            daily=f"{float(bid['paid_daily']):,.0f}",
            year=plan["first_service_year"],
            sites=plan["sites"],
            office=plan["admin_fte"],
            security=f"{int(plan['security_fte']):,}",
            budget=f"${base:,.2f}m",
            alternative=f"${higher:,.2f}m",
            saving=f"{1-base/higher:.1%}",
            equity=f"${float(plan['equity']):,.1f}m",
            status=(
                f"**On hold.** This case assumes an unapproved annual public payment of ${fee:,.1f}m."
                if fee
                else "This case assumes no public operating payment."
            ),
        )
    return result


def opening(root, prefix):
    """Use the same single-order case on all three Baghdad entry points."""
    accounts = json.loads((root / DATA / "accounts.json").read_bytes())
    guidance = accounts["guidance"]
    development = guidance["industry"]["development"]
    initial = development["Formation, legal advice and governance"]
    plan = json.loads((root / STAGES).read_bytes())
    case = plan["first"]
    (first,) = case["facilities"]
    terms = case["terms"]
    year = case["annual"][0]
    network = plan["guidance"]["network"]
    mandate = plan["guidance"]["mandate"]
    order, full = plan["orders"][str(network["interval_s"])][:2]
    calendar = guidance["commercial_delivery"]
    programme = order["programme_bid"]
    routes = programme["routes"]
    delivery = order["delivery"]
    vehicle = delivery["vehicle"]
    works = vehicle["works"]["plan"]
    active = delivery["supply"]["active_fleet"]
    (bus,) = [
        row
        for row in rows(root, "supply.csv")
        if (row["network"], row["roads"], row["plan"]) == ("Order1", "Return", "Single")
    ]
    (quarter,) = [
        row
        for row in rows(root, "quarterly.csv", STAGES.parent)
        if row["case"] == "first only" and row["q"] == "1"
    ]
    hot = [
        row
        for row in rows(root, "cooling.csv", STAGES.parent)
        if row["network"] == "Order1"
        and row["weather"] == "design"
        and float(row["ambient_c"]) == 48
        and float(row["rated_kw_thermal_per_unit"]) == 24
    ]
    if (
        accounts["physical_acceptance"]
        or plan["financial_close"]
        or plan["construction_release"]
        or plan["physical_acceptance"]
        or vehicle["complete_supplier_offer"]
        or vehicle["physical_acceptance"]
        or programme["operating_permission"]
        or any(route["authorisation"] for route in routes)
        or not hot
        or any(float(row["normal_margin_kw"]) >= 0 for row in hot)
    ):
        raise ValueError("Check Baghdad Phase 1 approvals, offers and cooling evidence")
    if (
        network != guidance["capital_plan"]["network"]
        or mandate != guidance["capital_plan"]["mandate"]
        or first["order"] != order["reserve_id"]
        or first["reserve_evaluation"] != order["reserve_evaluation"]
        or first["parent_assembly"] != order["assembly"]
        or any(
            delivery[k] != order[k]
            for k in ("reserve_id", "candidate", "evaluation", "assembly")
        )
        or order["provision"] != "resilient"
        or calendar != plan["guidance"]["calendar"]
        or network["first"] != ["M09", "T01", "T02", "T03"]
        or network["next"] != ["M15", "M16", "T04", "U01"]
        or [route["line"] for route in routes]
        != calendar["priority"][: len(network["first"])]
        or full["codes"] != network["first"] + network["next"]
        or full["candidate"] != calendar["depot_access"]["full_candidate"]
        or order["candidate"] != calendar["depot_access"]["candidate"]
        or full["sites"] <= first["sites"]
        or order["transfers"] != 5
        or sorted(order["codes"]) != sorted(network["first"])
        or terms["interval"] != order["interval"]
        or first["sites"] != order["sites"]
        or active != sum(route["working"] for route in routes)
        or order["fleet"] != programme["order_sets"]
        or order["fleet"] != vehicle["fleet"]
        or works["capacity_sets"] != vehicle["capacity_sets"]
        or not isclose(first["km"], order["km"])
        or not isclose(first["km"], fsum(route["km"] for route in routes))
        or int(bus["sites"]) != first["sites"]
        or int(bus["paid_duties"]) != first["sites"]
        or float(bus["rail_fare"]) != terms["ticket"]
        or not isclose(
            terms["daily"], order["boarding"]["paid"] + float(bus["new_paid"])
        )
    ):
        raise ValueError("Check Baghdad Phase 1 routes, trains and station links")
    if (
        plan["price_level"] != "2026 USD million"
        or terms["stages"] != 1
        or terms["pricing"] != "optimised"
        or first["stage"] != 1
        or first["retained"] != 0
        or not isclose(
            max(row["trips_m"] for row in case["annual"]) * 1_000_000,
            terms["daily"] * guidance["opening"]["service"]["equivalent_days"],
        )
        or first != plan["with_extension"]["facilities"][0]
        or year["year"] != 1
        or year["case"] != quarter["case"]
        or any(
            not isclose(year[k], float(quarter[k]))
            for k in ("anchor", "partner", "equity")
        )
        or not isclose(first["installed"], terms["installed"])
        or not isclose(first["total"], terms["all_in"])
        or not isclose(first["total"], first["gap"] + mandate["stage_target"])
        or not isclose(first["seed"], fsum(development.values()))
        or not isclose(first["anchor"], year["anchor"])
        or not isclose(year["equity"], year["anchor"] + year["partner"])
        or not isclose(first["equity"], first["anchor"] + first["partner"])
        or not isclose(first["total"], first["equity"] + first["buyer"] + first["bank"])
        or not isclose(
            first["buyer"], first["contract"] * accounts["policy"]["loan_share"]
        )
        or not isclose(first["deposit"] + first["buyer"], first["contract"])
        or not isclose(first["contract"] + first["local"], first["installed"])
    ):
        raise ValueError("Check Baghdad Phase 1 funding")

    dates = {r["line"]: r["earn_month"] for r in routes}
    access = programme["depot_access"]
    if (
        {k for k, v in dates.items() if v == min(dates.values())}
        != set(calendar["first_interchange"])
        or dates["T02"] != programme["latest_month"]
        or {s["trunk"] for s in access["sites"]} != {"T01", "T02", "T03"}
        or {s["trunk"] for s in access["contacts"].values()} != {"T01", "T03"}
        or any(
            dates[p["line"]] < dates[p["trunk"]] for p in access["contacts"].values()
        )
        or sum(s["assigned"] for s in access["sites"]) != order["fleet"]
        or access["links"] != len(access["sites"]) + len(access["contacts"])
        or access["train_path_proved"]
        or access["land_secured"]
        or len(access["contacts"]) != 2
    ):
        raise ValueError("Review the limits on opening and depot access")
    days = guidance["opening"]["service"]["equivalent_days"]
    stage = f"{prefix}/Baghdad-stages"
    review = plan["founding"]
    trip = review["journeys"]["peak"]["examples"]["medical_city"]
    proposal = review["alternatives"]["Order1"]
    smaller = review["alternatives"]["Ready"]
    if (
        review["proposal"] != "Order1"
        or review["financing_committed"]
        or review["award_authorised"]
        or proposal["ids"]["finance"] != first["finance_evaluation"]
        or not isclose(proposal["funding_m"], first["total"])
        or smaller["codes"] != ["M09", "T03"]
        or [leg["line"] for leg in trip["legs"]] != ["T03", "M09"]
        or review["journeys"]["road_observed"]
    ):
        raise ValueError("Update the contract comparison and passenger example")
    pool = case["investors"]["all"]
    if (
        terms["subscriptions"] != "pro_rata"
        or not isclose(pool["paid"], first["equity"])
        or not isclose(terms["irr"], pool["irr"])
        or not isclose(first["first_year_cash"], year["equity"])
        or not isclose(first["fresh_at_close"], year["equity"] - first["seed"])
        or not isclose(first["equity"], first["first_year_cash"] + first["later_calls"])
    ):
        raise ValueError("Check shareholder commitments and cash calls")
    return [
        "Investors would form the **Iraqi Railway Company** to seek a 35-year Baghdad concession. "
        f"Each 1% share would require a commitment of **${first['equity']/100:,.2f}m** including "
        f"${year['equity']/100:,.2f}m for year one. The model projects a {terms['irr']:.2%} nominal annual "
        "equity return before tax. Investors could lose capital.",
        "",
        f"**[The Baghdad vision]({stage}/network.svg)** covers {full['km']:.1f} km and {full['sites']} stations on eight lines. "
        "Keep the central ring M15, outer ring M16, north–south route T04 and local link U01 for later funding decisions.",
        "",
        f"**[Baghdad Phase 1]({stage}/README.md)** would connect the airport forecourt and Nahrawan on T01, "
        "Basmaya on T02 and Abu Ghraib on T03. The M09 ring joins them at five interchanges. "
        f"Build {first['km']:.1f} km and {first['sites']} stations. Order {order['fleet']} six-car battery trains, "
        f"with {active} in service at peak and {order['fleet']-active} spare. "
        f"Trains would run every {order['interval']/60:g} minutes in each direction.",
        "",
        f"**Opening sequence.** Build all four lines together. T01, T03 and M09 could open after month {dates['T03']} from financial close, "
        f"then T02 after month {dates['T02']}. Fund three outer depots and two curves linking M09 to the T01 and T03 depots. "
        "Secure the plots and demonstrate access, cooling, backup power and safety before opening.",
        "",
        f"**Revenue.** At maturity the plan assumes {terms['daily']:,.0f} daily paid trips, "
        f"including {float(bus['new_paid']):,.0f} from station minibuses. It counts ${terms['ticket']:.2f} per ride "
        f"over {days} equivalent days a year. Shops and advertising could bring additional profit.",
        "",
        f"**Capital.** [Installed cost]({prefix}/COSTS.md) is ${first['installed']:,.1f}m. "
        f"The [budget through opening]({prefix}/FUNDING.md) is ${first['total']:,.1f}m including formation, "
        f"reserves and financing. Shareholders would supply ${first['equity']:,.1f}m, including "
        f"${year['equity']:,.1f}m due in year one. If the full development budget is spent and credited, "
        f"shareholders would pay ${first['fresh_at_close']:,.1f}m of fresh cash at close and "
        f"${first['later_calls']:,.1f}m over the next three calls.",
        "",
        f"**Loans.** A bank could lend ${first['buyer']:,.1f}m with a UK Export Finance guarantee. "
        f"That is [{accounts['policy']['loan_share']:.0%} of the proposed ${first['contract']:,.1f}m export contract]"
        f"({prefix}/FUNDING.md#what-does-the-85-cover). With ${first['bank']:,.1f}m from Iraqi banks, "
        f"the two loans would cover {(first['buyer']+first['bank'])/first['installed']:.1%} of installed cost.",
        "",
        f"**First decision.** Invite expressions of interest. Appoint a lead for 90 days and authorise up to "
        f"${initial*1_000_000:,.0f} for formation and governance within a ${first['seed']:.1f}m development budget. "
        "Verify fares, land, prices and loan terms before choosing the scope of detailed feasibility.",
        "",
        f"**[Compare the first contracts]({prefix}/{BRIEF}#page=15).** From Abu Ghraib a passenger could "
        f"reach Imamain Al-Kadhimain Medical City in an estimated {trip['minutes']:.0f} minutes via T03 and M09. "
        f"These two lines with the larger factory would require ${smaller['equity_m']:,.1f}m of equity. "
        "The three-line comparison adds M15. The four-line proposal reaches all four priority destinations.",
        "",
        f"[{BRIEF_PAGES}-page investor brief]({prefix}/{BRIEF}) · "
        f"[Shareholder cash flow]({prefix}/{COMPANY.name}/Baghdad-capital.xlsx) · "
        f"[Route dates]({stage}/routes.csv)",
        "",
    ]


def baghdad_market(root, prefix, offer):
    """Keep the feeder experiment separate from the full service budget."""
    (trial,) = [
        row
        for row in rows(root, "networks.csv")
        if row["network"] == "Baghdad"
        and row["roads"] == "Return"
        and row["scenario"] == "Outer"
    ]
    if trial["sites"] != offer["sites"] or trial["commercial"] != "False":
        raise ValueError("Check the full Baghdad minibus study")
    return (
        f"The full Baghdad plan assumes {offer['daily']} paid trips a day at an average fare of {offer['fare']} "
        "for 365 days a year. It also counts commercial income. "
        f"A separate [minibus study]({prefix}/data/FEEDERS.md) prioritises outer stations. "
        f"At ${float(trial['rail_fare']):.2f} per ride and {float(trial['walk_share']):.0%} uptake "
        "among residents within walking distance, "
        f"it estimates {float(trial['paid_total']):,.0f} paid trips a day. "
        "Count journeys and check what households can afford before relying on the higher figure."
    )


def regional_choice(prefix, offer=None):
    text = (
        f"**One regional railway or three city railways.** The [Central Euphrates plan]({prefix}/{REGION}/README.md) "
        "(Mid-Euphrates) combines Karbala, Hillah and Najaf. E1, E2 and E3 continue through villages between the cities. "
        "Choose the regional concession or the three separate city proposals. "
        "Counting both would duplicate passengers, works and income."
    )
    if offer:
        text += " See " + chapter_link(prefix, offer, "Central Euphrates") + "."
    return text


def city(root, name):
    from .render import table

    data = offers(root)
    a = data[name]
    prefix = "../../../../Iraq"
    route = (
        "../../../../Baghdad/concession"
        if name == "Baghdad"
        else "engineering/metropolitan"
    )
    chapter = chapter_link(prefix, a, f"Full {name} network")
    lead = ["## Private railway concession", ""]
    if name == "Baghdad":
        lead.extend(opening(root, prefix))
        lead.extend(
            [
                "## City and network",
                "",
                "**Separate full Baghdad proposal.** The network below includes all four Phase 1 lines. "
                "It has its own timetable, fares and financing. Never add the two budgets or passenger counts.",
                "",
            ]
        )
    else:
        lead.extend(
            [
                f"**The full {name} network** is an independent option with its own land agreement and funding. "
                "Ask the city for permission to survey the routes and count journeys. "
                f"The [Baghdad Phase 1 investigation]({prefix}/Baghdad-stages/README.md) is separate. "
                "There are no supplier or lender offers.",
                "",
                "## City and network",
                "",
            ]
        )
    regional = (
        [regional_choice(prefix, data[REGION]), ""] if name in REGIONAL_CITIES else []
    )

    return [
        *lead,
        f"**{a['routes']} services · {a['km']} route km · {a['sites']} stations · {a['fleet']} trains**",
        "",
        f"The [installed estimate]({prefix}/COSTS.md) is **{a['installed']} before finance**, "
        f"or **{a['per_km']} per route km** at 2026 prices. It covers both tracks. "
        f"The model allows {a['build']} years for construction within a 35-year concession.",
        "",
        f"{chapter} · [National comparison](../NATIONAL-BRIEF.md) · [Network and stations]({route}/README.md)",
        "",
        *regional,
        f"![{name} concession map]({route}/network.svg)",
        "",
        f"Of the {a['suburban']} km in the suburbs, {a['ground']} km could run on fenced ground. "
        f"The whole network includes {a['ramps']} km of ramps and {a['elevated']} km of viaduct. "
        f"Survey {a['crossing']} crossing groups and check access for the {a['walk']} residents "
        "within a 1,300 m walk along mapped streets.",
        "",
        f"[Stops]({route}/stations.csv) · [Towns and changes]({route}/settlements.csv) · "
        f"[Civil works]({route}/guideway.csv) · [GIS]({route}/network.geojson)",
        "",
        "### Lines, service and fleet",
        "",
        f"A $1 entry charge, $0.20 per stop and {a['terms']} per km give an average fare of {a['fare']}. "
        "Compare the cost of a return trip with household budgets and existing bus and taxi fares.",
        "",
        (
            baghdad_market(root, prefix, a)
            if name == "Baghdad"
            else f"Survey passengers to test the estimate of {a['daily']} paid journeys per day over 365 days."
        ),
        "",
        table(
            [
                "Line",
                "Route km",
                "Calls",
                "Peak trains per hour per direction",
                "Trains in use",
                "Paid trips per day",
            ],
            [
                [
                    line["line"],
                    f"{float(line['route_km']):.2f}",
                    line["calls"],
                    f"{float(line['tph']):.0f}",
                    line["active"],
                    f"{float(line['paid_daily']):,.0f}",
                ]
                for line in a["lines"]
            ],
        ),
        "",
        f"The [service study]({prefix}/data/service.csv) assumes {a['population']} residents by opening. "
        f"Before allowing for distance charges, it assigns {a['share']} of journeys within reach of stations to rail. "
        f"The busiest line needs {a['tph']} departures an hour in each direction. "
        "Check loads, junctions, power and depot capacity.",
        "",
        f"Schedule {a['active']} trains across both directions and hold {a['spare']} in reserve. "
        f"Allow {a['feed']} a year for [station minibuses]({prefix}/data/FEEDERS.md). "
        "Count each linked journey once.",
        "",
        "## Energy and propulsion",
        "",
        "Assemble the trains in Iraq with one 400 kWh traction battery in each of six cars. "
        "Test the proposed bus components and embedded controls for railway use. "
        "Use protected charging contacts at stations. Prove cooling, braking, backup power and safe evacuation. "
        f"At the proposed frequency, {a['panel']} MWp of solar and {a['storage']} MWh of stationary storage "
        f"would supply {a['solar']} of {a['energy']} GWh a year. "
        f"Buy {a['grid']} GWh from the grid and find {a['area']} ha of equivalent solar sites. "
        f"Allow for pack replacement every {a['pack_years']} years.",
        "",
        f"[Parts and charging limits]({prefix}/BATTERY.md) · [Equipment schedule]({prefix}/data/equipment.csv)",
        "",
        "## Civil works, depot and manufacture",
        "",
        f"Survey [each crossing]({route}/crossings.csv) before specifying ground track. "
        "Where elevation is necessary, reuse standard precast spans. "
        f"Check [curve speeds]({prefix}/COSTS.md#a-few-seconds-can-change-where-a-line-fits), "
        "exceptional supports and erection access.",
        "",
        f"**Six-minute comparison.** At six-minute intervals the estimate uses {a['original']} trains. "
        f"Ground sections save {a['credit']} against the same service on an all-elevated railway. "
        f"The {a['fleet']}-train proposal already includes the selected mix of structures.",
        "",
        f"Seek [land for depots and fabrication]({prefix}/data/land-concession.csv) including "
        f"a {a['factory_site']} ha vehicle works site. Confirm lifting routes, tooling, inspection "
        "and spare parts with local workshops.",
        "",
        "## Workforce and construction programme",
        "",
        f"Budget {a['field']} person-hours for the identified work. Include {a['paid_field']} of additional pay "
        f"and employer costs after existing allowances, plus {a['transfer']} for train deliveries. "
        f"The [labour estimates]({prefix}/Baghdad-stages/PRODUCTION.md) use twice the Baghdad trade rate, "
        "10% retention and shift premiums. Verify local terms.",
        "",
        f"The model tests driverless service from {a['year']}. One security officer per station for "
        f"18 hours a day requires {a['security']} full-time roles including relief. Each station shop "
        "has an attendant for eight hours and monitored vending afterwards. "
        f"The office has {a['office']} staff. People approve payments and supervise operations.",
        "",
        "## Capital, operating costs and whole-life economics",
        "",
        f"Annual operating costs at opening are {a['budget']}. More staff on the same timetable "
        f"would cost {a['alternative']} a year. The proposed roster costs {a['saving']} less. "
        f"Check [staffing]({prefix}/data/staffing.csv), accessible assistance and rescue cover.",
        "",
        f"The model includes shops, advertising and selected lettings. Match the {a['shop_area']} m² "
        f"between stations to [mapped sites]({prefix}/data/commercial-sites.csv). "
        f"Check the assumed {a['commercial']} in annual income after costs against actual footfall and rents.",
        "",
        f"The full network needs **{a['equity']} in shareholder contributions**. The projected nominal "
        f"annual return on equity is **{a['irr']} before tax**. Investors can lose capital. The estimate assumes "
        f"fares and operating prices rise {a['index']} annually after opening. {a['status']} "
        f"At the proposed fare the model needs {a['minimum']} paid journeys a day to meet its financing requirements. "
        f"Without a public operating payment, cash in the weakest year covers {a['cover']} the debt payments due.",
        "",
        "This estimate assumes 80% borrowing against works, adds construction interest to debt "
        "and reduces repayments to the second bank for two years.",
        "",
        f"{a['prompt']} Compare the [account assumptions]({prefix}/data/README.md#complete-networks) and "
        f"[loan schedules]({prefix}/data/financing.csv).",
        "",
        "## Site, engineering and delivery evidence",
        "",
        f"Check [intersections between lines]({route}/interline.csv) and "
        f"[survey priorities]({route}/README.md#checks-before-commitment). "
        f"Review [operating cash and renewals]({prefix}/data/annual.csv) and "
        f"[investor payments]({prefix}/data/investor-cash.csv) for the same service and loan terms.",
        "",
        book_link(
            prefix,
            f"Find another city in the investment plan, page {INDEX_PAGE}",
            INDEX_PAGE,
        ),
        "",
    ]


def national(root, cities):
    from .render import table

    data = offers(root)
    names = [row["city"]["name"] for row in cities]
    if len(set(names)) != len(names) or set(names) != set(data) - {REGION}:
        raise ValueError("Check Iraqi city coverage")
    prefix = "../../../Iraq"
    baghdad = data["Baghdad"]
    index = book_link(prefix, f"City index, page {INDEX_PAGE}", INDEX_PAGE)
    scope = book_link(prefix, f"Scope, page {SCOPE_PAGE}", SCOPE_PAGE)
    annex = book_link(prefix, f"Technical annex from page {ANNEX_PAGE}", ANNEX_PAGE)

    def network(name):
        return "Full Baghdad" if name == "Baghdad" else name

    def reader(name):
        directory = f"{prefix}/{REGION}" if name == REGION else name
        anchor = "#city-and-network" if name == "Baghdad" else ""
        return f"[{network(name)}]({directory}/README.md{anchor})"

    return "\n".join(
        [
            "# Iraq railway concessions",
            "",
            "## The founding investment in Baghdad",
            "",
            *opening(root, prefix),
            f"The first {BRIEF_PAGES} pages of the investment plan are identical to the brief. "
            "Continue to the index to find a full city or regional study.",
            "",
            f"{index} · {scope} · {annex}",
            "",
            "## Independent city and regional options",
            "",
            f"The book compares {len(cities)} full city networks and one regional railway. Each needs "
            "its own 35-year concession, borrower, land agreement and accounts. "
            "The full Baghdad network includes the Phase 1 lines. Never add their costs or passenger counts.",
            "",
            regional_choice(prefix),
            "",
            "Choose a city for its service plan or use the page range to open the chapter in the book. "
            "The table shows installed works before financing at 2026 prices. Fares and journeys require local confirmation.",
            "",
            table(
                [
                    "Full network",
                    "Book pages",
                    "Route km",
                    "Stations",
                    "Trains",
                    "Average fare",
                    "Paid trips/day",
                    "Installed",
                ],
                [
                    [
                        reader(name),
                        chapter_link(prefix, a),
                        a["km"],
                        a["sites"],
                        a["fleet"],
                        a["fare"],
                        a["daily"],
                        a["installed"],
                    ]
                    for name, a in data.items()
                ],
            ),
            "",
            "## From daily journeys to train orders",
            "",
            baghdad_market(root, prefix, baghdad),
            "",
            f"The full Baghdad timetable requires {baghdad['active']} active trains across both directions "
            f"and {baghdad['spare']} spares. [Follow the trains]({prefix}/data/baghdad-runs.csv). "
            "Check terminal capacity, charging and crowding in the busiest direction.",
            "",
            f"At {float(baghdad['high']['paid_daily']):,.0f} daily journeys, full Baghdad would need "
            f"{baghdad['high']['max_tph']} trains an hour each way on the busiest line. "
            f"The higher demand estimate for Central Euphrates assumes {float(data[REGION]['high']['paid_daily']):,.0f} journeys "
            f"and {data[REGION]['high']['max_tph']} trains an hour. These higher volumes need separate train orders.",
            "",
            "Test 2.4 one-way journeys per resident per day against local counts. Measure travel to work, "
            "schools and hospitals, including time on foot. In Central Euphrates separate ordinary village "
            "journeys from pilgrimage peaks. Compare the same journeys by bus.",
            "",
            f"[Demand ranges]({prefix}/data/demand.csv) · [Service by line]({prefix}/data/service.csv) · "
            f"[Feeder assumptions]({prefix}/data/FEEDERS.md)",
            "",
            "## City routes, suburban track and costs",
            "",
            f"In [full Baghdad](../../../Baghdad/concession/README.md), {baghdad['ground']} km of fenced ground track, "
            f"{baghdad['ramps']} km of ramps and {baghdad['elevated']} km of viaduct make up {baghdad['km']} km. "
            "Survey crossings, utilities, flood risks and access before choosing ground track.",
            "",
            f"At six-minute intervals in both directions, this mix saves {baghdad['credit']} "
            f"against a fully elevated line at the same [optimised rates]({prefix}/COSTS.md). "
            "The installed estimates above already include the ground sections and use each city's proposed timetable.",
            "",
            f"[Equipment prices]({prefix}/data/equipment.csv) · [Track and cost register]({prefix}/data/guideway.csv) · "
            f"[Surveys and limitations]({prefix}/METROPOLITAN.md)",
            "",
            "## Where the trains get their power",
            "",
            "Assemble steel cars in Iraq and test the equipment under railway conditions. Six 400 kWh packs "
            "power each train. Charge at stops through protected contacts. Check local grid capacity for simultaneous "
            f"charging and secure roof or ground space for solar panels. [Train and charger design]({prefix}/BATTERY.md).",
            "",
            f"Full Baghdad would need {baghdad['panel']} MWp of solar panels, equivalent to {baghdad['area']} ha, "
            f"and {baghdad['storage']} MWh of storage. Solar would supply {baghdad['solar']} of "
            f"{baghdad['energy']} GWh a year. The grid would supply {baghdad['grid']} GWh. "
            "Use each city’s own timetable to check sites and replacement costs.",
            "",
            "## What changes after 2030",
            "",
            "Both staffing cases assume driverless trains with staffed control rooms, mobile response teams and station help points. "
            "The larger roster doubles station security and office staffing and extends shop cover from eight to 18 hours. "
            "Prove accessible assistance, evacuation and service recovery in each city.",
            "",
            "Compare annual costs at opening for the same timetable. Savings are relative to the larger roster. "
            "Each year is an estimate. Shareholder cash includes all equity contributions. "
            "Debt cover compares cash available with loan payments in the weakest year, "
            "excluding any public operating payment.",
            "",
            table(
                [
                    "Full network",
                    "Opening year",
                    "Annual cost",
                    "More staff",
                    "Saving",
                    "Shareholder cash",
                    "Equity IRR",
                    "Debt cover",
                ],
                [
                    [
                        network(name),
                        a["year"],
                        a["budget"],
                        a["alternative"],
                        a["saving"],
                        a["equity"],
                        a["irr"],
                        a["cover"],
                    ]
                    for name, a in data.items()
                ],
            ),
            "",
            f"[Staffing schedules]({prefix}/data/staffing.csv) · [Full network accounts]({prefix}/data/independent.csv) · "
            f"[Investor cash flows]({prefix}/data/investor-cash.csv)",
            "",
            "## What the authority and lenders would need",
            "",
            "The city would oversee fares and passenger protection and set the condition of the railway at handback. "
            "Identify public land for stations, depots, factories, solar panels and yards. Value the requested rent-free "
            "use and resolve title, relocation and access with residents before committing land.",
            "",
            f"Full networks assume fares and operating prices rise {baghdad['index']} annually after opening. "
            "The equity returns above are annual, nominal and before tax. They count 365 days of fares and include trading and rental income. Check shop sales and rents, "
            "then test fewer passengers and full repayments from opening. The model assumes "
            "80% borrowing on works, adds construction "
            "interest to debt and reduces repayments to the second bank for two years.",
            "",
            "The UK sourcing target is 20% of the proposed export package. The other 80% could come from "
            "Iraq or other suppliers. An 85% buyer loan would apply only to an eligible contract. "
            f"Check origin, deposits and [lending terms]({prefix}/data/financing.csv) for each network. No funding is committed.",
            "",
            "The [eight-service Baghdad concession](../../../Baghdad/concession/README.md) overlaps the "
            "[public planning case](../../../Baghdad/README.md#how-baghdad-enters-the-national-accounts). "
            "Keep their accounts separate. The [historical outline programme]"
            "(https://github.com/modernecotech/OpenSourceRail/blob/a2680811a26a72bcb273a9fabf09d8ed0e9bbfd3/cities/catalogue/west-asia/Iraq/NATIONAL-BRIEF.md) "
            "retains its original routes and assumptions.",
            "",
        ]
    )
