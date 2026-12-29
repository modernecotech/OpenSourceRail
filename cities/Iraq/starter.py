"""Survey locations, public value and the origin enquiry for the complete routes."""

from math import ceil
from .book import money, num
from .basemap import contexts
from .visuals import bar_rows
from .first_cash import O, OPEN, station_rows

BENEFITS = OPEN["benefits"]
FOLDER = "cities/Iraq/First-lines/"
TRIAL = "Eastern Baghdad   /   Survey sites"


def shortlist(b, first):
    v = first["candidate"]
    m = v["First"]
    b.page("The choice of corridor", "Where should the survey begin?")
    b.p(
        f"Of {num(first['windows'])} sections in 18 cities, {num(first['eligible'])} reach at least four types of destination. M09 reaches the most residents within 800 m on foot among those sections. Use this result to choose where to count trips. It says nothing about where a railway could turn back or stable trains."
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
    b.h("What the survey should test")
    b.p(
        "Crowded streets may carry little traffic along the line. Walk the paths and count trips in both directions. Keep Hillah in the comparison if simpler land access, a cheaper service or strong evidence from commuters changes its prospects.",
        11,
    )
    b.call(
        "These figures describe access. They cannot establish passenger demand, the price people will pay or permission to build."
    )
    b.link("Compare the strongest section in each city", FOLDER + "shortlist.csv")
    b.link("Inspect all sections and mapped destinations", FOLDER + "windows.csv")


def route(b, first, view, files, net):
    v = first["candidate"]
    p = v["Together"]
    transfer = view["geography"]["cases"]["extended"]["net"]["transfers"][0]["id"]
    b.page(TRIAL, "Where passengers could change trains")
    b.p(
        f"Start fieldwork on two busy sections of M09 and T03. The map shows part of the three-line railway on page 4. Walk both sides of the road with residents, from Hayy Sabah Nisan towards Ur.",
        11.2,
    )
    b.map(view, list(contexts("Baghdad", files)))
    b.p(
        "Survey sections only. Streets © OpenStreetMap contributors, Natural Earth and Protomaps.",
        9.5,
    )
    b.h("Match each survey stop to its line")
    survey = view["geography"]["cases"]["extended"]["net"]
    rows = []
    for code in ("M09", "T03"):
        short = survey["lines"][code]["station_ids"]
        full = net["lines"][code]["station_ids"]
        calls = [full.index(x) + 1 for x in short]
        rows.append(
            [
                code,
                str(short.index(transfer) + 1),
                str(full.index(transfer) + 1),
                f"{calls[0]} to {calls[-1]}",
            ]
        )
    b.table(
        ["Line", "Survey stop", "Full line stop", "Section on full line"],
        rows,
        [98, 121, 122, 168],
        21.5,
        10.3,
    )
    b.p(
        "The map stops at the survey boundary. Trains would continue along the lines on page 4. Neither end of the sample provides a depot site. Check safe crossings and an accessible transfer inside the gates.",
        11.1,
    )
    b.p(
        f"These sections reach {num(p['access']['short_walk'])} residents on foot within 800 m. That group is already part of the larger catchment. Confirm the schools, clinics, shops and bus connections people actually use.",
        10.75,
    )
    b.link("Street survey map with local stop numbers", FOLDER + "network.svg")


def social(b, stage):
    from .raises import DAYS

    chosen = stage["preference"]
    railway = stage["cases"]["Order1"][chosen]
    service = max(
        (
            v
            for v in stage["tables"]["lines"]
            if v["configuration"] == chosen and v["network"] == "Order1"
        ),
        key=lambda v: v["initial_peak"],
    )
    peak = service["initial_peak"]
    headway = stage["pair"][0]["interval"]
    places = service["initial_usable"] / service["tph"]
    annual = railway["paid"] * DAYS
    label = service["line"] + " on Stage 1"
    b.page("Public value", "What else could move this many people?")
    b.p(
        "Ask an independent team to price better buses, dedicated lanes, a protected surface railway where streets allow it and a viaduct. Compare the same trips, accessibility and operating hours, including time to walk and change.",
        11,
    )
    b.h("A first check on bus service")
    load = OPEN["trials"]["bus_average_load"]
    b.table(
        ["Illustrative service", "Usable places", "Vehicles / h", "Seconds apart"],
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
                label,
                num(places),
                str(int(3600 / headway)),
                str(headway),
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
            [str(minutes), num(minutes * annual / 60)]
            for minutes in BENEFITS["minutes_saved"]
        ],
        [228, 281],
        23,
    )
    b.p(
        f"Stage 1 assumes {num(railway['paid'])} paying trips on {DAYS} equivalent days. "
        + "Interview passengers who shift from cars, taxis and buses. Measure vehicle occupancy, fuel, grid energy, crashes and air quality. Include disruption, displacement, lost trading time and extra walking.",
        10.7,
    )
    b.call(
        "Compare public delivery with a concession over 35 years. Price land, subsidies and guarantees, including their downside. Keep social gains outside cash available for debt."
    )
    b.link(
        "World Bank   /   Urban Rail Development Handbook",
        "https://ppp.worldbank.org/library/urban-rail-development-handbook",
    )


def origin_table(b, contract, weights):
    b.table(
        ["Proposed package", "Origin", "Share", "Budget"],
        [
            [k, origin, f"{v}%", money(contract * v / 100)]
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
        "Both survey sections are elevated. Their endpoints mark the limits of the street survey. They cannot operate independently. Check depot access and ground-level crossings on the complete railway."
    )
    b.link("Review each mapped feature by route distance", FOLDER + "site-checks.csv")


def research(b):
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
        "Report paid journeys, the busiest section in each direction and measured time savings. Repeat the count on M15 before estimating demand for all three lines. Treat the two short sections as a sample."
    )
    b.link(
        "Check passenger assumptions against available seats",
        "cities/Iraq/Baghdad-stages/lines.csv",
    )
