"""Explanatory graphics using the same accounts and route files as the book."""

from io import BytesIO
from functools import lru_cache
from itertools import accumulate
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from cairosvg import svg2png
from .book import INK, SEA, SLATE, GOLD, WHITE, MIST, money, price, num
from .inputs import ROOT, IQ
from .finance import P, fare
from .capital import SEED

RUST = "#ae462a"
BLUE = "#335d97"
GRID = "#d3e0e4"
BASE = "docs/images/v06/v06-"
ASSET = "docs/assets/assembly-animations/"
BAG = "cities/Baghdad/"


@lru_cache(maxsize=1)
def raster(source):
    return svg2png(bytestring=source, output_width=1800, background_color="white")


def image(b, files, path, h):
    path = ROOT / path
    files.add(path)
    art = path
    if path.suffix == ".svg":
        # CairoSVG cannot infer a height from CSS "auto". Retain the explicit viewBox.
        source = path.read_bytes().replace(b'style="max-width:100%;height:auto"', b"")
        art = ImageReader(BytesIO(raster(source)))
    b.image(art, h)


def bar_rows(b, items, fmt=money, step=29):
    maximum = max(v for label, v in items)
    for i, (label, v) in enumerate(items):
        b.txt(43, b.y + 14, label, 10.5, INK, True, width=187)
        b.box(236, b.y + 3, 219, 12, MIST)
        b.box(236, b.y + 3, 219 * v / maximum, 12, (SEA, BLUE, RUST, SLATE)[i % 4])
        b.txt(552, b.y + 14, fmt(v), 10.5, INK, True, True, width=92)
        b.y += step
    b.y += 9


def split(b, parts):
    x = 43
    total = sum(v for _, v in parts)
    for i, (label, v) in enumerate(parts):
        w = 509 * v / total
        color = (SEA, BLUE, RUST, SLATE)[i]
        b.box(x, b.y, w, 18, color)
        if w > 37:
            b.txt(x + 6, b.y + 13, f"{v/total:.0%}", 10, WHITE, True)
        x += w
        u = 43 + i * 509 / len(parts)
        b.box(u, b.y + 28, 8, 8, color)
        b.txt(u + 13, b.y + 36, label, 10, INK, True, width=509 / len(parts) - 17)
    b.y += 54


def curve(b, series, height=170):
    """Cumulative dollar cash lines from formation to handback."""
    y = b.y + 29
    left = 105
    w = 438
    hi = max(max(v) for _, v in series)
    lo = min(min(v) for _, v in series)
    span = hi - lo

    def xy(t, v):
        return left + w * t / P["years"], y + height * (hi - v) / span

    for val in (lo, 0, hi):
        _, z = xy(0, val)
        b.box(left, z, w, 0.7, SLATE if val == 0 else GRID)
        b.txt(left - 6, z + 3, f"{val:,.0f}", 9, SLATE, True, True)
    for t in (0, 5, 10, 15, 20, 25, 30, 35):
        x, _ = xy(t, 0)
        b.txt(x + 4, y + height + 16, str(t), 9, SLATE, False, True)
    for i, (name, values) in enumerate(series):
        color = [SEA, RUST, BLUE][i]
        b.box(44 + i * 169, b.y + 2, 13, 3, color)
        b.txt(61 + i * 169, b.y + 7, name, 9.5, color, True, width=149)
        b.c.setStrokeColor(HexColor(color))
        b.c.setLineWidth(2)
        path = b.c.beginPath()
        for t, v in enumerate(values):
            x, z = xy(t, v)
            (path.lineTo if t else path.moveTo)(x, 842 - z)
        b.c.drawPath(path)
        b.c.setFillColor(HexColor(color))
        b.c.circle(x, 842 - z, 3, stroke=0, fill=1)
    b.y += height + 62


def steps(b, pairs):
    for j, (heading, caption) in enumerate(pairs):
        x = 43 + 130 * j
        b.box(x, b.y, 119, 62, INK if j % 2 == 0 else SEA)
        b.txt(x + 8, b.y + 21, heading, 11, WHITE, True, width=103)
        b.txt(x + 8, b.y + 43, caption, 9, WHITE, width=104)
        if j != 3:
            b.box(x + 119, b.y + 30, 11, 2, GOLD)
    b.y += 78


def passenger(b, files, rate):
    b.page("A passenger’s journey", "One ticket, even when you change trains")
    b.p(
        "Imagine five stops of 1 km each in Diwaniyah, changing trains at the third stop. You pay once when you enter. Changing trains does not add another entry charge."
    )
    image(b, files, BASE + "cabin.webp", 245)
    b.p(
        "Inside the proposed 276-place train. The illustration shows the level aisle and space for mobility aids. Baghdad uses a different layout.",
        10,
    )
    y = b.y
    for j in range(6):
        x = 62 + j * 92
        if j < 5:
            b.box(x, y + 17, 92, 5, SEA if j < 3 else BLUE)
            b.txt(x + 33, y + 9, price(P["stop"] + rate), 10, INK, True)
        b.c.setFillColor(HexColor(INK))
        b.c.circle(x, 842 - y - 19, 6 if j != 3 else 9, fill=1, stroke=0)
    for x, t in [(44, "Board"), (306, "Change trains"), (493, "Arrive")]:
        b.txt(x, y + 45, t, 10, INK, True)
    b.y += 66
    b.kpis(
        (price(P["entry"]), "Entry charge"),
        (price(5 * (P["stop"] + rate)), "Five stops and 5 km"),
        (price(fare(5) + 5 * rate), "Total one way"),
    )
    b.h("How much would a regular passenger pay?")
    b.p(
        f"The fare adds {price(rate)} per km to $1 plus $0.20 per stop. At two trips a day for 22 workdays, this journey costs {price(44*(fare(5)+5*rate))} per month before any bus or taxi to the station. Ask local families what they pay today and how long each trip takes. Include the walk, the wait and the change of trains."
    )


def funding_guide(b, results, offers):
    a = results["Diwaniyah", "independent"]

    def get(label):
        return offers["Diwaniyah", label, "buyer"]

    e = get("independent")
    b.page("Investor guide", "Which money earns the return?")
    b.p(
        "Suppose a railway costs $1 billion. Banks lend $800 million and shareholders put in $200 million. If $30 million remains after operating costs, renewals and both loan payments, that year’s cash yield is 15% on the $200 million invested."
    )
    split(b, [("Shareholders   $200m", 200), ("Banks   $800m", 800)])
    b.p(
        "That example assumes no extra cash calls. The Diwaniyah proposal below also counts every dollar investors pay for development, loan fees and reserves. Bank advances are repaid with interest. They never count as shareholder income."
    )
    b.h("Diwaniyah   /   What investors would pay")
    b.table(
        ["Cash contributed", "US$ millions"],
        [
            [k, money(e[v])]
            for k, v in [
                ("Construction after borrowing", "construction_cash"),
                ("Company formation and first bid", "formation"),
                ("Loan fees", "loan_fee"),
                ("Operating cash", "working"),
                ("Debt payment reserve", "debt_reserve"),
                ("Cash needed by opening", "through_opening"),
                ("Additional payments after opening", "later_calls"),
                ("Total investor contributions", "total_equity_calls"),
            ]
        ],
        [354, 155],
        23,
    )
    b.call(
        f"At the proposed fare, a year of settled demand during peak debt payments leaves {money(e['annual_cash_yield']*e['total_equity_calls'])}. That is {e['annual_cash_yield']:.1%} of investor contributions. The annualised return over the full 35 years is {e['irr']:.2%}."
    )
    b.page("Diwaniyah   /   Money back", "When could investors recover their cash?")
    b.p(
        "The chart adds up investor payments and distributions from formation to handback. A line crosses zero when the cash returned equals the cash paid in. Negative values show what investors still have at risk."
    )
    b.h("Cumulative investor cash   /   US$ millions")
    curve(
        b,
        [
            (label, list(accumulate(get(k)["flows"])))
            for label, k in [
                ("Proposed terms", "independent"),
                ("Lower demand", "matched lower"),
                ("One loan", "matched buyer"),
            ]
        ],
        186,
    )
    b.p(
        "The horizontal axis counts years from the concession award. The final payment includes any unused reserves. No value is assigned to selling the land or railway.",
        10,
    )
    b.h("What the shareholder receives")
    b.p(
        f"Under the proposed terms, investors recover their cash in year {e['payback_year']}. Over the full term they contribute {money(e['total_equity_calls'])} and receive {money(e['positive_cash'])} before tax. That is {e['moic']:.2f} times their contributions, including repayment of the money invested."
    )
    b.call(
        "IRR is the annual rate that balances the value of all dated investor payments and receipts. NPV shows how much value remains in today’s dollars after allowing for a 12% annual return."
    )
    b.page("Diwaniyah   /   Risk", "What happens when fewer people travel?")
    b.p(
        "Fares change how many people choose rail. We reduce passenger numbers as the ticket price rises. We also test a lower starting level of demand and repeat the calculation with a stronger response to price."
    )
    b.h("Cash available for each $1 due to both banks")
    bar_rows(
        b,
        [
            (label, get(k)["min_dscr"])
            for label, k in [
                ("Proposed terms", "independent"),
                ("Half of planned trips", "matched lower"),
                ("Stronger fare response", "matched response"),
                ("No commercial income", "matched no rent"),
            ]
        ],
        price,
        35,
    )
    b.p(
        "We require at least $1.30 after operating costs and renewal deposits for every $1 due on both loans. A result below $1 means the company needs cash from another source to pay the banks."
    )
    low = get("matched lower")
    b.h("The cost of a shortfall")
    b.p(
        f"At half the original trips, before allowing for higher fares, investors would need {money(low['later_calls'])} more after opening. The value above the 12% target changes from {money(e['npv'])} to {money(low['npv'])}. The loan payments stay fixed."
    )
    b.call(
        "Test the timetable and fares with local passengers. Ask tenants for written offers and both lenders for repayment schedules before committing capital."
    )


def context(b, n, d, files):
    b.page(
        n,
        (
            "Where would the railway go?"
            if n != "Mid-Euphrates"
            else "How the two regional lines would connect"
        ),
    )
    if n == "Mid-Euphrates":
        b.p(
            "Both lines meet in Karbala and Najaf. Passengers from Hillah could change at either hub for an airport train. The diagram shows the order of stops and the distance between them."
        )
        for route in d["routes"]:
            b.h("Airport service" if route["line"] == "air" else "Towns service")
            y = b.y
            for i, stop in enumerate(route["stops"]):
                b.box(52, y + i * 36, 8, 8, SEA)
                b.txt(72, y + i * 36 + 8, stop, 11, INK, True)
                if i < len(route["legs_km"]):
                    b.box(55, y + i * 36 + 8, 2, 28, SEA)
                    b.txt(
                        72, y + i * 36 + 24, f"{route['legs_km'][i]:.1f} km", 9, SLATE
                    )
            b.y += len(route["stops"]) * 36
        b.call(
            "The approximate lengths include 20% above the distance in a straight line. Check bridges, farms and both airport entrances before fixing the track alignment."
        )
        return
    if n == "Baghdad":
        path = ROOT / BAG / "maps/baghdad-metropolitan-network.png"
        b.p(
            "Start at the airport and follow the route across the Tigris. The three rings let passengers change direction without travelling all the way into the centre."
        )
        image(b, files, path, 448)
        b.p(
            "The active plan has three rings, four routes across the city and one local line. Check the walking route between platforms at the 22 shared sites.",
            10.5,
        )
    else:
        path = IQ / n / "engineering/outline/network.svg"
        b.p(
            f"Use the street map to see how the proposed lines fit {n}. The previous diagram uses the colours in the service table. This map has its own key and scale."
        )
        image(b, files, path, 382)
        pairs = d["network"]["explicit_transfers"]
        b.h("Where would people change trains?")
        codes = sorted({tuple(t["lines"]) for t in pairs})
        b.p(
            "Examples of planned connections include "
            + ", ".join(
                " and ".join(z.replace("line-", "L") for z in t) for t in codes[:4]
            )
            + ". Walk these connections with passengers who use wheelchairs or carry luggage. Record road crossings, steps and the time from one platform to the next."
            if codes
            else "Check actual walking distances between lines and the location of every shared entrance."
        )
    b.link("Open the original map at full size", path.relative_to(ROOT).as_posix())


def city_chart(b, n, a, cash):
    b.page(n, "Would this contract cover the bills?")
    b.p(
        "The chart shows one year at the proposed price after passenger numbers settle, while the bank is still being repaid. Figures are in millions of US dollars. Include shop margin, rents and signs. Costs include shop overhead."
    )
    revenue = a["fares"] + a["availability"] + a["commercial"]
    cost = a["opex"] + a["reserve"] + a["annual_payment"]
    b.h("Money coming in and going out each year")
    bar_rows(
        b,
        [
            (
                "Income with fee" if a["availability"] else "Fares and trading",
                revenue,
            ),
            ("Operating costs", a["opex"]),
            ("Replacement fund", a["reserve"]),
            ("Loan payments", a["annual_payment"]),
        ],
        step=24,
    )
    b.call(
        f"The last three bills add up to {money(cost)}. "
        + (
            f"That leaves a gap of {money(cost-revenue)} a year, or {price((cost-revenue)/a['annual_paid_m'])} per paid journey."
            if cost > revenue
            else f"That leaves {money(revenue-cost)} before taxes and investor distributions."
        )
    )
    b.h("Cash paid out to investors or needed from them")
    values = [x["equity_cash"] for x in cash]
    y = b.y + 10
    lo = min(values + [0])
    hi = max(values + [0])

    def level(v):
        return y + 121 * (hi - v) / (hi - lo)

    for val in (lo, 0, hi):
        if val and abs(level(val) - level(0)) < 12:
            continue
        b.txt(98, level(val) + 3, f"{val:,.1f}", 9, SLATE, True, True)
        b.box(103, level(val), 448, 0.7, GRID if val else SLATE)
    for i, v in enumerate(values):
        x = 104 + i * 12.8
        b.box(
            x,
            min(level(0), level(v)),
            10,
            abs(level(v) - level(0)),
            SEA if v > 0 else RUST,
        )
        if i == 0 or (i + 1) % 5 == 0:
            b.txt(x + 9, y + 138, i + 1, 9, SLATE, True, True)
    b.y += 169
    b.p(
        "Each bar is one concession year. Orange means investors must pay in. Green means the project has money left. The last bar includes any reserve release. The detailed figures follow on the next page.",
        10,
    )
    b.p(
        f"Construction takes {a['build']} years in this model. Loan payments end in year {a['build']+20}. Investor cash includes opening reserves. Company formation is paid in year zero."
    )


def station(b):
    b.h("How could shops fit below a station?")
    for x, w, t, c in [
        (43, 110, "Market", SEA),
        (158, 95, "Hot food", SEA),
        (258, 145, "Lift and stairs", INK),
        (408, 144, "Railway access", INK),
    ]:
        b.box(x, b.y, w, 30, c)
        b.txt(x + 9, b.y + 19, t, 10, WHITE, True)
    b.box(43, b.y + 34, 509, 26, MIST)
    b.txt(
        56,
        b.y + 51,
        "Street entrance     >     Clear public walkway     >     Platforms and exits",
        11,
        INK,
        True,
    )
    b.y += 69
    b.p(
        "Example only, drawn without a scale. Separate deliveries from passengers. Keep queues away from lifts and fire exits.",
        10,
    )


def street(b, n, r, a, e, station_case, half):
    b.page(n, "A commercial street under the viaduct")
    b.p(
        "Keep 150 m clear on each side of stations. In each usable 100 m block the railway would sell groceries and offer parcel collection in 120 m². Lease the remaining 360 m² to local shops and services. Tenants fit out their space."
    )
    b.h("One possible block   /   plan view")
    y = b.y
    b.box(43, y, 509, 26, MIST)
    b.txt(
        55, y + 18, "Public footpath and step-free route to the station", 11, INK, True
    )
    for start, width, title, colour in [
        (0, 20, "Railway shop", SEA),
        (20, 24, "Leased retail", BLUE),
        (44, 10, "Access", SLATE),
        (54, 36, "Leased services", BLUE),
        (90, 10, "Access", SLATE),
    ]:
        x = 43 + 5.09 * start
        b.box(x, y + 29, 5.09 * width - 1, 49, colour)
        b.txt(x + 5, y + 48, title, 10, WHITE, True, width=5.09 * width - 10)
        b.txt(x + 5, y + 66, f"{width} m", 10, WHITE, True)
    b.box(43, y + 81, 509, 24, MIST)
    b.txt(
        55,
        y + 97,
        "Separate deliveries, utilities and access for railway maintenance",
        10,
        INK,
        True,
    )
    b.y += 116
    b.p(
        "Illustrative only. Two gaps leave 80 m of frontage at 6 m depth, or 480 m² per block. Check pier locations, fire separation, road crossings and emergency access before drawing a lease boundary.",
        10,
    )
    b.h("Where to send the survey team")
    areas = sorted(r["strips"], key=lambda x: -x["blocks"])[:3]
    b.table(
        ["Area", "Line", "From km", "To km", "Whole blocks"],
        [
            [
                s["city"],
                s["line"],
                f"{s['start_m']/1000:.2f}",
                f"{s['end_m']/1000:.2f}",
                s["blocks"],
            ]
            for s in areas
        ],
        [115, 90, 95, 95, 114],
        21,
    )
    b.p(
        f"Distances follow the line from its start. We found {num(sum(s['blocks'] for s in r['strips']))} potential blocks across the candidate strips. Budget for only {a['blocks']} after a 70% allowance for unusable plots. No parcel has been approved."
    )
    diff = e["npv"] - station_case["npv"]
    b.call(
        f"Compared with developing stations alone, the extra works cost {money(a['works']+a['fitout']-r['sites']*P['retail']['fitout'][0]/1e6)}. Including trading, rent, upkeep and financing, the change in investor value at 12% is {money(diff)}. At half the new sites the change would be {money(half['npv']-station_case['npv'])}."
    )
    b.link(
        "Open the line-by-line site screening schedule",
        "cities/Iraq/Iraqi-Railway-Company/commercial-sites.csv",
    )
