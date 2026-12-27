"""Use chainage, not system length, to screen candidate high street sites."""

import csv, json
from collections import defaultdict
from .inputs import IQ, ROOT, market
from .regional import CITIES
from .finance import P

C = P["commercial"]


def clear_runs(start, end, excluded):
    for left, right in sorted(excluded):
        if left >= end:
            break
        if start < left:
            yield start, left
        start = max(start, right)
    if start < end:
        yield start, end


def city(name, files):
    exclusions = defaultdict(list)
    lines = []
    runs = []

    def station(line, m):
        pad = C["station_buffer_m"]
        exclusions[line].append((m - pad, m + pad))

    if name == "Baghdad":
        path = ROOT / "cities/Baghdad/metropolitan-network.json"
        files.add(path)
        b = json.loads(path.read_bytes())
        for key, line in b["network"]["lines"].items():
            for m in line["station_chainage_km"].values():
                station(key, m * 1000)
            runs.append((key, 0, line["one_way_km"] * 1000))
            s = b["cost"]["service"]["rolling_stock_lines"][key]
            lines.append(
                (
                    key,
                    s["route_km"],
                    4000,
                    18,
                    365,
                    s["station_calls"] - int(not line["loop"]),
                )
            )
        for wet in b["civil"]["quantities"]["water_screen"]["route_intervals"]:
            exclusions[wet["line"]].append(
                (wet["from_km"] * 1000 - 100, wet["to_km"] * 1000 + 100)
            )
    else:
        folder = IQ / name / "engineering/outline"
        files.update([folder / "summary.json", folder / "stations.csv"])
        d = json.loads((folder / "summary.json").read_bytes())
        with (folder / "stations.csv").open() as f:
            for row in csv.DictReader(f):
                if row["atlas_packet_id"] != d["source_ids"]["atlas_packet_id"]:
                    raise ValueError(name)
                station(row["line_id"], float(row["chainage_m"]))
        for x in d["lines"]:
            lines.append(
                (
                    x["line_id"],
                    x["route_km"],
                    x["peak_demand_pphpd"],
                    x["operating_hours_per_day"],
                    x["operating_days_per_year"],
                    x["operational_station_complexes"] - int(x["shape"] == "radial"),
                )
            )
        for run in d["delivery"]["civil_quantities"]["runs"]:
            if run["class"] == "elevated" and not run["assumed"]:
                runs.append((run["line_id"], run["from_m"], run["to_m"]))
    # A loop's zero chainage and final metre meet. Carry exclusions across the seam.
    for key, km, peak, span, days, gaps in lines:
        loop = (
            b["network"]["lines"][key]["loop"]
            if name == "Baghdad"
            else next(x["shape"] != "radial" for x in d["lines"] if x["line_id"] == key)
        )
        if loop:
            full = km * 1000
            for left, right in list(exclusions[key]):
                if left < 0:
                    exclusions[key].append((full + left, full + right))
                if right > full:
                    exclusions[key].append((left - full, right - full))
    strips = []
    for key, start, end in runs:
        for a, b in clear_runs(start, end, exclusions[key]):
            count = int((b - a) // C["block_m"])
            if count:
                strips.append(
                    dict(
                        city=name,
                        line=key,
                        start_m=a,
                        end_m=a + count * C["block_m"],
                        blocks=count,
                    )
                )
    return lines, strips


def prepare(rows, detail, files):
    from math import isclose
    from .mobility import prepare_travel

    prepare_travel(rows, detail, files)

    cities = {
        r["name"]: city(r["name"], files) for r in rows if r["name"] != "Mid-Euphrates"
    }
    for r in rows:
        name = r["name"]
        if name == "Mid-Euphrates":
            lines = [x for n in CITIES for x in cities[n][0]]
            strips = [x for n in CITIES for x in cities[n][1]]
            lines.extend(
                (x["line"], x["km"], 800, 18, 365, len(x["legs_km"]))
                for x in detail["routes"]
            )
        else:
            lines, strips = cities[name]
        samples = []
        for key, km, peak, span, days, gaps in lines:
            d = market([(peak, peak, span, days, gaps)])
            samples.append((d["trips"], d["intervals"], d["intervals"] * km / gaps))
        trips, intervals, pkm = map(sum, zip(*samples))
        if (
            not isclose(trips, r["trips"])
            or not isclose(intervals, r["intervals"])
            or not isclose(sum(x[1] for x in lines), r["km"], rel_tol=1e-5)
        ):
            raise ValueError(
                (
                    name,
                    trips,
                    r["trips"],
                    intervals,
                    r["intervals"],
                    sum(x[1] for x in lines),
                    r["km"],
                )
            )
        r["trip_km"] = pkm / trips
        r["markets"] = [dict(trips=t, stops=s / t, km=k / t) for t, s, k in samples]
        if name == "Mid-Euphrates":
            groups = [n for n in CITIES for _ in cities[n][0]] + ["Connectors"] * len(
                detail["routes"]
            )
            for m, group in zip(r["markets"], groups, strict=True):
                m["group"] = group
        r["strips"] = strips
        r["blocks"] = int(sum(x["blocks"] for x in strips) * C["usable_share"])
