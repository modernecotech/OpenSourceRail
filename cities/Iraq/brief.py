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
    m = first["candidate"]["First"]
    from .stage_chapter import chapter

    lead = stages["full"]["terms"]
    s1, s2 = stages["full"]["facilities"]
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
        "Found a private railway company in Iraq. Build the trains locally and finance Baghdad in two stages.",
        14,
    )
    image(b, files, BASE + "hero-elevated-station.webp", 238)
    b.p("OpenSourceRail station concept. Illustrative design for discussion.", 9.5)
    b.kpis(
        (money(s1["anchor"]), "Lead subscription"),
        (f"{s1['km']:.1f} km", "First three routes"),
        (money(s2["anchor"]), "New equity at month 12"),
    )
    b.h("What the founding investor could earn")
    b.p(
        f"With both orders and equal share prices, the first investor could earn {lead['lead_irr']:.1%} annually. The company would also need {money(lead['additional'])} in other equity commitments. Pages 3-12 show when cash is due and how much each lender could supply.",
        11.2,
    )
    b.call(
        "Nominal pre-tax estimates at optimistic fixed prices. Survey M09 and T03 first. No land, tariff, credit or investment has been agreed."
    )
    b.link(
        "Technical and financial reference for each independent concession",
        COMPANY + "Investment-plan.pdf",
    )

    page("The company", "Who would own and run it?")
    b.p(
        "Invite one qualified Iraqi lead investor or a consortium with the capital and experience to develop a public railway. Give the founders a limited written mandate. Elect a board, name its independent directors and agree voting, dilution and exit rights.",
        11.2,
    )
    b.h("One national operator with local accountability")
    b.p(
        "The Iraqi company would hire and train staff, set common standards and develop the industrial base. A project company for each awarded concession would keep its own bank accounts, debt, performance obligations and audit. Register it when legal authority and procurement rules are clear.",
        10.9,
    )
    b.p(
        "A proposed UK OpenSourceRail partner would maintain the design and coordinate supply and training. Tender contracts separately from equity. Disclose related parties, compare outside offers and require conflicted directors to step aside.",
        10.9,
    )
    b.table(
        ["Proposed use of founding capital", "Limit in US dollars"],
        [[k, "$" + num(v * 1e6)] for k, v in REQUEST["development"].items()],
        [358, 151],
        22,
    )
    b.call(
        "Release up to $150,000 initially for legal work and governance. Tie further spending to evidence and invoices. Avoid paying twice for studies. The entire founding budget is at risk."
    )
    b.link(
        "Read the proposed 90-day work programme and tests",
        opening.FOLDER + "README.md",
    )

    chapter(b, stages, files)
    opening.shortlist(b, first)
    opening.route(b, first, view, files)
    opening.demand(b, first)
    opening.service(b, first)
    opening.budget(b, first)
    opening.financing(b, first)
    opening.profit(b, first)
    opening.risks(b, first)
    opening.fares(b, first)
    opening.social(b, m)
    opening.authority(b, m)
    opening.production(b, m, weights)
    opening.shops(b, first, files)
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
        f"Move three platforms and add stops near Hindiyah and on the Dabun approach. This puts {num(chosen['people']-trial['people'])} more people within walking distance than the first village layout. It adds about a minute each to E1 and E2 and {money(chosen['installed']['base']-trial['installed']['base'])} at six-minute intervals.",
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
        return "Lower bid" if a["capital_weight"] < 1 else "Central prices"

    ordered = [BAG, REGION] + [n for n in raw if n not in (BAG, REGION)]
    b.table(
        ["Concession", "Route km", "Build ($m)", "Equity ($m)", "Condition"],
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
        "These full networks use 80% works debt with reduced initial payments on the commercial loan. A lower bid needs confirmed savings against the central estimate. Check repayment from day one before committing to any network.",
        10.4,
    )
    link(
        "Read each proposed payment, independent return and downside", "independent.csv"
    )

    opening.decision(b)
    if b.n != 30 or b.y > 784:
        raise ValueError(("Brief pagination", b.n, b.y))
    b.c.save()
