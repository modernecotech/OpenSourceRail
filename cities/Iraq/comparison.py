"""Operator examples are context only. Every cash comparison uses local scenarios."""

from .book import money, SEA, INK, MIST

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


def comparison(b, results, offers):
    a = results["Baghdad", "independent"]
    expanded = results["Baghdad", "matched more staff"]

    def value(key):
        return offers["Baghdad", key, "buyer"]["npv"]

    b.page("The operating proposal", "What Iraq can learn from other metros")
    b.p(
        "Run trains, local workshops and station shops as one business. Staff the places where passengers need help. Give each concession its own accounts and require independent review of safety and service.",
        11.4,
    )
    for i, (city, label, body, url) in enumerate(EXAMPLES, 1):
        b.box(43, b.y, 509, 22, MIST)
        b.txt(53, b.y + 15, f"0{i}    {city}", 11.5, INK, True)
        b.txt(540, b.y + 15, label, 10.5, SEA, True, True)
        b.y += 26
        b.p(body, 10.5)
        b.link(f"Read the operator’s account    /    {city}", url)
    b.h("What automation could mean for full Baghdad")
    b.p(
        f"Test {a['active_trains']} driverless trains in service, {a['controller_posts']} controllers per shift, mobile response teams, one officer per station and {a['admin_fte']} office roles. Allow {money(a['automation_capex'])} for automation. No driver wage is deducted from the original train price.",
        10.5,
    )
    b.p(
        f"Extending shop cover and doubling security and office staffing adds {money(expanded['opex']-a['opex'])} a year. Running shops changes equity value at 12% by {money(value('independent')-value('matched leases'))} against leasing. Check sales, passenger assistance and incident response in service trials.",
        10.5,
    )
    b.link(
        "Check staffing and coverage for each concession",
        "cities/Iraq/Iraqi-Railway-Company/staffing.csv",
    )
