"""Operator examples are context only. Every cash comparison uses local scenarios."""

from .book import money, SEA, INK, MIST
from .visuals import bar_rows
from .dossiers import network

EXAMPLES = [
    (
        "London Underground",
        "Train staffing",
        "TfL describes one operator per passenger train. In Iraq, unattended operation would let the company put a spare train into service without finding a driver. Track capacity, power and control room cover would still limit extra departures.",
        "https://tfl.gov.uk/cdn/static/cms/documents/london-underground-safety-certificate-and-safety-authorisation.pdf#page=87",
    ),
    (
        "Sydney Metro",
        "Reliability and assistance",
        "Sydney already runs automated trains with controllers and passenger help points. Its published on-time requirement is 98%. Ask Iraqi bidders to specify how they count delays and cancellations and to demonstrate recovery after a failure.",
        "https://www.sydneymetro.info/metro-trains",
    ),
    (
        "Dubai Metro",
        "Commercial rights",
        "Dubai’s RTA offered 40 retail outlets and five kiosks for lease on Route 2020. The Iraqi company would run its own station shops and rent out part of the space under the tracks. It keeps the trading margin and bears the risk of unsold stock.",
        "https://www.rta.ae/wps/portal/rta/ae/home/news-and-media/all-news/NewsDetails/commercial-spaces-for-lease-at-the-metro-stations-of-route-2020",
    ),
    (
        "Tokyo Metro",
        "Station retail",
        "Tokyo Metro group companies already operate station stores. The Iraqi proposal pairs a shop at every station with neighbourhood outlets, automated checkout and shared stock ordering. Trial both busy and quiet locations before expanding.",
        "https://www.tokyometro.jp/lang_en/corporate/profile/group/index.html",
    ),
]


def comparison(b, rows, results, offers, files):
    name = "Diwaniyah"
    row = next(r for r in rows if r["name"] == name)
    active = sum(line["active"] for line in network(row, None, files)[0])
    a = results[name, "independent"]
    high = results[name, "matched more staff"]
    old = results[name, "matched previous"]

    def terms(key):
        return offers[name, key, "buyer"]

    b.page("The operating proposal", "Where Iraq could improve on current metros")
    b.p(
        "Design the railway, its shops and its office together before construction. A passenger could get help at a gate and buy dinner after the counter closes. The operator could add a train without waiting for a driver and earn a margin on that meal."
    )
    for i, (city, label, body, url) in enumerate(EXAMPLES, 1):
        b.box(43, b.y, 509, 25, MIST)
        b.txt(53, b.y + 17, f"0{i}    {city}", 12, INK, True)
        b.txt(540, b.y + 17, label, 11, SEA, True, True)
        b.y += 30
        b.p(body, 11)
        b.link(f"Read the operator’s account    /    {city}", url)
    b.call(
        "These examples show what other operators already do. The next page tests the Iraqi proposal against local alternatives at the same fare and service level. International costs and reliability have yet to be matched on equal terms."
    )

    b.page("Diwaniyah   /   Investment case", "Where automation earns its keep")
    b.kpis(
        (str(active), "Active trains in the plan"),
        (str(a["driver_posts"]), "Onboard drivers"),
        (str(a["admin_fte"]), "Office roles"),
    )
    b.p(
        f"Applying London’s one-operator pattern, the five lines would need {active} simultaneous driving posts at full deployment. The proposed railway uses {a['controller_posts']} controllers per shift and mobile response teams. The earlier budget had no separate driver payroll, so the model credits no driver savings.",
        11,
    )
    b.h("Annual operating budget for the same timetable")
    bar_rows(
        b,
        [
            ("Proposed staffing", a["opex"]),
            ("Extra staff", high["opex"]),
            ("Earlier budget", old["opex"]),
        ],
        lambda x: f"${x:.2f}m",
        23,
    )
    b.p(
        f"One officer covers each station with electronic gates and help points. Shops have one attendant for eight hours, then vending. AI handles routine paperwork for human review. Doubling security and office staff and extending shop cover to 18 hours costs ${high['opex']-a['opex']:.2f}m more a year.",
        11,
    )
    b.table(
        ["Investment choice", "Equity paid", "Annual IRR", "Value at 12%"],
        [
            [label, money(e["total_equity_calls"]), f"{e['irr']:.2%}", money(e["npv"])]
            for label, k in [
                ("Proposed staffing", "independent"),
                ("Extra staff", "matched more staff"),
                ("Earlier budget", "matched previous"),
                ("Lease all shops", "matched leases"),
                ("Half the orders", "matched half orders"),
            ]
            for e in [terms(k)]
        ],
        [194, 103, 100, 112],
        21,
    )
    b.p(
        f"Against the earlier budget, annual costs fall by ${(old['opex']-a['opex'])*1000:,.0f},000, but systems add {money(a['automation_capex'])} up front. Running shops adds {money(terms('independent')['npv']-terms('matched leases')['npv'])} in investor value over leasing. That advantage disappears at half the orders.",
        11,
    )
    b.call(
        "Before award, measure passenger waiting times, accessible assistance, alarm response and cash earned per shop. Require a safe fallback for power or communications failures. Retain extra staff wherever the trial falls short."
    )
    b.link(
        "Compare staffing and annual costs by concession",
        "cities/Iraq/Iraqi-Railway-Company/staffing.csv",
    )
