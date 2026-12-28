"""A common drawing for the printable maps and standalone concession plans."""

from html import escape
from math import hypot
import numpy as np
from shapely import LineString
from shapely.ops import substring

from .survey import REGION

WIDTH, HEIGHT = 509, 303
INK = "#112e42"
COLOURS = [
    "#006f69",
    "#c65a25",
    "#4264a1",
    "#982a52",
    "#887221",
    "#743d91",
    "#40834a",
    "#b82c27",
    "#455360",
    "#3087aa",
]
LEVEL = {"elevated": "#254673", "ramp": "#d36a17", "ground": "#008561"}
PAPER = "#f6f3e9"
WHITE = "#ffffff"
ROAD = "#a89982"
TINT = {
    "residential": "#d7d5ce",
    "commercial": "#dfc4b0",
    "retail": "#dac0af",
    "industrial": "#c9cad0",
    "rail": "#b5958b",
    "major_road": ROAD,
    "highway": "#b58952",
    "runway": "#92989c",
    "water": "#83c2dc",
}
WIDTHS = {"major_road": 0.5, "highway": 0.88, "runway": 1.5, "water": 0.83, "rail": 0.4}


def segments(d):
    g = d["geography"]
    m = np.array(g["scale"])
    case = g["cases"]["extended"]
    for code, line in case["net"]["lines"].items():
        curve = LineString(np.array(line["geometry"]) * m)
        for run in case["profile"][code]["runs"]:
            path = substring(curve, run["start_m"], run["end_m"])
            xy = (np.array(path.coords) / m).tolist()
            yield code, run, xy


def projection(d):
    g = d["geography"]
    xy = np.array(
        [
            p
            for l in g["cases"]["extended"]["net"]["lines"].values()
            for p in l["geometry"]
        ]
    )
    a, b = xy.min(0), xy.max(0)
    lon, lat = (b + a) / 2
    mx, my = g["scale"]
    ratio = min((WIDTH - 102) / ((b - a)[0] * mx), (HEIGHT - 42) / ((b - a)[1] * my))

    def project(pair):
        x, y = pair
        return (
            float(
                WIDTH / 2 + (65 if d["name"] == REGION else 0) + (x - lon) * mx * ratio
            ),
            float(HEIGHT / 2 - (y - lat) * my * ratio),
        )

    return project, ratio


def visible(points):
    xs, ys = zip(*points)
    return not (max(xs) < 0 or min(xs) > WIDTH or max(ys) < 0 or min(ys) > HEIGHT)


def context(g, project):
    order = list(TINT)
    for kind, fill, coords in sorted(g["context"], key=lambda r: order.index(r[0])):
        points = [project(p) for p in coords]
        if not visible(points):
            continue
        keep = [points[0]]
        for x, y in points[1:-1]:
            if hypot(x - keep[-1][0], y - keep[-1][1]) >= 0.46:
                keep.append((x, y))
        keep.append(points[-1])
        if len(keep) < (4 if fill else 2):
            continue
        yield ("path", keep, TINT[kind], 0 if fill else WIDTHS.get(kind, 0.36), fill)


def captions(d):
    name = d["name"]
    case = d["geography"]["cases"]["extended"]
    net = case["net"]
    s = net["stations"]
    if d.get("opening"):
        for transfer in net["transfers"]:
            key = transfer["id"]
            yield key, "Proposed transfer", s[key]["coordinates"], True
        for code, line in net["lines"].items():
            for i in (0, -1):
                key = line["station_ids"][i]
                title = f"{code}   /   {1 if i==0 else len(line['station_ids']):02}"
                yield key, title, s[key]["coordinates"], True
    for key in ("K", "N", "H", "Hub", "Airport-00", "Karbala Airport", "Najaf Airport"):
        if key in s:
            title = (
                s[key]["name"].replace(" centre", "")
                if key not in ("Airport-00", "Karbala Airport", "Najaf Airport")
                else ("Baghdad Airport" if key == "Airport-00" else key)
            )
            yield key, title, s[key]["coordinates"], True
    for key, site in s.items():
        if key.startswith(("n", "w")) and site["name"].isascii():
            label = (
                site["name"]
                .replace("Qaryat ", "")
                .replace("Al Ghadeer Residential Village", "Ghadeer Village")
            )
            if label:
                yield key, label, site["coordinates"], False
    if name != REGION:
        # An OSM settlement label is tied to its mapped point, not the nearest
        # station. Prefer a few widely spaced landmarks over an ID on every dot.
        for t in sorted(
            case["access"]["settlements"],
            key=lambda z: (z["kind"] != "city", z["kind"] != "town", z["walk_m"]),
        ):
            if t["name"].isascii() and 3 < len(t["name"]) <= 21 and t["osm"] not in s:
                yield t["osm"], t["name"], t["coordinates"], False


def placenames(d, project):
    from reportlab.pdfbase.pdfmetrics import stringWidth

    net = d["geography"]["cases"]["extended"]["net"]
    pts = [project(s["coordinates"]) for s in net["stations"].values()]
    occupied = [(4, HEIGHT - 28, 81, HEIGHT - 4), (WIDTH - 29, 3, WIDTH - 3, 34)]
    if d["name"] == REGION:
        occupied.extend([(0, 0, 130, 303), (129, 274, 211, 303)])
    shown = set()
    origins = []
    limit = 20 if d["name"] in (REGION, "Baghdad") else 11
    for key, label, p, main in captions(d):
        x, y = project(p)
        if not 4 < x < WIDTH - 4 or not 5 < y < HEIGHT - 5:
            continue
        if len(shown) >= limit or label.lower() in shown:
            continue
        if key not in net["stations"] and any(
            hypot(x - c, y - e) < 38 for c, e in origins
        ):
            continue
        size = 8.2 if main else 6.65
        w = stringWidth(label, "Helvetica-Bold", size) + 7
        if w > 126:
            continue
        h = size + 4
        choices = []
        for dx in (1, -1):
            for dy in (0, -12, 12, -23, 23, -35, 35):
                u = x + 8 if dx == 1 else x - w - 8
                v = y + dy - h / 2
                if u < 4 or u + w > WIDTH - 4 or v < 4 or v + h > HEIGHT - 4:
                    continue
                if any(
                    u + w + 2 > a and u - 2 < c and v + h + 2 > b and v - 2 < e
                    for a, b, c, e in occupied
                ):
                    continue
                dots = sum(
                    u - 1 < a < u + w + 1 and v - 1 < b < v + h + 1 for a, b in pts
                )
                choices.append(
                    (dots * 40 + abs(dy) + (0.01 if dx < 0 else 0), u, v, dx)
                )
        if not choices:
            continue
        score, u, v, dx = min(choices)
        if score > 38 and not main and key not in net["stations"]:
            continue
        origins.append((x, y))
        shown.add(label.lower())
        occupied.append((u, v, u + w, v + h))
        yield ("path", [(x, y), (u if dx == 1 else u + w, v + h / 2)], INK, 0.6, False)
        yield ("box", u, v, w, h, INK if main else WHITE)
        yield ("text", u + 3.5, v + size + 0.65, label, size, WHITE if main else INK)


def content(d, civil, project, ratio):
    g = d["geography"]
    net = g["cases"]["extended"]["net"]
    if civil:
        items = [(xy, LEVEL[r["kind"]]) for k, r, xy in segments(d)]
    else:
        items = [
            (line["geometry"], COLOURS[i])
            for i, line in enumerate(net["lines"].values())
        ]
    for halo in (True, False):
        for points, colour in items:
            yield (
                "path",
                [project(p) for p in points],
                WHITE if halo else colour,
                4.0 if halo else 2.28,
                False,
            )
    for item in net["stations"].values():
        shared = len(item["lines"]) > 1
        radius = 2.35 if shared else 1.25 if len(net["stations"]) > 115 else 1.75
        if d["name"] == REGION:
            radius = 1.5 if shared else 1.0
        yield ("point", *project(item["coordinates"]), radius, INK, WHITE)
    yield from placenames(d, project)
    length = max([z for z in (1, 2, 5, 10, 20) if z * 1000 * ratio <= 60], default=1)
    offset = 134 if d["name"] == REGION else 5
    if d["name"] == REGION:
        yield from insets(d, items)
    yield ("box", offset, HEIGHT - 24, 68, 20, WHITE)
    yield ("text", offset + 4, HEIGHT - 14, str(length) + " km", 6.7, INK)
    yield ("box", offset + 4, HEIGHT - 10, length * 1000 * ratio, 1.6, INK)
    yield ("box", WIDTH - 24, 6, 18, 27, WHITE)
    yield ("text", WIDTH - 17.7, 14, "N", 7, INK)
    yield (
        "path",
        [
            (WIDTH - 15, 16),
            (WIDTH - 11, 29),
            (WIDTH - 15, 26),
            (WIDTH - 19, 29),
            (WIDTH - 15, 16),
        ],
        INK,
        0,
        True,
    )


def insets(d, items):
    import shapely as sh

    net = d["geography"]["cases"]["extended"]["net"]
    mx, my = d["geography"]["scale"]
    for idx, key in enumerate(("K", "H", "N")):
        y = 5 + 99 * idx
        x0, y0 = net["stations"][key]["coordinates"]
        ratio = 0.0059

        def xy(p):
            return 65 + (p[0] - x0) * mx * ratio, y + 54 - (p[1] - y0) * my * ratio

        yield ("box", 5, y, 120, 94, INK)
        yield ("box", 5.7, y + 14, 118.6, 79.3, "#f9faf7")
        yield ("text", 10, y + 10, net["stations"][key]["name"], 8, WHITE)
        yield ("text", 91, y + 10, "2 km", 6, WHITE)
        yield ("box", 108, y + 7, 2000 * ratio, 1.25, WHITE)
        for points, c in items:
            trace = sh.clip_by_rect(
                LineString([xy(p) for p in points]), 6, y + 14, 124, y + 93
            )
            for p in sh.get_parts(trace):
                if p.geom_type == "LineString" and p.length > 0.01:
                    yield ("path", list(p.coords), c, 1.25, False)
        for v in net["stations"].values():
            u, z = xy(v["coordinates"])
            if 8 < u < 122 and y + 16 < z < y + 91:
                yield ("point", u, z, 1.9 if len(v["lines"]) > 1 else 1.25, INK, WHITE)


def draw(kind, *v):
    if kind == "path":
        points, color, width, fill = v
        path = "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        return (
            f'<path d="{path}Z" fill="{color}"/>'
            if fill
            else f'<path d="{path}" stroke="{color}" stroke-width="{width}" fill="none"/>'
        )
    x, y, *rest = v
    if kind == "box":
        w, h, c = rest
        return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}"/>'
    if kind == "point":
        radius, edge, fill = rest
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" stroke="{edge}" stroke-width=".7" fill="{fill}"/>'
    text, size, c = rest
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{c}">{escape(text)}</text>'


def stop_duties(d):
    """One record per line call. Shared stations keep separate charge faces."""
    net = d["geography"]["cases"]["extended"]["net"]
    sys = d["systems"]
    turn = sys["service"]["terminal_turnback_s"]
    stops = {s: {} for s in net["stations"]}
    for code, line in net["lines"].items():
        row = sys["power"]["lines"][code]
        ids = line["station_ids"]
        for j, sid in enumerate(ids):
            terminal = not line["loop"] and j in (0, len(ids) - 1)
            stops[sid][code] = dict(
                stop_s=turn if terminal else row["dwell_s"],
                reversal=terminal,
                charger_kw_per_face=row["kw_per_face"] if sid in row["stations"] else 0,
            )
    return stops


def svg(d):
    project, ratio = projection(d)
    name = "Central Euphrates" if d["name"] == REGION else d["name"]
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 509 346" width="1272" height="865" role="img">',
        "<title>" + escape(name) + " | Proposed ground and elevated railway</title>",
        '<rect width="509" height="346" fill="' + PAPER + '"/>',
        '<g stroke-linejoin="round" stroke-linecap="round" font-family="Liberation Sans,Arial,sans-serif" font-weight="bold">',
    ]

    opening = d.get("opening")
    if opening:
        items[1] = "<title>Eastern Baghdad | M09 and T03 opening sections</title>"
    items.extend(draw(*o) for o in context(d["geography"], project))
    duties = iter(stop_duties(d).items())
    for o in content(d, not opening, project, ratio):
        shape = draw(*o)
        if o[0] == "point":
            point = next(duties, None)
            if point:
                sid, values = point
                label = [sid]
                for k, v in values.items():
                    service = "turn" if v["reversal"] else "stop"
                    charger = v["charger_kw_per_face"]
                    label.append(
                        f"{k} {service} {v['stop_s']} s"
                        + (
                            f" · {charger:,} kW per face"
                            if charger
                            else " · no charger"
                        )
                    )
                shape = (
                    shape[:-2]
                    + "><title>"
                    + escape(" / ".join(label))
                    + "</title></circle>"
                )
        items.append(shape)
    if next(duties, None) is not None:
        raise ValueError("Incomplete station layer")
    items.append(draw("box", 0, 303, 509, 43, INK))
    items.append(draw("text", 10, 319, name + "   /   Route study", 9, WHITE))
    legend = [
        (222, "ground", "Ground"),
        (306, "elevated", "Viaduct"),
        (392, "ramp", "Transition"),
    ]
    if opening:
        keys = d["geography"]["cases"]["extended"]["net"]["lines"]
        legend = [
            (222 + i * 130, i, code + (" first line" if not i else " crossing line"))
            for i, code in enumerate(keys)
        ]
    for x, key, t in legend:
        items.append(
            draw(
                "box",
                x,
                314,
                17,
                3,
                (
                    COLOURS[key]
                    if opening
                    else LEVEL[key] if key != "elevated" else "#86a7ed"
                ),
            )
        )
        items.append(draw("text", x + 21, 319, t, 7.7, WHITE))
    items.append(
        draw(
            "text",
            10,
            337,
            "OpenSourceRail    /    Indicative geometry only    /    Map data © OpenStreetMap contributors, ODbL    /    26 Dec 2026",
            6.45,
            "#d2dee4",
        )
    )
    items.append("</g></svg>")
    return "\n".join(items) + "\n"


# The three continuous services double as city lines. The stop numbers come
# from the actual timetable order, including all intermediate local calls.
def passenger(d):
    if d["name"] != REGION:
        raise ValueError("Central Euphrates through services only")
    e = d["geography"]["cases"]["extended"]
    net = e["net"]
    paths = {p["station"] for v in e["profile"].values() for p in v.get("paths", [])}
    short = {
        "E1-W01": "Hindiyah approach",
        "E2-W06": "Dabun approach",
        "Qaryat as Sadah al Qazawinah": "Sadah al Qazawinah",
        "Al Ghadeer Residential Village": "Ghadeer Village",
        "Qaryat ar Raghliyah": "Raghliyah",
        "Qaryat ar Rashwah": "Rashwah",
        "Qaryat az Zibyliyah": "Zibyliyah",
    }
    yield "box", 0, 0, 509, 340, WHITE
    for i, code in enumerate(("E1", "E2", "E3")):
        line = net["lines"][code]
        order = line["station_ids"]
        x = i * 171
        colour = COLOURS[list(net["lines"]).index(code)]
        yield "box", x, 0, 167, 295, "#eef3f2"
        yield "box", x, 0, 167, 33, colour
        yield "text", x + 8, 21, code, 15, WHITE
        yield "text", x + 34, 20, f"{len(order)} stops  /  {line['one_way_km']:.1f} km", 10, WHITE
        keys = [
            (j, k)
            for j, k in enumerate(order, 1)
            if k.startswith("n")
            or "-W" in k
            or " " in k
            or len(net["stations"][k]["lines"]) > 1
            or j in (1, len(order))
        ]
        if len(keys) > 16:
            raise ValueError("Redistribute labels")
        yield "path", [(x + 23, 47), (x + 23, 280)], colour, 2.6, False
        for t, (j, k) in enumerate(keys):
            s = net["stations"][k]
            y = 47 + t * 233 / (len(keys) - 1)
            change = " ".join(c for c in s["lines"] if c != code)
            stop = short.get(s["name"], s["name"]) + (" *" if k in paths else "")
            yield "text", x + 5, y + 2.6, f"{j:02d}", 7.8, "#496475"
            if k in ("K", "H", "N"):
                yield "box", x + 30, y - 7, 134, 14, "#d6e4e4"
            yield "point", x + 23, y, 4.6 if change else 3, (
                INK if change else colour
            ), WHITE
            if change:
                yield "point", x + 23, y, 1.75, colour, colour
                yield "text", x + 128, y + 3, change, 8, INK
            yield "text", x + 33, y + 3, stop, 9, INK
    yield "box", 0, 297, 509, 43, INK
    yield "text", 9, 313, "Numbers show stop order. Codes beside a stop show where to change. Both directions run.", 9, WHITE
    yield "text", 9, 329, "Selected stops only.  * A new walking link to the village or airport terminal is in the budget.", 8.8, "#ccede4"


def passenger_svg(d):
    return "\n".join(
        [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 509 340" width="1273" height="850" role="img">',
            "<title>Central Euphrates | Through services and interchanges</title>",
            '<g font-family="Liberation Sans,Arial,sans-serif" font-weight="bold">',
            *(draw(*op) for op in passenger(d)),
            "</g></svg>",
            "",
        ]
    )
