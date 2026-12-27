"""Explanatory graphics using the same accounts and route files as the book."""

from io import BytesIO
from functools import lru_cache
from itertools import accumulate
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from cairosvg import svg2png
from .book import INK, SEA, SLATE, GOLD, WHITE, MIST, money, price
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


def passenger(b, files):
    b.page("A passenger’s journey", "One ticket, even when you change trains")
    b.p(
        "Imagine travelling three stops to a junction and two more to work. You pay once when you enter. Changing trains does not add another entry charge."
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
            b.txt(x + 33, y + 9, price(fare(2) - fare(1)), 10, INK, True)
        b.c.setFillColor(HexColor(INK))
        b.c.circle(x, 842 - y - 19, 6 if j != 3 else 9, fill=1, stroke=0)
    for x, t in [(44, "Board"), (306, "Change trains"), (493, "Arrive")]:
        b.txt(x, y + 45, t, 10, INK, True)
    b.y += 66
    b.kpis(
        (price(P["entry"]), "Entry charge"),
        (price(5 * P["stop"]), "Five stops"),
        (price(fare(5)), "Total one way"),
    )
    b.h("How much would a regular passenger pay?")
    b.p(
        f"At two trips a day for 22 workdays, this journey costs {price(44*fare(5))} per month before any bus or taxi to the station. Ask local families what they pay today and how long each trip takes. Include the walk, the wait and the change of trains."
    )


def funding_guide(b, results, offers, deals):
    a = results["Diwaniyah", "bid"]
    central = results["Diwaniyah", "central"]
    bid = offers["Diwaniyah", "bid", "buyer"]
    down = offers["Diwaniyah", "bid downside", "buyer"]
    two = deals["target"]
    b.page("Diwaniyah   /   Money in", "What would investors have to pay?")
    b.p(
        f"Start with {money(SEED)} to set up the company and test demand. The figures below show how much investors would need in total by opening day if suppliers can build the network for {money(a['installed'])}. This includes the founding money. The first loan would come from a bank seeking a UK Export Finance guarantee."
    )
    b.h("Who pays for construction?")
    for label, parts in [
        (
            "One lender and a larger investor contribution",
            [("Buyer loan", a["loan"]), ("Investors", a["installed"] - a["loan"])],
        ),
        (
            "Two lenders, with the second accepting smaller early payments",
            [("Buyer loan", a["loan"]), ("Second loan", two["partner"])],
        ),
    ]:
        b.p(label, 10.5)
        split(b, [(k + "   " + money(v), v) for k, v in parts])
    b.h("Investor cash needed by opening day")
    bar_rows(
        b,
        [
            (
                "Without a loan",
                offers["Diwaniyah", "bid", "unlevered"]["through_opening"],
            ),
            ("One lender", bid["through_opening"]),
            ("Two lenders", two["through_opening"]),
        ],
    )
    b.p(
        f"Even if the banks lend the whole construction price, investors still need {money(two['through_opening'])}. This pays for company formation, fees and money set aside for bills and loan payments. The two loans would still have to be repaid."
    )
    b.call(
        f"The biggest uncertainty is the price of the railway. The current estimate is {money(central['installed'])}. Ask builders to price all five lines, stations, trains and maintenance before relying on the lower figure."
    )
    b.page("Diwaniyah   /   Money back", "When would investors get their money back?")
    b.p(
        "Follow the running total of money paid in and money received. Below zero, investors have put in more than they have received. The line crosses zero when they recover their original cash, before tax and without allowing for the time value of money."
    )
    b.h("Cumulative cash for all investors   /   US$ millions")
    curve(
        b,
        [
            (label, list(accumulate(row["flows"])))
            for label, row in [
                ("Lower building price", bid),
                ("Fewer passengers", down),
                ("Current estimate", offers["Diwaniyah", "central", "buyer"]),
            ]
        ],
        172,
    )
    b.p(
        "Years since the start of the concession. Both lower-price cases assume one export loan and no commercial income. The current estimate uses the standard financing and rent assumptions.",
        10,
    )
    b.h("What changes when fewer people travel?")
    b.p(
        f"At the lower building price and about 76 million paid trips per year, investors recover their money in year {bid['payback_year']}. With about 51 million trips, that moves to year {down['payback_year']}. At the current estimated cost, investors never recover the full amount during the concession."
    )
    b.call(
        "The last year includes the return of unused cash reserves. No sale of the land or railway is included. These are calculations for a possible investment, not a promise of dividends."
    )
    b.page("Diwaniyah   /   Risk", "Why the first two years matter")
    b.p(
        "Trains and stations cost money to run from day one. Travellers may take longer to change their habits. The second bank would need to accept small payments while ridership grows."
    )
    b.h("Cash available for each $1 due to lenders")
    bar_rows(
        b,
        [
            ("One lender", bid["min_dscr"]),
            ("Two lenders", two["minimum"]),
            (
                "Equal payments on full cost",
                offers["Diwaniyah", "bid", "full debt"]["min_dscr"],
            ),
            ("Two lenders, fewer riders", deals["lower traffic"]["minimum"]),
        ],
        price,
        33,
    )
    b.p(
        "Investors must cover the shortfall when the figure falls below $1. We test for at least $1.30 in every repayment year, after paying for operations and setting money aside to replace worn equipment."
    )
    b.h("How to read the investment figures")
    b.p(
        "Annual return (IRR) takes account of when investors pay in and receive cash. An annualised return of 13.6% does not mean a 13.6% dividend every year."
    )
    b.p(
        f"Present value (NPV) converts future cash into today’s dollars using a 12% target return. The one-lender trial gives {money(bid['npv'])} above that target. Fewer passengers turn that into a shortfall of {money(-down['npv'])}."
    )
    b.call(
        "The first decision is whether to fund surveys and obtain quotes. The next decisions belong to the city, investors and banks after they have reviewed the evidence."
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
        "The chart shows one year at the proposed price after passenger numbers settle, while the bank is still being repaid. Figures are in millions of US dollars. No shop or advertising income is needed."
    )
    revenue = a["fares"] + a["availability"]
    cost = a["opex"] + a["reserve"] + a["annual_payment"]
    b.h("Money coming in and going out each year")
    bar_rows(
        b,
        [
            ("Fares and service payment" if a["availability"] else "Fares", revenue),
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
        f"Construction takes {a['build']} years in this model. Loan payments end in year {a['build']+P['term']}. These figures exclude the separate cost of forming the company and its opening cash reserves."
    )


def station(b):
    b.h("How could shops fit below a station?")
    for x, w, t, c in [
        (43, 110, "24-hour shop", SEA),
        (158, 95, "Coffee", SEA),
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
        "Example only, drawn without a scale. Give tenants a separate service entrance. Check the layout with fire crews and passengers before offering space for rent.",
        10,
    )
