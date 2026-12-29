"""30-page invitation to establish and finance an Iraqi operator."""

from .inputs import study
from .book import Book, money, num
from .survey import REGION
from .basemap import contexts
from .capital import SEED, REQUEST
from .independent import PRIMARY
from .visuals import image, BASE
from . import starter as opening

COMPANY = opening.COMPANY
BAG = "Baghdad"


def brief(path, rows, results, offers, files, weights, first, view, stages):
    b = Book(path, "Founding brief")
    from .stage_chapter import chapter

    from . import feeder_pages, reserve_pages

    review = stages["review"]
    lead = review["alone"]["terms"]
    s1, s2 = review["both"]["facilities"]
    one = review["alone"]["annual"][0]
    raw = {r["name"]: r for r in rows}

    def account(n, label=PRIMARY):
        return results[n, label]

    def cash(n, label=PRIMARY):
        return offers[n, label, "buyer"]

    def link(label, doc):
        b.link(label, COMPANY + doc)

    def name(n):
        return "Central Euphrates" if n == REGION else n

    def page(section, title):
        b.page(section, title)

    def map_page(n):
        d = study(n)
        a = account(n)
        page("Expansion options   /   Full network", name(n))
        b.kpis(
            (f"{a['km']:.1f} km", "Route length"),
            (str(raw[n]["sites"]), "Stations"),
            (f"{a['annual_paid_m']/365:.2f}m", "Paid trips / day"),
        )
        b.map(d, list(contexts(n, files)))
        b.p(
            "Proposed routes and stations. Map data © OpenStreetMap contributors, Natural Earth and Protomaps.",
            9.5,
        )
        if n == BAG:
            b.h("How the first section could grow")
            b.p(
                "M09 would form part of a ring. Four trunks would link the rings across the Tigris. Extend trains to the airport and outer centres including Abu Ghraib, Sab al Bor and Mahmoudiyah. Use protected ground sections where crossings allow. No tunnels are assumed.",
                11,
            )
        else:
            b.h("One fare and one network for three cities")
            b.p(
                "E1 links Karbala and Hillah via Al Hindiyah and the villages near Abu Gharaq. E2 serves Hillah, Al Kifl, Kufa and Najaf. E3 serves both airport approaches between Karbala and Najaf. There is no city-boundary change or second entry fee.",
                11,
            )
        b.p(
            f"This full-network scenario tests {money(a['installed'])} of installed works, {money(cash(n)['through_opening'])} of investor cash and a conditional {cash(n)['irr']:.1%} equity return. It replaces any overlapping bid.",
            10,
        )
        link("Open the individual 15-page proposal", "Proposals/" + n + ".pdf")

    b.page("Founding proposal    /    Iraq", "Iraqi Railway Company", "chapter0", True)
    b.p(
        "Found a private Iraqi railway company. Assemble the trains locally with an OpenSourceRail partner in the UK.",
        14,
    )
    image(b, files, BASE + "hero-elevated-station.webp", 238)
    b.p("OpenSourceRail station concept. Illustrative design for discussion.", 9.5)
    b.kpis(
        (money(s1["anchor"]), "Lead subscription"),
        (f"{s1['km']:.1f} km", "First three routes"),
        (money(one["equity"]), "Year one equity"),
    )
    b.h("What the founding investor could earn")
    b.p(
        f"Stage 1 needs {money(s1['total'])}, above the original $2bn limit. Add {money(one['partner'])} to the lead subscription in year one. Seek M09 fares after month 39. At equal share prices the founder could earn {lead['lead_irr']:.2%} annually on the first order. See pages 3–12.",
        11.2,
    )
    b.call(
        "Pre-tax return with construction at 2026 prices. Fares and operating costs rise 3% a year after opening. Survey M09 and T03 first. No offers are binding."
    )
    b.link(
        "Technical and financial reference for each independent concession",
        COMPANY + "Investment-plan.pdf",
    )

    b.cost_page(first)
    chapter(b, stages, files, first)
    opening.shortlist(b, first)
    opening.route(b, first, view, files)
    page("Smaller options", "Could we start with less capital?")
    reserve_pages.short_options(b, review)
    feeder_pages.overview(b, *stages["feeders"], files)
    feeder_pages.fleet(b, *stages["feeders"], files)
    page("Engineering", "How much reserve should we buy?")
    reserve_pages.option(b, review)
    page("Iraqi manufacture", "Equipment for the next set of trains")
    reserve_pages.plant_page(b, review)
    page("Grid resilience", "What happens when power fails?")
    reserve_pages.continuity(b, review)
    page("Commissioning", "Cooling needs a witnessed trial")
    reserve_pages.heat(b, review)
    opening.social(b, None, stage=review)
    partnership(b, review, weights, account(BAG))
    map_page(BAG)
    map_page(REGION)
    page(
        "Central Euphrates    /    Through trains",
        "How villages join the city networks",
    )
    d = study(REGION)
    from .cartography import passenger

    b.p(
        "A passenger in Al Kifl can board the local train for Hillah in one direction or Kufa and Najaf in the other. At Hillah, transfer to E1 for Karbala. The regional bid includes the complete urban services in all three cities and replaces their individual bids.",
        11,
    )
    b.draw(passenger(d))
    b.y += 354
    trial = d["costs"]["villages"]
    chosen = d["costs"]["extended"]
    b.h("Two more places to board")
    b.p(
        f"Move three platforms and add stops near Hindiyah and on the Dabun approach. This puts {num(chosen['people']-trial['people'])} more people within walking distance than the first village layout. It adds about a minute each to E1 and E2 and {money(chosen['installed']['optimised']-trial['installed']['optimised'])} at six-minute intervals.",
        10.6,
    )
    b.p(
        "Protect the village crossings and fund new walking paths at Raghliyah and Nahi al Bandar. Confirm the airport approaches and allow about 1.5 km of accessible path at Karbala and 173 m at Najaf. Keep station retail, entrances and rescue space separate.",
        11,
    )
    b.link(
        "Read the complete village and city plan", "cities/Iraq/Mid-Euphrates/README.md"
    )

    page("National vision", "Which opportunities merit a closer look?")
    b.p(
        "These are independent long-term possibilities. Keep separate accounts and negotiate local terms. Use the joint Central Euphrates plan or the three city bids. Never add them together.",
        10.7,
    )

    def status(n):
        a = account(n)
        if a["availability"]:
            return "Service payment"
        return f"{cash(n)['irr']:.1%}"

    ordered = [BAG, REGION] + [n for n in raw if n not in (BAG, REGION)]
    b.table(
        ["Concession", "Route km", "Build ($m)", "Equity ($m)", "Equity IRR"],
        [
            [
                name(n),
                f"{raw[n]['km']:.1f}",
                num(account(n)["installed"]),
                num(cash(n)["through_opening"]),
                status(n),
            ]
            for n in ordered
        ],
        [129, 70, 92, 96, 122],
        20,
        9.7,
    )
    b.p(
        "These full networks use 80% works debt with reduced initial payments on the commercial loan. Each bid uses the same production rates. Check quotes and test full repayments from opening before committing.",
        10.4,
    )
    link(
        "Read each proposed payment, independent return and downside", "independent.csv"
    )

    opening.decision(b)
    if b.n != 30 or b.y > 784:
        raise ValueError(("Brief pagination", b.n, b.y))
    b.c.save()


def partnership(b, review, weights, full):
    """Use the Stage 1 proposal for public land, production and staffing decisions."""
    from .handbook import train_diagram
    from .comparison import EXAMPLES

    a = review["pair"][0]
    land = review["cases"]["Order1"][review["preference"]]
    scope = review["alone"]["facilities"][0]
    plant = a["delivery"]["vehicle"]["works"]
    site = a["programme_bid"]
    power = a["delivery"]["supply"]
    b.page("Offer to the public authority", "What would Iraq grant and receive?")
    b.p(
        "Seek a 35-year concession with rent-free public sites for the term. Agree the parcels before ordering. Publish their public value, hear claims and compensate affected residents and traders. Return the railway and land in agreed condition.",
        11.2,
    )
    b.table(
        ["Stage 1 site search", "Provision to verify"],
        [
            [
                "Corridor, access and interchanges",
                f"{a['km']:.1f} km and {a['sites']} stations",
            ],
            [
                f"{land['depots']} depots and connections",
                f"{(land['depot_m2']+land['access_m2'])/1e4:.2f} ha at opening",
            ],
            [
                "Depot land including expansion",
                f"{(land['reserved_depot_m2']+land['reserved_access_m2'])/1e4:.2f} ha for {land['land_sets']} trains",
            ],
            [
                "Train works and separate proving strip",
                f"{land['factory_land_m2']/1e4:.1f} ha including reserve",
            ],
            [
                f"{site['yards']} construction yards",
                f"{site['land_m2']/1e4:.1f} ha during construction",
            ],
            ["Solar collection", f"{land['solar_area_ha']:.1f} ha of panel area"],
        ],
        [254, 255],
        23,
        10,
    )
    b.p(
        "Solar area may overlap station roofs, the factory or railway land. Survey shade, access and cleaning before assigning extra sites. Protect accessible entrances, utilities, evacuation routes and public streets before allocating retail space.",
        10.7,
    )
    b.h("How the parties would share risk")
    b.p(
        "Government would settle title and coordinate utility diversions. It could tender crossings or other public works separately. Value any contribution once and deduct the same scope from the company’s bill. No such contribution funds the return shown here.",
        10.7,
    )
    b.p(
        "The company takes construction, maintenance and agreed demand risks. Give the authority access to operating data, passenger complaints and maintenance records. Set fare limits and service standards. Value any guarantees and cap public exposure.",
        10.7,
    )
    b.call(
        "Agree handback inspections, remedies, termination and lender intervention before a bid. Keep fare decisions and safety oversight independent of any public shareholding."
    )
    b.link(
        "World Bank   /   Financing a public-private partnership",
        "https://ppp.worldbank.org/finance-structures-ppp",
    )

    b.page("Industry and skills", "What would Iraq make locally?")
    b.p(
        f"An Iraqi operator would commission a UK OpenSourceRail partner to coordinate design, training and purchasing. For Stage 1, test a {money(scope['contract'])} export contract with {money(scope['uk'])} of UK content and {money(scope['contract']-scope['uk'])} from Iraq and other suppliers.",
        11,
    )
    opening.origin_table(b, scope["contract"], weights)
    b.h("Build a national skill base in stages")
    b.p(
        f"Start with civil components and on-site assembly. Train crews to inspect welds, install systems and diagnose batteries. Make the {a['cars']} first-order cars in repeat batches. The next order would bring production to {num(review['pair'][1]['cars'])} cars if it closes.",
        10.7,
    )
    b.p(
        "Share the gauges, drawings, test results and repair specifications with other governorates. Require each new concession to pay for the capacity it uses. Give local suppliers a route to qualify parts and compete for overhaul work.",
        10.7,
    )
    b.call(
        f"Request an itemised factory offer. The estimate allows {money(plant['bill']['direct_m'])} for the works before the additional payroll and project allowances. Confirm foundations, installation, tools, test equipment and energy."
    )
    b.link(
        "Check the equipment, installation and credits",
        "cities/Iraq/Reserves/plant-order.csv",
    )

    b.page("Operating after 2030", "Run the train and the station shops")
    train_diagram(
        b,
        dict(power, max_face_kw=max(x["kw_per_face"] for x in power["lines"].values())),
    )
    b.p(
        f"Stage 1 would use stationary charging at {land['stations_charged']} sites. Solar and storage supply {power['solar_fraction']:.1%} of annual electricity in the model. Reserve emergency power and check summer cooling before ordering.",
        10.6,
    )
    b.h("Staff the service around the passenger")
    b.p(
        "Design driverless trains for protected track. Use gates and electronic supervision with one security officer on duty per station. Roster relief, passenger assistance, controllers, maintainers and mobile response separately. AI could prepare orders, payroll and defect reports. People approve safety decisions and recovery.",
        10.5,
    )
    b.h("Keep the trading margin and take the trading risk")
    b.p(
        "Test a railway-run shop with groceries, coffee and hot sandwiches at each stop. Use automated checkout and one shop worker on duty. Extend opening only where safe. Operate suitable businesses under viaducts, let some units and sell advertising rights. Count stocking, staff, waste, utilities and security before margins.",
        10.5,
    )
    b.call(
        f"Stage 1 relies on fares alone. The separate full Baghdad bid tests {money(full['station_net'])} a year from station trading and {money(full['street_net'])} from street units after costs. Confirm footfall, permissions and net margins before borrowing against them."
    )
    b.link("How Tokyo Metro organises station businesses", EXAMPLES[-1][-1])
    b.link("Check shop and rail staffing for each full bid", COMPANY + "staffing.csv")
