"""Readers and supporting schedules for a single, phased Baghdad concession."""

from html import escape
from itertools import chain
import json
from . import cartography as art, delivery
from .book import money, num, price
from .capital import write_csv
from .inputs import study
from .stage_access import RULES, NETWORK, OUT, stages
from .stage_orders import orders, works
from .raises import (
    trials,
    expansion_limit,
    price_second_issue,
    credit_exposure,
    inflation_room,
    PEAK,
    TARGET,
    TICKET,
    MIN_COVER,
    HURDLE,
    TEST,
)

URL = "cities/Iraq/Baghdad-stages/"


def view(first=True):
    city = study("Baghdad")
    if not first:
        return city
    geo = city["geography"]
    case = next(stages())
    case["access"] = geo["cases"]["extended"]["access"]
    return dict(name="Baghdad", geography=dict(geo, cases=dict(extended=case)))


# Use the full-city palette on the Phase 1 map, interchange drawing, table and GIS.
PHASE = {
    k: art.COLOURS[sorted(NETWORK["first"] + NETWORK["next"]).index(k)]
    for k in NETWORK["first"]
}
FUTURE = "#526579"
LEGEND = [(k + (" ring" if k == "M09" else ""), v) for k, v in PHASE.items()] + [
    ("Later", FUTURE)
]


def vision_routes(d, project):
    """Draw the complete concession, including future stops and every city layer."""
    case = d["geography"]["cases"]["extended"]
    n = case["net"]
    if any(art.COLOURS[list(n["lines"]).index(k)] != v for k, v in PHASE.items()):
        raise ValueError("Reconcile colours with the Baghdad city atlas")
    if set(n["lines"]) != set(NETWORK["first"] + NETWORK["next"]):
        raise ValueError("The vision map must contain all the retained routes")
    for shown, keys in ((False, NETWORK["next"]), (True, NETWORK["first"])):
        for halo in (True, False):
            for key in keys:
                route = n["lines"][key]
                line = [project(p) for p in route["geometry"]]
                width = 2.45 if shown else 1.6
                yield (
                    "path",
                    line,
                    art.WHITE if halo else PHASE.get(key, FUTURE),
                    width + (1.45 if halo else 0),
                    False,
                )
    for item in n["stations"].values():
        lines = set(item["lines"]) & PHASE.keys()
        shared = len(lines) > 1
        yield (
            "point",
            *project(item["coordinates"]),
            2.2 if shared else (0.93 if lines else 0.68),
            art.INK if lines else FUTURE,
            art.WHITE if lines else FUTURE,
        )


def vision_labels(d, project, ratio):
    """Call out the mapped place, which can be some walk from the track."""
    from .stage_access import destinations
    from reportlab.pdfbase.pdfmetrics import stringWidth

    places = destinations()
    for name, x, y, right in (
        ("Abu Ghraib", 10, 78, False),
        ("Airport", 10, 151, False),
        ("Nahrawan", 389, 72, True),
        ("Basmaya", 389, 156, True),
    ):
        result = places[name]
        (code,) = result["lines"]
        u, v = project(result["coordinates"])
        colour = PHASE[code]
        title = "Baghdad airport" if name == "Airport" else name
        value = (
            "Forecourt stop" if name == "Airport" else f"{result['walk_m']:,.0f} m walk"
        )
        pointer = x if right else x + 110
        yield (
            "path",
            [(pointer, y + 16), ((pointer + u) / 2, y + 16), (u, v)],
            art.WHITE,
            2.7,
            False,
        )
        yield (
            "path",
            [(pointer, y + 16), ((pointer + u) / 2, y + 16), (u, v)],
            colour,
            1.0,
            False,
        )
        yield ("point", u, v, 3.35, art.WHITE, colour)
        yield ("box", x, y, 110, 32, art.WHITE)
        yield ("box", x, y, 3, 32, colour)
        yield ("text", x + 8, y + 12, title, 10, art.INK)
        yield ("text", x + 8, y + 25, code + "   /   " + value, 8, colour)
    n = d["geography"]["cases"]["extended"]["net"]
    for code, i, dx, dy in (
        ("T02", 0, -61, -8),
        ("T02", -1, 6, 6),
        ("T03", 0, -75, 9),
        ("T03", -1, 6, 4),
        ("T04", 0, 6, 5),
        ("T04", -1, -54, -5),
    ):
        s = n["stations"][n["lines"][code]["station_ids"][i]]
        x, y = project(s["coordinates"])
        label = s["name"]
        if not label.isascii():
            raise ValueError("Check the English name of " + s["id"])
        yield (
            "box",
            x + dx - 2,
            y + dy - 8.3,
            4 + stringWidth(label, "Helvetica-Bold", 8.1),
            11,
            art.WHITE,
        )
        yield ("text", x + dx, y + dy, label, 8.1, art.INK)
    yield ("box", 10, 213, 145, 52, art.INK)
    yield ("box", 10, 213, 3, 52, PHASE["M09"])
    yield ("text", 18, 226, "M09   /   Interchange ring", 9, art.WHITE)
    yield ("text", 18, 238, "One shared stop with T01", 8, art.WHITE)
    yield ("text", 18, 249, "Two each with T02 and T03", 8, art.WHITE)
    yield ("text", 18, 260, "Later lines in grey", 8, "#BFE7E3")
    yield ("box", 369, 267, 130, 30, art.WHITE)
    yield ("box", 369, 267, 3, 30, FUTURE)
    yield ("text", 376, 279, "M15 inner  /  M16 outer", 8.4, FUTURE)
    yield ("text", 376, 291, "T04 north–south  /  U01 local", 8.4, FUTURE)
    yield ("box", 10, 275, 62, 22, art.WHITE)
    yield ("text", 14, 285, "10 km", 7.6, art.INK)
    yield ("box", 14, 289, 10_000 * ratio, 1.8, art.INK)
    yield ("box", 479, 8, 20, 30, art.WHITE)
    yield ("text", 486, 18, "N", 8, art.INK)
    yield (
        "path",
        [(489, 20), (484, 34), (489, 31), (494, 34), (489, 20)],
        art.INK,
        0,
        True,
    )


def vision_overlay(d, project, ratio):
    yield from vision_routes(d, project)
    yield from vision_labels(d, project, ratio)


def stage_map(folder):
    d = view(first=False)
    all_routes = d["geography"]["cases"]["extended"]["net"]
    n = view()["geography"]["cases"]["extended"]["net"]
    project, scale = art.projection(d)
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 509 376" width="1527" height="1128" role="img">',
        "<title>Baghdad vision | Phase 1 in colour and the four later routes in grey</title>",
        "<desc>Three cross-city lines meet M09. T01 serves the airport and Nahrawan, T02 Basmaya and T03 Abu Ghraib. M15, M16, T04 and U01 complete the proposed network.</desc>",
        '<clipPath id="frame"><rect width="509" height="303"/></clipPath>',
        '<rect width="509" height="376" fill="' + art.PAPER + '"/>',
        '<g stroke-linejoin="round" stroke-linecap="round" font-family="Liberation Sans,Arial,sans-serif" font-weight="bold">',
        '<g clip-path="url(#frame)">',
    ]
    items.extend(art.draw(*x) for x in art.context(d["geography"], project))
    stops = iter(all_routes["stations"].items())
    for op in vision_routes(d, project):
        element = art.draw(*op)
        if op[0] == "point":
            key, v = next(stops)
            title = escape(" / ".join([key, *v["lines"]]))
            element = element[:-2] + "><title>" + title + "</title></circle>"
        items.append(element)
    if next(stops, None) is not None:
        raise ValueError("Incomplete stations")
    items.extend(art.draw(*x) for x in vision_labels(d, project, scale))
    items.extend(["</g>", art.draw("box", 0, 303, 509, 73, art.WHITE)])
    for i, (key, colour) in enumerate(LEGEND):
        left = 12 + 97 * i
        items.append(art.draw("box", left, 315, 13, 5, colour))
        items.append(art.draw("text", left + 17, 321, key, 9, art.INK))
    for j, (label, r) in enumerate((("Phase 1", n), ("Baghdad vision", all_routes))):
        km = sum(x["one_way_km"] for x in r["lines"].values())
        items.append(
            art.draw(
                "text",
                12 + 232 * j,
                341,
                f"{label}    /    {km:.1f} km    /    {len(r['stations'])} stations",
                9,
                art.INK,
            )
        )
    items.extend(
        [
            art.draw("box", 0, 351, 509, 25, art.INK),
            art.draw(
                "text",
                12,
                367,
                "Later    /    M15, M16, T04 and U01      |      Place markers and streets © OpenStreetMap contributors, ODbL",
                8,
                art.WHITE,
            ),
            "</g></svg>",
        ]
    )
    (folder / "network.svg").write_text("\n".join(items) + "\n")

    features = [
        dict(
            type="Feature",
            properties=dict(
                stage=1 if key in n["lines"] else 2,
                line=key,
                colour=PHASE.get(key, FUTURE),
                km=line["one_way_km"],
                calls=line["station_ids"],
            ),
            geometry=dict(type="LineString", coordinates=line["geometry"]),
        )
        for key, line in all_routes["lines"].items()
    ]
    features.extend(
        dict(
            type="Feature",
            properties=dict(
                id=key, lines=v["lines"], open_stage=1 if key in n["stations"] else 2
            ),
            geometry=dict(type="Point", coordinates=v["coordinates"]),
        )
        for key, v in all_routes["stations"].items()
    )
    (folder / "network.geojson").write_text(
        json.dumps(
            dict(type="FeatureCollection", features=features),
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    )


def record(folder, cases):
    for name, key in [("annual", "annual"), ("quarterly", "quarterly")]:
        write_csv(
            folder / (name + ".csv"), list(chain.from_iterable(c[key] for c in cases))
        )
    write_csv(folder / "tests.csv", [c["terms"] for c in cases])
    write_csv(
        folder / "facilities.csv",
        [dict(case=c["terms"]["case"], **r) for c in cases for r in c["facilities"]],
    )
    write_csv(
        folder / "subscriptions.csv",
        [
            dict(case=c["terms"]["case"], pricing=k, investor=g, **r)
            for c in cases
            for k in ("investors", "repriced")
            for g, r in c[k].items()
        ],
    )
    main = cases[0]
    write_csv(folder / "tranches.csv", list(chain.from_iterable(main["accounts"])))
    write_csv(
        folder / "bills.csv",
        [
            dict(stage=j, level=level, group=kind, scope=k, amount=v)
            for level in ("optimised",)
            for j, order in enumerate(works(level), 1)
            for kind in ("build", "components", "upkeep")
            for k, v in order[kind].items()
        ],
    )
    write_csv(
        folder / "renewals.csv",
        [
            dict(stage=j, level=level, item=k, **v)
            for level in ("optimised",)
            for j, order in enumerate(works(level), 1)
            for k, v in order["renewals"].items()
        ],
    )
    selected = orders()[PEAK][:2]
    write_csv(
        folder / "routes.csv",
        [
            dict(after_stage=i, **v)
            for i, x in enumerate(selected, 1)
            for v in x["boarding"]["lines"]
        ],
    )
    write_csv(folder / "construction.csv", selected[-1]["programme"])
    stage_map(folder)


def publish(parent):
    folder = parent / OUT.name
    folder.mkdir(parents=True, exist_ok=True)
    cases = list(trials())
    record(folder, cases)
    group = {c["terms"]["case"]: c for c in cases}
    full, alone = cases[:2]
    order = orders()
    limit = expansion_limit(full, alone)
    issue = price_second_issue(full, alone)
    exposure = list(credit_exposure(full))
    write_csv(folder / "lenders.csv", exposure)
    limits = dict(
        buyer_peak=max(exposure, key=lambda x: x["buyer_balance"]),
        overall_peak=max(exposure, key=lambda x: x["debt_balance"]),
        annual_escalation=[inflation_room(x) for x in full["accounts"]],
    )
    comparison, deferred = [], {}
    for new, old in (
        ("second delayed", "first only"),
        ("add " + " ".join(NETWORK["reserve"]), "first only"),
        ("90% traffic", "first only at 90%"),
        ("75% traffic", "first only at 75%"),
    ):
        if any(group[k]["terms"]["rescue"] > 1e-7 for k in (new, old)):
            deferred[new] = "Extra cash calls require a fresh subscription schedule"
            continue
        comparison.append(price_second_issue(group[new], group[old], issue["midpoint"]))
    write_csv(
        folder / "issues.csv",
        list(chain.from_iterable(x["groups"] for x in [issue, *comparison])),
    )

    def compact(c):
        return {
            key: val for key, val in c.items() if key not in ("accounts", "quarterly")
        }

    snapshot = dict(
        guidance=RULES,
        orders=order,
        boundary=limit,
        issue=issue,
        deferred_issues=deferred,
        limits=limits,
        primary=compact(full),
        first=compact(alone),
        financial_close=False,
        construction_release=False,
    )
    (folder / "plan.json").write_text(
        json.dumps(snapshot, allow_nan=False, sort_keys=True, indent=2) + "\n"
    )
    plan = dict(
        cases=group,
        full=full,
        first=alone,
        boundary=limit,
        issue=issue,
        order=order[PEAK][:2],
    )
    plan["limits"] = limits
    plan["delivery"] = delivery.publish(folder, plan)
    return plan


def land_overlay(sites, register):
    """Draw the Phase 1 sites and a larger road and power detail at B."""
    from shapely import LineString, box

    def overlay(d, project, ratio):
        steel = "#274866"
        amber = "#c1730d"
        violet = "#853969"
        mask = art.WHITE
        area = d["geography"]["cases"]["extended"]
        net = area["net"]
        if set(net["lines"]) != set(PHASE) or set(register["sites"]) != {
            s["id"] for s in sites
        }:
            raise ValueError("Use the land register for this opening")
        for key, line in net["lines"].items():
            yield "path", list(map(project, line["geometry"])), steel, 2.15, False
            for p in register["road_groups"][key]:
                yield "point", *project(p), 1.05, amber, amber
        for item in net["transfers"]:
            yield "point", *project(
                net["stations"][item["id"]]["coordinates"]
            ), 2.3, art.INK, mask
        for item in register["railway_crossings"]:
            yield "point", *project(item["location"]), 2.1, mask, violet
        for site in sites:
            k = site["id"]
            x, y = {"A": (222, 157), "B": (148, 224), "C": (60, 16)}[k]
            u, v = project([site["longitude"], site["latitude"]])
            stroke = PHASE[site["trunk"]]
            target = [(x + 48, y + 13), (u, v)]
            yield "path", target, mask, 2.75, False
            yield "path", target, stroke, 1.15, False
            yield "point", u, v, 4.25, mask, stroke
            yield "box", x, y, 104, 28, mask
            yield "box", x, y, 3, 28, stroke
            yield "text", x + 7, y + 11, f"Depot {k}   /   {site['trunk']}", 9.1, art.INK
            yield "text", x + 7, y + 22, f"{site['assigned']} trains   ·   {site['bays']} bays", 8.1, stroke
        yield "box", 8, 265, 76, 29, mask
        yield "text", 13, 276, "10 km    /    N up", 8.4, steel
        yield "box", 13, 283, ratio * 10000, 2, steel
        # North up, same metre scale in both axes. Clip all four ways to
        # this detail. The smaller marks in the city panel can overlap.
        x, y, width = 342, 42, 161
        u, v = project([44.720, 33.091])
        zoom = width / 2150

        def detail(g):
            a, b = project(g)
            return (
                x + width / 2 + (a - u) * zoom / ratio,
                y + width / 2 + (b - v) * zoom / ratio,
            )

        frame = box(x, y, x + width, y + width)
        yield "box", 337, 6, 171, 290, mask
        yield "box", 337, 6, 171, 3, violet
        yield "text", 345, 23, "DEPOT B    /    SITE ENQUIRY", 9.35, steel
        yield "text", 345, 35, "South-east of Baghdad", 8.7, steel
        yield "box", x, y, width, width, "#f2efe5"
        report = register["site_b"]
        from .parallel import T

        raw = T["site_b"]

        def trace(coords, colour, w):
            line = LineString(list(map(detail, coords))).intersection(frame)
            for z in getattr(line, "geoms", (line,)):
                if not z.is_empty and z.geom_type == "LineString":
                    yield "path", list(z.coords), colour, w, False

        for k in ("road", "highway", "span", "edge"):
            colour = violet if k in ("span", "edge") else "#bfaa83"
            yield from trace(
                [p[1:] for p in raw[k]["nodes"]], colour, 2.8 if k == "highway" else 1.1
            )
        yield from trace(net["lines"]["T02"]["geometry"], steel, 2.4)
        yield from trace(report["onward"], amber, 1.9)
        yield from trace(report["access"], amber, 1.15)
        site = register["sites"]["B"]
        yield from trace([site["turnout"], site["portal"]], steel, 1.3)
        yield "path", list(map(detail, site["polygon"])), PHASE["M09"], 0, True
        for k, num in (("rail", "1"), ("utility", "2")):
            px, py = detail(report[k])
            yield "point", px, py, 4.8, mask, violet
            yield "text", px - 2, py + 2.5, num, 7.1, mask
        yield "text", x + 100, y + 15, "Route " + raw["highway"]["ref"], 8.5, steel
        yield "box", x + 6, y + width - 8, zoom * 500, 1.7, steel
        yield "text", x + 6, y + width - 12, "500 m", 7.5, steel
        yield "text", 345, 218, "1   Road crosses T02", 8.9, steel
        yield "text", 345, 232, f"2   Road crosses {report['voltage_v']//1000} kV line", 8.9, violet
        yield "text", 345, 250, "Plot and lead to nearest line", 8.2, steel
        yield "text", 345, 262, f"About {report['nearest_utility_m']:.0f} m on the map", 8.9, violet
        yield "text", 345, 282, "Survey the full access route.", 8.3, steel

    return overlay
