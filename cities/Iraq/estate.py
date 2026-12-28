"""Use chainage, not system length, to screen candidate high street sites."""

from .inputs import study, market
from .evaluation import source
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
    files.add(source(name))
    d = study(name)
    active = d["geography"]["cases"]["extended"]
    return opportunities(name, active, d["systems"]["service"])


def opportunities(name, active, s):
    exclusions = {}
    lines = []
    runs = []
    for key, line in active["net"]["lines"].items():
        p = active["profile"][key]
        pad = C["station_buffer_m"]
        full = line["one_way_km"] * 1000
        blocked = [
            (x * 1000 - pad, x * 1000 + pad)
            for x in line["station_chainage_km"].values()
        ]
        # Reserves along chainage for every mapped conflict. The fixed 30%
        # market trial applies only to blocks left after these exclusions.
        major = {"T", "arterial", "new-track"}
        wet = C["water_clearance_m"]
        blocked.extend((a - wet, b + wet) for a, b in p["wet_m"] + p["bridges_m"])
        for a, b, tag, _, _ in p["observations"]:
            space = (
                wet
                if tag == "W"
                else C["major_clearance_m"] if tag in major else C["site_clearance_m"]
            )
            blocked.append((a - space, b + space))
        if line["loop"]:
            for a, b in list(blocked):
                if a < 0:
                    blocked.append((a + full, b + full))
                if b > full:
                    blocked.append((a - full, b - full))
        exclusions[key] = list(set(blocked))
        runs.extend(
            (key, item["start_m"], item["end_m"])
            for item in p["runs"]
            if item["kind"] == "elevated"
        )
        row = s["rolling_stock_lines"][key]
        lines.append(
            (
                key,
                row["route_km"],
                4000,
                s["operating_hours_day"],
                365,
                row["station_calls"] - int(not line["loop"]),
            )
        )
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

    for r in rows:
        name = r["name"]
        lines, strips = city(name, files)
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
        r["strips"] = strips
        r["blocks"] = int(sum(x["blocks"] for x in strips) * C["usable_share"])
