"""Publish the rail, feeder, station and cash comparisons from one run."""

import csv
import io
import json
import zipfile
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path
from math import isclose

from engineering.station_rail.common import digest, identity
from . import (
    baghdad_passengers as passenger,
    feeders as f,
    feeder_finance as finance,
    survey,
    reserve_orders,
    reserve_system,
)
from .feeder_inputs import (
    SPEC,
    SNAPSHOT,
    NAMES,
    OPENINGS,
    ORDERS,
    POLICY,
    STREET,
    TRIALS,
    LICENCE,
    load,
)
from .inputs import ROOT

HERE = SPEC.parent
PACKAGE = "Iraq_Feeder_Model.zip"
TEMPLATE = HERE / "feeder-planner.html"
SCRIPT = HERE / "feeder-planner.js"
CODE = ROOT / "engineering/feeder_service.py"
FULL = survey.NAMES
TRAVEL = "Return"
APPROACH = {"Baghdad": "Outer"}
OPENING_SECONDS = TRIALS["opening_headways_s"][0]


def choices(g):
    for roads in f.ROADS:
        for scheme in f.schemes(g["name"]):
            yield (roads, scheme), f.plan(g, scheme, roads)


def stress_tests():
    return {
        "Walk": {},
        "Single": {},
        "Slow": dict(cycle=TRIALS["cycle_min"]),
        "Expensive": dict(price=TRIALS["daily_usd"]),
        "Combined": dict(cycle=TRIALS["cycle_min"], price=TRIALS["daily_usd"]),
        "Low conversion": dict(share=TRIALS["low_conversion"]),
        "Diversion": dict(additional=TRIALS["low_additional"]),
    }


def full_tests(name):
    for scheme in f.schemes(name):
        yield scheme, scheme, {}, {}
    options = stress_tests()
    for label, test in (
        ("Low uptake", "Low conversion"),
        ("Slower cycle", "Slow"),
        ("Higher cost", "Expensive"),
        ("Higher diversion", "Diversion"),
    ):
        yield label, "Single", options[test], {}
    yield "High uptake", "Single", dict(share=TRIALS["high_conversion"]), {}
    for label, scheme, high, shops in (
        ("Walk with shops", "Walk", False, True),
        ("Single with shops", "Single", False, True),
        ("Higher walk only", "Walk", True, False),
        ("Higher walk plus single", "Single", True, False),
        ("Higher walk and shops", "Single", True, True),
        ("Higher walk and pool", "Pool", True, False),
    ):
        yield label, scheme, {}, dict(
            shops=shops,
            walk_share=TRIALS["higher_walk"] if high else f.DEMAND["walk_share"],
        )
    yield "Full operator cost", "Partner", dict(operator_paid=True), {}
    if name == "Baghdad":
        for rate in TRIALS["near_threshold"]:
            yield "Pool walk " + str(rate), "Pool", {}, dict(walk_share=rate)
        for legs in TRIALS["partner_legs"]:
            yield "Partner duty " + str(legs), "Partner", dict(legs=legs), {}
        for price in TRIALS["partner_usd"]:
            yield "Partner price " + str(price), "Partner", dict(price=price), {}


def transfers():
    t = TRIALS
    common = dict(retention_loss_per_min=t["retention_loss_per_min"])
    risk = dict(common, miss_probability=t["miss_probability"])
    return {
        "Integrated": common,
        "Missed": risk,
        "Separate": dict(
            risk,
            separate_payment_loss=t["separate_payment_loss"],
            transfer_friction_min=t["transfer_friction_min"],
        ),
        "Timed": dict(risk, timed_wait_min=t["timed_wait_min"]),
    }


def station_rows(g, scenarios, roads):
    name = g["name"]
    for k, s in f.services(g, roads).items():
        for r in s["runs"] or [dict(round=0, road_m=0, station_join_m=None, people=0)]:
            i = r["round"]
            row = dict(
                network=name,
                roads=roads,
                station=k,
                spoke=i,
                lines="/".join(s["lines"]),
                lon=s["coordinates"][0],
                lat=s["coordinates"][1],
                outer_people=r["people"],
                route_m=r["road_m"],
                return_m=r.get("return_m"),
                connection_m=r["station_join_m"],
                beyond_10km=f.outer(s) if name == "Baghdad" else "",
                cycle_s=r.get("scheduled_s", round(f.seconds(r), 1) if i else None),
                slow_s=(
                    round(f.seconds(r, speed=f.CYCLE["slow_km_h"]), 1) if i else None
                ),
                longer_stops_s=(
                    round(f.seconds(r, dwell=f.CYCLE["long_dwell_s"]), 1) if i else None
                ),
                flags=" / ".join(r.get("flags", [])),
                no_spoke=s["reason" if roads == "Initial" else "paired_reason"],
                to_terminal_m=r.get("end_distance_m"),
                layout=g["layout_id"],
            )
            for scheme in (*f.SCHEMES[1:], "Outer"):
                job = (
                    scenarios[roads, scheme][1].get((k, i), {})
                    if scheme in f.schemes(name)
                    else None
                )
                row[scheme + "_duties"] = (
                    job.get("duties", 0) if job is not None else None
                )
                row[scheme + "_new_paid"] = (
                    job.get("paid", 0) if job is not None else None
                )
            yield row


def full_network(tables, g, row, scenarios):
    name = g["name"]
    for roads in f.ROADS:
        for label, scheme, opts, extra in full_tests(name):
            sample = (
                f.plan(g, scheme, roads, **opts) if opts else scenarios[roads, scheme]
            )
            d, service, cash, equity = finance.network(row, g, label, sample, **extra)
            tables["networks"].append(d)
            if label not in (*f.schemes(name), "Full operator cost"):
                continue
            tables["network-cash"].extend(
                dict(
                    network=name,
                    roads=roads,
                    scenario=label,
                    year=x["year"],
                    fares_m=x["fares"],
                    commercial_m=x["commercial"],
                    operator_budget_m=(
                        d["bus_cost_m"] * x["cost_index"]
                        if x["year"] > row["build"]
                        else 0
                    ),
                    all_opex_m=x["opex"],
                    renewal_reserve_m=x["reserve"],
                    available_m=x["available"],
                    debt_m=x["debt_service"],
                    equity_flow_m=equity["flows"][x["year"]],
                    signing_flow_m=equity["flows"][0] if x["year"] == 1 else 0,
                )
                for x in cash
            )
            for line in service:
                tables["line-checks"].append(
                    dict(
                        network=name,
                        roads=roads,
                        scenario=label,
                        line=line["line"],
                        allocation=(
                            "station lines" if roads == TRAVEL else "network weights"
                        ),
                        paid_daily=line["daily"] * f.COLLECT,
                        peak=line["peak"],
                        usable=line["usable"],
                        tph=line["tph"],
                        active=line["active"],
                        spare_hourly_capacity=line["usable"] - line["peak"],
                    )
                )


def short_tests(tables, g, case):
    name = g["name"]
    revised = {
        s: reserve_orders.opening(case, s, reserve_system.PREFERRED)
        for s in TRIALS["opening_headways_s"]
    }
    for roads in f.ROADS:
        for fare in TRIALS["opening_fares"]:

            def result(label, scheme, seconds, **options):
                sample = f.plan(g, scheme, roads, fare=fare, **options)
                d, cash = finance.opening(
                    g,
                    case,
                    sample,
                    seconds,
                    revised=revised[seconds] if roads == TRAVEL else None,
                )
                d["scenario"] = label
                return d, cash

            for scheme in f.SCHEMES:
                for seconds in TRIALS["opening_headways_s"]:
                    d, cash = result(scheme, scheme, seconds)
                    tables["openings"].append(d)
                    if seconds == OPENING_SECONDS:
                        tables["opening-cash"].extend(
                            dict(roads=roads, rail_fare=fare, **x) for x in cash
                        )
            for label, args in stress_tests().items():
                scheme = "Walk" if label == "Walk" else "Single"
                d, _ = result(label, scheme, OPENING_SECONDS, **args)
                tables["stress"].append(dict(test=label, **d))
            if roads == TRAVEL:
                for label, terms in transfers().items():
                    sample = f.plan(
                        g,
                        "Single",
                        roads,
                        fare=fare,
                        rail_min=OPENING_SECONDS / 60,
                        transfer=terms,
                    )
                    d, _ = finance.opening(
                        g,
                        case,
                        sample,
                        OPENING_SECONDS,
                        revised=revised[OPENING_SECONDS],
                    )
                    bus = next(iter(sample[1].values()))["connection"]
                    tables["connections"].append(dict(test=label, **d, **bus))


def stage_tests(tables, layouts, orders):
    for roads in f.ROADS:
        locked = None
        priced = (
            reserve_orders.concurrent(orders[:2], reserve_system.PREFERRED)
            if roads == TRAVEL
            else orders
        )
        if roads == TRAVEL:
            central = [f.plan(layouts[name], "Single", roads) for name in ORDERS]
            locked = [x["bank"] for x, _ in finance.phased(priced, layouts, central)]
        for scheme in f.SCHEMES:
            profiles = [f.plan(layouts[name], scheme, roads) for name in ORDERS]
            rows = list(finance.phased(priced, layouts, profiles, locked))
            if locked is None:
                locked = [x["bank"] for x, _ in rows]
            for x, ledger in rows:
                if x["bank"] != locked[ORDERS.index(x["network"])]:
                    raise ValueError("Feeder comparison moved a bank facility")
                tables["stages"].append(x)
                tables["stage-cash"].extend(
                    dict(network=x["network"], roads=roads, plan=scheme, **v)
                    for v in ledger["annual"]
                )


def find(rows, **fields):
    (item,) = [x for x in rows if all(x[k] == v for k, v in fields.items())]
    return item


def execute(root, rows, first, stages, results):
    layouts = {g["name"]: g for g in load(root)}
    indexed = {r["name"]: r for r in rows}
    if set(indexed) != set(FULL) or set(layouts) != set(NAMES):
        raise ValueError("A concession is missing")
    tables = defaultdict(list)
    for name in sorted(layouts):
        g = layouts[name]
        opts = dict(choices(g))
        tables["supply"].extend(c[0] for c in opts.values())
        for roads in f.ROADS:
            tables["stations"].extend(station_rows(g, opts, roads))
            for scheme in f.schemes(name):
                tables["duties"].extend(
                    f.operations(g, roads, scheme, opts[roads, scheme])
                )
        if name in OPENINGS:
            short_tests(tables, g, first["candidate"][name])
        if name in FULL:
            full_network(tables, g, indexed[name], opts)
    stage_tests(tables, layouts, stages["order"])
    company = {}
    for name in FULL:
        a = results[name, "independent"]
        without = results[name, "same demand without minibus cost"]
        if not isclose(a["annual_paid_m"], without["annual_paid_m"]) or not isclose(
            a["opex"] - without["opex"], a["minibus_m"]
        ):
            raise ValueError("Commercial feeder comparison changed passengers")
        trial = find(
            tables["networks"],
            network=name,
            roads=TRAVEL,
            scenario=APPROACH.get(name, "Single"),
        )
        if not isclose(trial["bus_cost_m"], a["minibus_m"]):
            raise ValueError("Station budget not covered")
        company[name] = dict(
            network=name,
            rail_fare=a["ticket"],
            paid=a["annual_paid_m"] * f.M / 365,
            operator_budget_m=a["minibus_m"],
            opex_m=a["opex"],
            working_increment_m=a["minibus_m"]
            * finance.capital.REQUEST["working_months"]
            / 12,
            cover_without=without["min_dscr"],
            cover=a["min_dscr"],
            stations=trial["sites"],
            active=trial["active_sites"],
            allocation=trial["plan"],
            trial_added=trial["new_paid"],
            trial_contribution_m=trial["contribution_m"],
            trial_cover=trial["cover"],
        )
    tables["concessions"].extend(company.values())
    outer = find(tables["networks"], network="Baghdad", roads=TRAVEL, scenario="Outer")
    row = indexed["Baghdad"]
    bid = results["Baghdad", "independent"]
    b, bands = passenger.compare(row, bid, outer)
    tables["baghdad-loads"] = bands
    tables["baghdad-fleet"] = list(passenger.spares(row, bid))
    tables["baghdad-runs"] = list(passenger.rotations(row, bid))
    b["runs"] = len(tables["baghdad-runs"])
    b["km_day"] = bid["annual_train_km"] / 365
    b["mean_on_board"] = b["trips"] * bid["trip_km"] / b["km_day"] / f.O["availability"]
    b["minimum_turn_margin_s"] = min(x["recovery_s"] for x in tables["baghdad-runs"])
    b["share"] = bid["rail_share"]
    b["hours"] = f.P["automation"]["service_hours"]
    first_choice = [
        x
        for x in tables["stations"]
        if x["network"] in FULL and x["roads"] == "Initial" and x["spoke"] == 1
    ]
    counts = dict(
        choices=len(first_choice),
        warnings=sum(bool(r["flags"]) for r in first_choice),
        slow=sum(x["slow_s"] > f.BUS.cycle_min * 60 for x in first_choice),
        longer_stops=sum(
            x["longer_stops_s"] > f.BUS.cycle_min * 60 for x in first_choice
        ),
    )
    for roads in f.ROADS:
        counts[roads] = {
            key: sum(
                x["roads"] == roads and x["network"] in group and bool(x["spoke"])
                for x in tables["stations"]
            )
            for key, group in (("full", FULL), ("all", NAMES))
        }
    policy = dict(
        policy=POLICY,
        terms=dict(
            market=asdict(f.MARKET),
            duty=asdict(f.BUS),
            loads=passenger.LOADS,
            target=passenger.LIMIT,
        ),
        unit=f.unit(),
        baghdad=b,
        counts=counts,
        catchments=digest(SNAPSHOT),
        layouts={
            n: dict(g["revision"], geometry=g["layout_id"]) for n, g in layouts.items()
        },
        operating_approval=False,
        supplier_quotes=False,
        observed_demand=False,
    )
    return tables, policy, layouts


def encode(data):
    return json.dumps(
        data, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()


def geodata(layouts, roads):
    """Each feature retains both the station ID and independent layout."""
    for name, g in layouts.items():
        for k, s in f.services(g, roads).items():
            for r in s["runs"]:
                props = dict(
                    network=name,
                    station=k,
                    spoke=r["round"],
                    roads=roads,
                    line_ids=s["lines"],
                    join_m=r["station_join_m"],
                    outward_m=r["road_m"],
                    return_m=r.get("return_m"),
                    people=r["people"],
                    flags=r["flags"],
                    layout=g["layout_id"],
                )
                yield dict(
                    type="Feature",
                    properties=props,
                    geometry=(
                        dict(
                            type="MultiLineString",
                            coordinates=[r["path"], r["return_path"]],
                        )
                        if roads == TRAVEL
                        else dict(type="LineString", coordinates=r["path"])
                    ),
                )


def csv_bytes(data):
    fields = list(data[0])
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in data:
        if row.keys() != data[0].keys():
            raise ValueError("Unequal columns in " + str(fields))
        writer.writerow(
            {k: round(v, 9) if type(v) is float else v for k, v in row.items()}
        )
    return stream.getvalue().encode()


def write(folder, tables, policy, layouts):
    """Publish the small working tables and one reproducible offline GIS kit."""
    folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(folder / PACKAGE, "w") as archive:

        def add(name, data):
            entry = zipfile.ZipInfo(name, date_time=(2026, 12, 29, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)

        for name, rows in tables.items():
            csv_data = csv_bytes(rows)
            if not name.endswith("-cash"):
                (folder / (name + ".csv")).write_bytes(csv_data)
            add("tables/" + name + ".csv", csv_data)
        for roads in f.ROADS:
            data = encode(
                dict(
                    type="FeatureCollection",
                    attribution=LICENCE,
                    features=list(geodata(layouts, roads)),
                )
            )
            add("returns.geojson" if roads == TRAVEL else "spokes.geojson", data)
        for name, data in layouts.items():
            add("geo/" + name + ".json", encode(data))
        for p in (
            CODE,
            SPEC,
            *sorted(HERE.glob("feeder*.py")),
            HERE / "baghdad_passengers.py",
            HERE / "mobility.py",
            HERE / "independent.py",
            HERE / "stage_orders.py",
            HERE / "raises.py",
            *sorted(HERE.glob("reserve*.py")),
            *(
                HERE / item
                for item in (
                    "installation.toml",
                    "installation.py",
                    "industrial.toml",
                    "industrial.py",
                    "parallel.py",
                    "commercial-delivery.toml",
                    "delivery.toml",
                    "plan.toml",
                    "energy.toml",
                    "local-production.toml",
                )
            ),
            ROOT / "engineering/operating-reserves.toml",
            ROOT / "engineering/operating_reserves.py",
        ):
            add("source/" + p.relative_to(ROOT).as_posix(), p.read_bytes())
        summary = (
            json.dumps(
                dict(policy, tables={k: len(v) for k, v in tables.items()}),
                ensure_ascii=False,
                sort_keys=True,
                allow_nan=False,
                indent=2,
            )
            + "\n"
        )
        (folder / "basis.json").write_text(summary)
        add("basis.json", summary)
        add("README.md", (folder / "README.md").read_bytes())


def publish(root, rows, first, stages, results, sources):
    from . import feeder_reader, feeder_pages

    folder = root / "Feeders"
    folder.mkdir(exist_ok=True)
    tables, policy, layouts = execute(root, rows, first, stages, results)
    feeder_reader.write(folder, tables, policy, layouts)
    write(folder, tables, policy, layouts)
    visual(folder, tables, policy, layouts, sources)
    feeder_pages.render(folder, tables, policy, layouts, sources)
    sources.update((SPEC, SNAPSHOT, CODE, TEMPLATE, SCRIPT))
    return tables, policy, layouts


def city_layer(name, sources):
    from .basemap import contexts, parts

    seen = set()
    records = defaultdict(list)
    places = []
    for layer in contexts(name, sources):
        for item in layer["places"]:
            p = item["properties"]
            label = p.get("name:en") or p.get("name")
            if not label or label in seen:
                continue
            seen.add(label)
            places.append(
                (p.get("population", 0) or 0, label, item["geometry"]["coordinates"])
            )
        for kind in ("landuse", "water", "roads"):
            for item in layer[kind]:
                for group, closed in parts(item["geometry"]):
                    for path in group:
                        points = []
                        for lon, lat in path:
                            point = [round(lon, 5), round(lat, 5)]
                            if not points or point != points[-1]:
                                points.append(point)
                        if len(points) > 1:
                            records[kind + ("Area" if closed else "")].append(points)
    records["places"] = [[label, p] for _, label, p in sorted(places, reverse=True)]
    return records


def database(tables, policy, layouts, sources):
    from .inputs import study

    other = (*OPENINGS, *ORDERS)
    layers = {name: city_layer(name, sources) for name in FULL}
    db = {}
    for name in ("Baghdad", *other, *sorted(set(FULL) - {"Baghdad"})):
        g = layouts[name]
        city = "Baghdad" if name in other else name
        names = study(city)["geography"]["cases"]["extended"]["net"]["stations"]
        sites = {}
        for k, site in g["sites"].items():
            sites[k] = dict(
                site,
                priority=city == "Baghdad" and f.outer(site),
                label=names.get(k, {}).get("name") or k,
            )
        short = name in OPENINGS
        entries = tables[
            "openings" if short else "stages" if name in ORDERS else "networks"
        ]
        finance = []
        for x in entries:
            if x["network"] != name:
                continue
            if name in FULL and x["scenario"] not in (
                *f.schemes(name),
                "Full operator cost",
            ):
                continue
            if short and x["headway"] != OPENING_SECONDS:
                continue
            finance.append(
                {
                    k: x[k]
                    for k in (
                        "roads",
                        "plan",
                        "paid_total",
                        "scenario",
                        "cover",
                        "irr",
                        "lead_irr",
                        "funded_screen",
                        "rail_fare",
                        "through_opening_m",
                        "addition_funding_m",
                        "peak_ratio",
                        "capacity",
                        "outside_m",
                        "fleet",
                        "new_paid",
                        "operator_cost_m",
                    )
                    if k in x
                }
            )
        db[name] = dict(
            city=city,
            sites=sites,
            rail=g["rail"],
            schemes=f.schemes(name),
            finance=finance,
            short=short,
            order=name in ORDERS,
            near=g["near"],
            far=g["far"],
        )
    return dict(
        cities=layers,
        layouts=db,
        unit=policy["unit"],
        terms=policy["terms"],
        headway=OPENING_SECONDS,
        max_duties=f.DUTY["max_duties"],
        policy=dict(
            coverage=f.P["coverage"],
            radius=f.DUTY["priority_radius_km"],
            walk_share=f.DEMAND["walk_share"],
            cycle=f.CYCLE,
        ),
        company={x["network"]: x for x in tables["concessions"]},
    )


def visual(folder, tables, policy, layouts, sources):
    import gzip
    from base64 import b64encode

    site = database(tables, policy, layouts, sources)
    packed = b64encode(gzip.compress(encode(site), compresslevel=6, mtime=0)).decode()
    template = TEMPLATE.read_text()
    if (
        template.count("__APP__") != 1
        or template.count("__DATA__") != 1
        or "</script" in SCRIPT.read_text().lower()
    ):
        raise ValueError("Invalid planner template")
    (folder / "Iraq_Feeder_Planner.html").write_text(
        template.replace("__DATA__", packed).replace("__APP__", SCRIPT.read_text())
    )
