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


def city_chart(b, n, a, cash):
    b.page(n, "Would this contract cover the bills?")
    b.p(
        "The bars compare full traffic at opening prices with peak repayments in US$ millions. If fares and running costs rise together, fixed loan payments take a smaller share of sales. The lower chart includes inflation."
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
    values = [-SEED - a["buyer_deposit"] - a["signing_charges"]] + [
        x["equity_cash"] for x in cash
    ]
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
        x = 104 + i * (448 / len(values))
        b.box(
            x,
            min(level(0), level(v)),
            10,
            abs(level(v) - level(0)),
            SEA if v > 0 else RUST,
        )
        if i % 5 == 0:
            b.txt(x + 9, y + 138, i, 9, SLATE, True, True)
    b.y += 169
    b.p(
        "Start at signing in year 0, then read one bar per year. Orange means investors must pay in. Green means the project has money left. The last bar includes any reserve release. The detailed figures follow on the next page.",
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
        "Exclude mapped street, rail, building and water conflicts and keep 150 m clear of stations. In each usable 100 m block the railway would sell groceries and offer parcel collection in 120 m². Lease the remaining 360 m² to local shops and services. Tenants fit out their space."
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
        "cities/Iraq/data/commercial-sites.csv",
    )


def train_diagram(b, p):
    """A section of six-car stock over the platform contacts, schematic only."""
    y = b.y
    b.box(43, y, 509, 147, MIST)
    b.txt(56, y + 19, "POWER AT THE STOP", 10, SEA, True)
    b.txt(538, y + 19, "CONCEPT    /    NOT TO SCALE", 8, SLATE, True, True)
    for j, (t, w) in enumerate(
        [
            ("Solar array", f"{p['pv_mwp']:.1f} MWp"),
            ("Station storage", f"{p['stationary_mwh']:.1f} MWh"),
            ("Grid backup", "Local feeder"),
            ("Static charger", f"{p['max_face_kw']/1000:.2f} MW per face"),
        ]
    ):
        x = 56 + j * 123
        b.box(x, y + 28, 110, 31, INK if j != 3 else SEA)
        b.txt(x + 6, y + 40, t, 9.3, WHITE, True)
        b.txt(x + 6, y + 52, w, 8.8, GOLD)
        if j < 3:
            b.box(x + 110, y + 43, 13, 2, SLATE)
    b.box(56, y + 70, 481, 2, SEA)
    b.box(500, y + 59, 2, 11, SEA)
    for j in range(6):
        x = 57 + j * 80
        b.box(x + 36, y + 70, 4, 11, SEA)
        b.box(x + 26, y + 77, 24, 3, GOLD)
        b.box(x, y + 81, 77, 29, INK)
        b.box(x + 2, y + 84, 73, 21, WHITE)
        for d in range(4):
            dx = x + 4 + d * 18
            b.box(dx, y + 87, 8, 14, SLATE)
            b.box(dx + 3.6, y + 87, 0.8, 14, WHITE)
            b.box(dx + 10, y + 87, 6, 8, SEA)
        b.box(x + 15, y + 103, 46, 6, GOLD)
        for w in [7, 14, 62, 69]:
            b.c.setFillColorRGB(0.07, 0.18, 0.25)
            b.c.circle(x + w, 842 - y - 112, 3.8, stroke=0, fill=1)
    b.box(55, y + 116, 484, 2, SLATE)
    b.txt(
        56,
        y + 136,
        "Six isolated interfaces    /    400 kWh per car    /    2.4 MWh on board",
        10,
        INK,
        True,
    )
    b.y += 159
