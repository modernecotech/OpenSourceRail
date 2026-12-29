"""Investment and operating pages for the feeder study and its shorter extracts."""

from collections import Counter
from . import basemap, feeders as f
from .book import Book, INK, GOLD, SEA, WHITE, MIST, money, num, price
from .feeder_publication import find, TRAVEL, OPENING_SECONDS
from .feeder_inputs import OPENINGS, DUTY, POLICY, TRIALS

COUNT = 8
TITLE = "Neighbourhood connections"
FILE = "OpenSourceRail_Iraq_Feeder_Review.pdf"
LINK = "cities/Iraq/Feeders/"
LABELS = {
    "Walk": "Walk only",
    "Single": "One per site",
    "Outer": "Suburbs first",
    "Pool": "Most trips",
    "Partner": "Operators",
}


def strategy(tables, label, roads=TRAVEL):
    return find(tables["networks"], network="Baghdad", roads=roads, scenario=label)


def overview(b, tables, policy, layouts, sources, key=None):
    b.page(TITLE, "A seat to the station", key, key is not None)
    u = policy["unit"]
    lead = find(tables["stages"], network="Order1", plan="Single", roads=TRAVEL)
    b.kpis(
        (
            str(lead["active_sites"]) + " / " + str(lead["sites"]),
            "Stage 1 sites with routes",
        ),
        ("+" + num(lead["new_paid"]), "Paid rail journeys / day"),
        (money(lead["contribution_m"]), "Mature gain / year"),
    )
    b.p(
        f"Contract a {DUTY['seats']}-seat minibus for ${DUTY['daily_usd']} per station per day. In the first Baghdad order, keep {money(lead['bus_cost_m'])} a year for the full network of stations, including those awaiting a safe route. Offer a single ticket, a sheltered transfer and a published connection time."
    )
    b.h("What one vehicle could earn")
    b.p(
        f"Over {DUTY['hours']} hours a bus makes {u['cycles']} return trips. That offers {u['seat_legs']} seats across both directions. From {u['legs']} daily boardings, allow for existing rail customers, two-ended journeys and collection losses. About {num(u['paid'])} extra paid train trips at {price(f.FARE)} over {f.DAYS} equivalent days leave ${num(u['mature_usd'])} after the bus bill.",
        11,
    )
    b.call(
        f"Cover the ${num(u['annual_usd'])} annual contract with {u['minimum']} new paid trips per day at maturity. Allow {u['minimum_opening']} on the same mature basis to cover the first year at reduced patronage. Check vehicle, fuel, relief staff and insurance in every quote."
    )
    b.h("Where should the buses go in full Baghdad?")
    b.table(
        ["Allocation", "Sites", "Duties", "Extra trips / day", "Net / year"],
        [
            [
                LABELS[s],
                x["active_sites"],
                x["duties"],
                num(x["new_paid"]),
                money(x["contribution_m"]),
            ]
            for s in ("Single", "Outer", "Pool", "Partner")
            for x in [strategy(tables, s)]
        ],
        [128, 69, 72, 135, 105],
        22,
    )
    outer = strategy(tables, "Outer")
    b.p(
        f"Give the {outer['priority_active']} viable stations at least {DUTY['priority_radius_km']} km from the centre first call on the fleet. All options use {money(outer['bus_cost_m'])} a year from the railway. Operators would need another {money(strategy(tables,'Partner')['outside_m'])} from other sources. Gains exclude changes to train service.",
        10.3,
    )
    b.link(
        "Open the offline route planner and inspect each allocation",
        LINK + "Iraq_Feeder_Planner.html",
    )


def fleet(b, tables, policy, layouts, sources):
    b.page("Baghdad   /   Full network", "Do the trains cover both directions?")
    v = policy["baghdad"]
    terms = v["commercial"]
    b.kpis(
        (num(v["paid"]), "Paid rail journeys / day"),
        (num(terms["active"]), "Trains in service"),
        (num(terms["fleet"] - terms["active"]), "Additional trainsets"),
    )
    b.p(
        f"Yes. The diagram follows each train over {v['hours']} hours. The rings have dedicated clockwise and anticlockwise fleets. On the other lines each train returns from the opposite end. Together they make {num(v['runs'])} one-way runs and ring circuits per day."
    )
    runs = tables["baghdad-runs"]

    def service(code):
        route = [x for x in runs if x["line"] == code]
        count = Counter(x["direction"] for x in route)
        active = len({x["train"] for x in route})
        band = find(
            tables["baghdad-loads"], line=code, timetable="Midpoint", period="morning"
        )
        group = {"orbital": "Ring", "through": "Trunk", "urban-gap": "Urban"}[
            band["role"]
        ]
        return [
            code + "    " + group,
            active,
            count["forward"],
            count["reverse"],
            f"{band['scheduled_tph']:g}",
            f"{min(x['recovery_s'] for x in route):.0f} s",
        ]

    b.table(
        ["Service", "Trains", "Out", "Back", "Per hour*", "Margin"],
        [service(k) for k in sorted(layouts["Baghdad"]["rail"])],
        [124, 66, 67, 64, 99, 89],
        22,
        10.4,
    )
    b.p(
        "*Departures per direction. Out and back are daily counts. Margin is the least time left after minimum turnaround. Validate platform occupation, crossings, depot moves and disruption recovery, especially on T03.",
        10.3,
    )
    b.h("Count the passenger once")
    b.p(
        f"The midpoint covers the whole city and suburbs. Allow for unpaid trips and transfers and it implies {num(v['boardings'])} boardings. Feeders are already included. At {f.DEMAND['walk_share']:.0%} walking uptake, even the suburbs-first plan reaches only {num(v['paid']-v['gap_paid'])} paid journeys. Surveys must explain the {num(v['gap_paid'])} gap.",
        11,
    )
    b.link(
        "Follow every scheduled run, its vehicle and turnaround",
        LINK + "baghdad-runs.csv",
    )


def street_example(b, tables, layouts, sources):
    b.page(TITLE + "   /   Baghdad", "A return trip on local streets")
    g = layouts["Baghdad"]
    site = max(
        (
            r
            for r in tables["stations"]
            if r["network"] == "Baghdad" and r["roads"] == TRAVEL and r["Outer_duties"]
        ),
        key=lambda r: r["outer_people"],
    )
    code = site["station"]
    s = g["sites"][code]
    r = s["paired"][site["spoke"] - 1]
    pts = r["path"] + r["return_path"] + [s["coordinates"]]
    x, y = zip(*pts)
    mid = ((min(x) + max(x)) / 2, (min(y) + max(y)) / 2)
    dx, dy = f.GRID
    scale = min(425 / ((max(x) - min(x)) * dx), 239 / ((max(y) - min(y)) * dy))

    def local(p):
        return (
            254.5 + scale * dx * (p[0] - mid[0]),
            151.5 - scale * dy * (p[1] - mid[1]),
        )

    def xy(p):
        u, v = local(p)
        return u + 43, 842 - b.y - v

    b.box(43, b.y, 509, 303, "#f5f1e8")
    c = b.c
    c.saveState()
    clip = c.beginPath()
    clip.rect(43, 842 - b.y - 303, 509, 303)
    c.clipPath(clip, stroke=0)
    c.setLineJoin(1)
    c.setLineCap(1)
    basemap.background(
        c, list(basemap.contexts("Baghdad", sources)), xy, 842 - b.y - 303
    )
    burnt = "#b64121"
    ops = []
    for line in g["rail"].values():
        ops.append(("path", list(map(local, line)), INK, 2, False))
    for points, col, width in [
        (r["path"], WHITE, 6.6),
        (r["path"], burnt, 5),
        (r["return_path"], SEA, 2),
    ]:
        ops.append(("path", list(map(local, points)), col, width, False))
    for p in r["pickups"]:
        ops.append(("point", *local(p), 2.9, burnt, WHITE))
    for p in r["return_pickups"]:
        ops.append(("point", *local(p), 1.6, SEA, SEA))
    ops.append(("point", *local(s["coordinates"]), 6, INK, GOLD))
    b.draw(ops)
    c.restoreState()
    b.box(43, b.y + 279, 92, 24, WHITE)
    b.box(53, b.y + 295, 500 * scale, 1.8, INK)
    b.txt(53, b.y + 290, "500 m", 8, INK, True)
    b.box(517, b.y + 6, 30, 20, WHITE)
    b.txt(526, b.y + 20, "N", 10, INK, True)
    b.box(43, b.y + 303, 509, 27, MIST)
    for i, (t, col) in enumerate(
        [(code, GOLD), ("Rail", INK), ("Outward", burnt), ("Inbound", SEA)]
    ):
        b.box(55 + i * 122, b.y + 315, 12, 4, col)
        b.txt(73 + i * 122, b.y + 320, t, 9.5, INK, True)
    b.y += 339
    b.p(
        "Proposed pickup points and rail lines. Streets and land uses © OpenStreetMap contributors, Natural Earth and Protomaps. Population estimates from WorldPop.",
        9.4,
    )
    b.h(f"Test the transfer at {code} before awarding a contract")
    b.p(
        f"The busiest candidate by catchment in the suburbs-first trial reaches {num(r['people'])} people beyond walking range. The bus travels {r['road_m']/1000:.2f} km out and {r['return_m']/1000:.2f} km back. Allow {r['scheduled_s']/60:.1f} minutes including stops and turns within a {DUTY['cycle_min']}-minute cycle.",
        11,
    )
    b.call(
        "Drive the circuit at peak time. Check turning space, legal movements, crossing access and wheelchair boarding at every stop. Keep a safe walking route between each bus bay and its platform."
    )
    b.link(
        "Inspect both paths, other streets and every station in the planner",
        LINK + "Iraq_Feeder_Planner.html",
    )


def loads(b, tables, policy):
    b.page(TITLE + "   /   Capacity", "When are the trains busiest?")
    v = policy["baghdad"]
    b.p(
        "Morning passengers head towards the centre. The evening peak runs outwards. Ring traffic stays stronger between the peaks. These are planning assumptions to test against counts on each section and in both directions."
    )
    bands = ("morning", "daytime", "evening", "quieter")
    palette = ("#18746b", "#5a8d83", "#1d5470", "#667e92")
    data = [x for x in tables["baghdad-loads"] if x["timetable"] == "Midpoint"]
    b.h("Share of the working load on the busiest section")
    for j, t in enumerate(bands):
        b.txt(110 + 111 * j, b.y + 12, t.title(), 9.5, INK, True)
    b.y += 22
    for k in sorted({x["line"] for x in data}):
        b.txt(43, b.y + 14, k, 10.8, INK, True)
        for j, t in enumerate(bands):
            use = find(data, line=k, period=t)["load_of_working_limit"]
            x = 110 + 111 * j
            b.box(x, b.y + 4, 62, 12, MIST)
            b.box(x, b.y + 4, 62 * use, 12, palette[j])
            b.txt(x + 94, b.y + 14, f"{use:.0%}", 9.5, INK, False, True)
        b.y += 28
    b.y += 7
    b.p(
        f"The average train carries {num(v['mean_on_board'])} people across all kilometres. Empty seats on a return trip cannot relieve a busy section on the way in. Run an origin and destination survey before changing train length or service.",
        10.8,
    )
    b.h("Buy enough trains to cover maintenance")
    b.table(
        ["Reserve", "In use", "Spare", "Order", "Storage track", "Depots"],
        [
            [
                f"{x['target']:.0%}",
                x["active"],
                x["spares"],
                x["fleet"],
                f"{x['storage_m']/1000:.1f} km",
                x["depots"],
            ]
            for x in tables["baghdad-fleet"]
        ],
        [97, 62, 63, 75, 132, 80],
        20,
    )
    b.p(
        "A larger spare pool gives controllers replacement trains. It leaves the scheduled capacity unchanged. Validate actual depot layouts, charging and staff access. The operating reserve review prices equipment and service margins separately.",
        10.3,
    )
    b.link(
        "Inspect all four time periods and the comparison timetable",
        LINK + "baghdad-loads.csv",
    )


def openings(b, tables):
    b.page(TITLE + "   /   First routes", "Can feeders support a cheaper fare?")

    def case(name, fare, plan):
        return find(
            tables["openings"],
            network=name,
            roads=TRAVEL,
            rail_fare=fare,
            headway=OPENING_SECONDS,
            plan=plan,
        )

    b.p(
        f"Compare two smaller starts with trains every {OPENING_SECONDS/60:g} minutes. Each carries one third of the original planning demand at this timetable before feeders. Cover measures annual cash available for debt service divided by payments due."
    )
    b.table(
        ["Railway", "Fare", "Paid / day", "Walk cover", "With buses", "Equity IRR"],
        [
            [
                label,
                price(fare),
                num(x["paid_total"]),
                f"{case(name,fare,'Walk')['cover']:.3f}x",
                f"{x['cover']:.3f}x",
                f"{x['irr']:.2%}",
            ]
            for name, label in zip(OPENINGS, ("M09", "M09 + T03"), strict=True)
            for fare in TRIALS["opening_fares"]
            for x in [case(name, fare, "Single")]
        ],
        [103, 60, 85, 91, 90, 80],
        24,
        10,
    )
    x = case("Together", f.FARE, "Single")
    b.call(
        f"With both lines, {x['active_sites']} routes add {num(x['new_paid'])} paid trips a day. At {price(f.FARE)}, the railway still needs {num(x['minimum']-x['paid_total'])} more to reach {f.P['coverage']:.2f}x cover at this service and borrowing. Keep the cheaper fare conditional."
    )
    b.h("Why the earlier result changed")
    b.p(
        "The original road search measured potential in one direction. The current cost includes higher wages, extra factory capacity and reserve equipment. Each return route must fit the cycle. Loan cover is lower even when the service brings in new passengers.",
        11,
    )
    b.table(
        ["Risk at the two-line opening", "New trips", "Annual margin", "Cover"],
        [
            [
                label,
                num(r["new_paid"]),
                money(r["contribution_m"]),
                f"{r['cover']:.3f}x",
            ]
            for key, label in [
                ("Slow", "One hour per circuit"),
                ("Expensive", "$150 per vehicle day"),
                ("Combined", "Both together"),
                ("Diversion", "Only 60% additional"),
            ]
            for r in [
                find(
                    tables["stress"],
                    network="Together",
                    roads=TRAVEL,
                    rail_fare=f.FARE,
                    test=key,
                )
            ]
        ],
        [201, 87, 123, 98],
        20,
        10.2,
    )
    b.link(
        "Check the fare, frequency and borrowing sensitivities", LINK + "openings.csv"
    )


def independent(b, tables):
    b.page(TITLE + "   /   Separate concessions", "What changes for each railway?")
    b.p(
        f"Test one vehicle per station, with suburban priority in Baghdad. Each case allows the full station budget. The last column shows mature rail receipts at {price(f.FARE)} less feeder costs alone. All amounts are in millions of US dollars per year.",
        11,
    )
    b.table(
        ["Proposal", "Sites", "Served", "Bus budget", "New / day", "Margin"],
        [
            [
                x["network"],
                x["stations"],
                x["active"],
                f"{x['operator_budget_m']:.2f}",
                num(x["trial_added"]),
                f"{x['trial_contribution_m']:.2f}",
            ]
            for x in tables["concessions"]
        ],
        [123, 58, 65, 94, 87, 82],
        20,
        10.2,
    )
    b.p(
        "The Central Euphrates alternative serves Hillah, Najaf, Karbala and the intervening communities as a single railway. Its catchments overlap the three city bids. Each proposal stands alone.",
        10.6,
    )
    b.p(
        "These margins exclude additional rail capacity, renewal, financing and changes in shop trading. The main commercial proposals pay for feeder contracts and count linked journeys once. Never add this table to their revenue.",
        10.4,
    )
    b.link(
        "Check station budgets against each company's operating costs",
        LINK + "concessions.csv",
    )


def evidence(b, tables, policy):
    b.page(TITLE + "   /   Site checks", "How many routes survive the return trip?")
    c = policy["counts"]
    b.kpis(
        (num(c["Initial"]["all"]), "Initial candidates"),
        (num(c["Return"]["all"]), "Return alternatives"),
        (num(c["Return"]["full"]), "In 19 full networks"),
    )
    b.p(
        "The total includes alternative openings and orders over the same streets. The two searches can pick different streets and turning points. Both start outside the walking catchment and award each population cell once per layout."
    )
    b.h("Count a road only after checking the way back")
    b.p(
        f"Of {num(c['choices'])} first choices in the original search, {num(c['warnings'])} need follow-up. Slower traffic or longer stops make the timetable harder. The return search follows street directions, checks the turnaround and looks for dwell time on both legs. A map cannot establish local access."
    )
    b.table(
        ["What to measure", "Condition for a contract"],
        [
            ["Peak round trip", "Fit driving, boarding, accessible loading and turns"],
            ["New fare receipts", "Reconcile cash and tickets by linked journey"],
            [
                "Street and platform",
                "Safe bays, crossings, lighting and step-free access",
            ],
            [
                "Vehicle availability",
                "Price relief drivers, fuel, breakdown and spare cover",
            ],
            ["Lost passengers", "Count queue spill and missed train connections"],
        ],
        [170, 339],
        26,
        10.5,
    )
    b.h("Offer a single journey")
    b.p(
        f"Map pickups near homes within {POLICY['street']['walk_pickup_m']} m of a stop. Check a continuous accessible path. Include clinics, offices, schools and colleges in the trial. Coordinate bus departures with the last train. Publish missed-connection and refund rules.",
        11,
    )
    b.link(
        "Download both sets of GIS routes, annual ledgers and model sources",
        LINK + "Iraq_Feeder_Model.zip",
    )
    b.link(
        "Open the field checks and crossing issues for each route",
        LINK + "stations.csv",
    )


def transfer(b, tables):
    b.page(TITLE + "   /   Operator pilot", "A trial the company can measure")
    b.h("Recruit local operators before buying vehicles")
    b.p(
        "Offer existing operators a daily rate for a guaranteed station service. Invite schools, employers and hospitals to offer contracted peaks. Test demand-responsive trips in quieter suburbs. An operating partner must identify who pays any remaining cost."
    )
    b.h("What if a passenger misses the bus?")
    b.p(
        "At the two-line opening, a single ticket and reliable service provide the comparison. Test a missed connection on 15% of transfers, then a separate ticket and a five-minute transfer penalty. Finally, test a timed connection.",
        11,
    )
    b.table(
        ["Transfer", "Wait for bus", "Feeder trips kept", "Added paid trips"],
        [
            [
                label,
                f"{x['to_bus_min']:.1f} min",
                f"{x['retention']:.1%}",
                num(x["new_paid"]),
            ]
            for label in ("Integrated", "Missed", "Separate", "Timed")
            for x in [
                find(
                    tables["connections"],
                    network="Together",
                    roads=TRAVEL,
                    rail_fare=f.FARE,
                    test=label,
                )
            ]
        ],
        [116, 113, 145, 135],
        24,
        10.5,
    )
    b.p(
        "These are behaviour tests. The model credits no extra demand above the reliable service. Measure actual responses using voluntary passenger interviews and anonymous transfer counts.",
        10.6,
    )
    b.call(
        "Start with a small group of paid trials. Compare matched days and stations. Expand where additional receipts cover bus costs and the busiest train can still accept the extra passengers."
    )
    b.h("What the railway must provide")
    b.p(
        "Give dispatchers a common timetable, an accessible stop list, live connection status and a fallback for cash users. Audit trips, missed stops, maintenance, complaints and safety incidents before renewal.",
        10.7,
    )
    b.link("Review the source, limits and open surveys", LINK + "README.md")


def pages(b, tables, policy, layouts, sources, key="chapter0"):
    start = b.n
    overview(b, tables, policy, layouts, sources, key)
    street_example(b, tables, layouts, sources)
    fleet(b, tables, policy, layouts, sources)
    loads(b, tables, policy)
    openings(b, tables)
    independent(b, tables)
    evidence(b, tables, policy)
    transfer(b, tables)
    if b.n - start != COUNT or b.y > 784:
        raise ValueError(("Feeder pages", b.n - start, b.y))


def render(folder, tables, policy, layouts, sources):
    b = Book(folder / FILE, TITLE)
    pages(b, tables, policy, layouts, sources)
    b.c.save()
