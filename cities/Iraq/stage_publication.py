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
    data = study("Baghdad")
    geo = data["geography"]
    case = next(iter(stages())) if first else list(stages())[1]
    if first:
        # Use the same colour order for the route plan and the transfer detail.
        net = case["net"]
        case = dict(
            case,
            net=dict(
                net, lines={code: net["lines"][code] for code in ("M09", "T03", "M15")}
            ),
        )
    case["access"] = geo["cases"]["extended"]["access"]
    return dict(name="Baghdad", geography=dict(geo, cases=dict(extended=case)))


def stage_map(folder):
    d = view()
    n = d["geography"]["cases"]["extended"]["net"]
    project, scale = art.projection(d)
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 509 352" width="1527" height="1056" role="img">',
        "<title>Baghdad Stage 1 | M09, T03 and M15</title>",
        '<clipPath id="frame"><rect width="509" height="303"/></clipPath>',
        '<rect width="509" height="352" fill="' + art.PAPER + '"/>',
        '<g stroke-linejoin="round" stroke-linecap="round" font-family="Liberation Sans,Arial,sans-serif" font-weight="bold">',
        '<g clip-path="url(#frame)">',
    ]
    items.extend(art.draw(*x) for x in art.context(d["geography"], project))
    stops = iter(n["stations"].items())
    for op in art.content(d, False, project, scale):
        element = art.draw(*op)
        if op[0] == "point":
            key, v = next(stops)
            title = escape(" / ".join([key, *v["lines"]]))
            element = element[:-2] + "><title>" + title + "</title></circle>"
        items.append(element)
    if next(stops, None) is not None:
        raise ValueError("Incomplete stations")
    items.extend(["</g>", art.draw("box", 0, 303, 509, 49, art.INK)])
    for i, (key, l) in enumerate(n["lines"].items()):
        x = 16 + i * 163
        items.append(art.draw("box", x, 314, 11, 5, art.COLOURS[i]))
        items.append(
            art.draw(
                "text",
                x + 15,
                319,
                key + ("   /   Circle" if l["loop"] else "   /   Through line"),
                8,
                art.WHITE,
            )
        )
    items.extend(
        [
            art.draw(
                "text",
                16,
                339,
                "Baghdad   /   Stage 1   /   Proposed routes    |    Map data © OpenStreetMap contributors, ODbL",
                7,
                art.WHITE,
            ),
            "</g></svg>",
        ]
    )
    (folder / "network.svg").write_text("\n".join(items) + "\n")
    # The GIS layer keeps both orders for testing. The reader map shows only Stage 1.
    all_routes = view(first=False)["geography"]["cases"]["extended"]["net"]
    features = [
        dict(
            type="Feature",
            properties=dict(
                stage=1 if key in n["lines"] else 2,
                line=key,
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
    comparison = [
        price_second_issue(group[new], group[old], issue["midpoint"])
        for new, old in (
            ("second delayed", "first only"),
            ("add M16 U01", "first only"),
            ("90% traffic", "first only at 90%"),
            ("75% traffic", "first only at 75%"),
        )
    ]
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
