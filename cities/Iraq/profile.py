"""Place the suburban formation, bridge holds and ramps on measured chainage.

The screen assumes an exclusive two-track reservation and no public level
crossings. Each intersecting street is retained for a grade-separation study.
Neither blank cartography nor a budget provision establishes vacant land.
"""

from collections import Counter
from itertools import pairwise
from math import ceil
import numpy as np
import shapely as sh
from engineering.outline.city_civil import DEFAULTS
from .survey import PARAM

P = PARAM["civil"]
D = P["rise_m"] / P["gradient"] + P["easing_m"]
ROADS = {
    "foot": 1,
    "street": P["street_packages"],
    "arterial": P["arterial_packages"],
    "T": P["rail_packages"],
    "new-track": P["rail_packages"],
}


def union(rows, end):
    result = []
    for left, right in sorted(rows, key=lambda x: tuple(x)):
        a = max(0.0, left)
        b = min(end, right)
        if b - a < 1e-5:
            continue
        if result and result[-1][1] >= a - 1e-5:
            result[-1][1] = max(b, result[-1][1])
        else:
            result.append([a, b])
    return result


def complement(rows, end):
    prev = 0.0
    for a, b in union(rows, end):
        if a - prev > 1e-5:
            yield prev, a
        prev = b
    if end - prev > 1e-5:
        yield prev, end


def pieces(geom):
    if geom.is_empty:
        return
    if hasattr(geom, "geoms"):
        for part in geom.geoms:
            yield from pieces(part)
    else:
        yield geom


def locate(path, geom):
    for part in pieces(path.intersection(geom)):
        if part.geom_type == "Point":
            at = path.project(part)
            yield at, at
        elif part.geom_type == "LineString":
            values = [path.project(sh.Point(part.coords[j])) for j in (0, -1)]
            a, b = sorted(values)
            if b - a > part.length + 0.01 and path.is_closed:
                yield 0, a
                yield b, path.length
            else:
                yield a, b


def inspect(g, code, path, paths):
    hits = []
    for j in sorted(
        g.index.query(path, predicate="dwithin", distance=P["footprint_half_width_m"])
    ):
        tag, key, kind = g.features[j]
        if tag == "L":
            continue
        shape = g.index.geometries[j]
        if tag == "B":
            shape = shape.buffer(P["footprint_half_width_m"])
        for a, b in locate(path, shape):
            hits.append([round(a, 3), round(b, 3), tag, key, kind])
    for key, other in paths.items():
        if key != code:
            for a, b in locate(path, other):
                hits.append([a, b, "new-track", key, "rail"])
    return sorted(hits)


def clusters(hits, a, b):
    """Group split carriageways only within a bounded crossing footprint."""
    rows = []
    for x, y, tag, ref, kind in hits:
        if tag not in ROADS or x > b or y < a:
            continue
        count = ROADS[tag]
        if (
            not rows
            or x - rows[-1]["at_m"] > P["crossing_cluster_m"]
            or (tag == "new-track") != ("new-track" in rows[-1]["tags"])
        ):
            rows.append(
                dict(at_m=max(a, x), packages=count, tags=[tag], features=[ref])
            )
        else:
            last = rows[-1]
            last["packages"] = max(last["packages"], count)
            last["tags"].append(tag)
            last["features"].append(ref)
    return rows


def ground_windows(fixed, stations, length):
    """Shift both approaches outward until each complete slope is clear of platforms."""

    def shift(a, b, origin, sign):
        if abs(a - origin) < 0.001:
            return a
        for _ in range(len(stations) + 1):
            stop = [
                s
                for s in stations
                if -P["platform_reserve_m"]
                < (s - a) * sign
                < D + P["platform_reserve_m"]
            ]
            if not stop:
                return a
            a = (max(stop) if sign > 0 else min(stop)) + sign * (
                P["platform_reserve_m"] + 0.01
            )
            if (b - a) * sign <= 0:
                return a
        raise ValueError("Unable to place grade transition")

    for a, b in complement(fixed, length):
        left = shift(a, b, 0.0, 1)
        right = shift(b, a, length, -1)
        low = left + (D if left > 0.001 else 0)
        high = right - (D if length - right > 0.001 else 0)
        if high - low >= P["min_ground_run_m"]:
            yield left, low, high, right


def layout(g, net, boundary):
    paths = {k: sh.LineString(g.xy(l["geometry"])) for k, l in net["lines"].items()}
    result = {}
    for code, l in net["lines"].items():
        trace = paths[code]
        length = trace.length
        stations = [l["station_chainage_km"][s] * 1000 for s in l["station_ids"]]
        hits = inspect(g, code, trace, paths)
        inside = (
            union(locate(trace, boundary), length) if not l["loop"] else [[0, length]]
        )
        fixed = list(inside)
        wet = []
        bridges = []
        for a, b, kind, key, sub in hits:
            if kind == "W":
                wet.append((a - P["water_buffer_m"], b + P["water_buffer_m"]))
                if b - a > 60 or sub in ("river", "riverbank", "reservoir", "lake"):
                    gap = max(P["water_buffer_m"], (80 - (b - a)) / 2)
                    bridges.append((a - gap, b + gap))
            if kind in ("B", "new-track") or b - a > 45 and kind in ROADS:
                # Avoid placing continuous, ground-level track on buildings or along roads.
                fixed.append((a - 70, b + 70))
        for x, site in zip(stations, l["station_ids"], strict=True):
            point = g.xy(net["stations"][site]["coordinates"])
            if (
                len(net["stations"][site]["lines"]) > 1
                or g.heat(point) >= P["constrained_site_population_1km"]
                or site == "Airport-00"
            ):
                fixed.append(
                    (
                        x - P["constrained_site_radius_m"],
                        x + P["constrained_site_radius_m"],
                    )
                )
        spans = union(bridges, length)
        fixed += spans
        special = []
        for a, lo, hi, b in ground_windows(fixed, stations, length):
            # Do not turn dense groups of streets into a string of new overpasses.
            # Keep those approaches on structure when the crossing works alone
            # would consume most of a typical elevated civil package.
            crossings = clusters(hits, a, b)
            if (
                sum(x["packages"] for x in crossings)
                * DEFAULTS["at_grade_protected_crossing_usd"][1]
                > (b - a) * P["crossing_budget_usd_metre"]
            ):
                continue
            if lo > a:
                special.append((a, lo, "ramp"))
            special.append((lo, hi, "ground"))
            if b > hi:
                special.append((hi, b, "ramp"))
        hard = union(((a, b) for a, b, k in special), length)
        deck = list(complement(hard, length))
        profile = sorted(special + [(a, b, "elevated") for a, b in deck])
        if not profile or abs(sum(b - a for a, b, _ in profile) - length) > 0.001:
            raise ValueError("Profile mismatch " + code)
        ground_sites = [
            s
            for s, x in zip(l["station_ids"], stations, strict=True)
            if any(
                a <= x + 0.001 and x <= b + 0.001 and k == "ground"
                for a, b, k in profile
            )
        ]
        if any(len(net["stations"][s]["lines"]) > 1 for s in ground_sites):
            raise ValueError("Transfer must stay elevated")
        # A crossing is a structure, not a passenger transfer. Interchanges
        # already carry platform and transfer allowances on their own sites.
        flyovers = []
        for a, b, kind, other, _ in hits:
            if kind != "new-track":
                continue
            if any(
                other in net["stations"][key]["lines"] and abs(km * 1000 - a) < 0.5
                for key, km in l["station_chainage_km"].items()
            ):
                continue
            flyovers.append(dict(other=other, at_m=a, charge=code < other))
        result[code] = dict(
            flyovers=flyovers,
            candidate=net["candidate_id"],
            line=code,
            ground_sites=ground_sites,
            suburban_m=length - sum(b - a for a, b in inside),
            urban_intervals_m=inside,
            wet_m=union(wet, length),
            bridges_m=spans,
            runs=[dict(start_m=a, end_m=b, kind=k) for a, b, k in profile],
            observations=hits,
            counts=dict(Counter(x[2] for x in hits)),
            crossings=[z for a, b in hard for z in clusters(hits, a, b)],
        )
    # A transfer may serve multiple lines. Carry each path once only.
    from .urban import SPEC
    from .survey import REGION, CITIES

    if g.name in (REGION, *CITIES):
        for site, way in SPEC["paths"].items():
            if site not in net["stations"]:
                continue
            station = net["stations"][site]
            target = next(t for t in g.places if t["id"] == way)
            distance = float(
                np.linalg.norm(g.xy(station["coordinates"]) - target["xy"])
            )
            owner = station["lines"][0]
            result[owner].setdefault("paths", []).append(
                dict(
                    station=site,
                    label=station["name"],
                    destination=target["label"],
                    osm=way,
                    coordinates=g.ll(target["xy"]),
                    gap_m=round(distance, 2),
                    budget_m=ceil(distance * SPEC["connections"]["alignment_factor"]),
                )
            )
    return result


def elevated(profile):
    return {
        k: {
            **v,
            "runs": [dict(start_m=0.0, end_m=v["runs"][-1]["end_m"], kind="elevated")],
            "crossings": [],
            "ground_sites": [],
        }
        for k, v in profile.items()
    }


def quantities(profile):
    q = Counter()
    for p in profile.values():
        q["suburban_m"] += p["suburban_m"]
        wet = p["wet_m"]
        for run in p["runs"]:
            key = run["kind"]
            length = run["end_m"] - run["start_m"]
            q[key + "_m"] += length
            if key == "ramp":
                q["ramps"] += 1
            if key == "ground":
                q["ground_runs"] += 1
                q["ground_culverts"] += sum(
                    b > run["start_m"] and a < run["end_m"] for a, b in wet
                )
                q["minimum_access_packages"] += ceil(
                    length / DEFAULTS["at_grade_protected_crossing_spacing_m"]
                )
        q["ground_sites"] += len(p["ground_sites"])
        q["additional_paths"] += len(p.get("paths", []))
        q["access_path_m"] += sum(x["budget_m"] for x in p.get("paths", []))
        for a, b in union(
            [(r["start_m"], r["end_m"]) for r in p["runs"] if r["kind"] != "elevated"],
            p["runs"][-1]["end_m"],
        ):
            length = sum(
                r["end_m"] - r["start_m"]
                for r in p["runs"]
                if r["kind"] == "ground" and a <= r["start_m"] < b
            )
            minimum = ceil(length / DEFAULTS["at_grade_protected_crossing_spacing_m"])
            q["access_packages"] += max(
                minimum,
                sum(x["packages"] for x in p["crossings"] if a <= x["at_m"] <= b),
            )
        q["mapped_crossings"] += len(p["crossings"])
        q["mapped_access_packages"] += sum(x["packages"] for x in p["crossings"])
        q["flyovers"] += sum(x["charge"] for x in p["flyovers"])
        covered = p["bridges_m"] + [
            (r["start_m"], r["end_m"]) for r in p["runs"] if r["kind"] == "ground"
        ]
        q["minor_water_deck"] += sum(
            not any(r > a and l < b for l, r in covered) for a, b in p["wet_m"]
        )
        q["major_bridges"] += len(p["bridges_m"])
        q["bridge_m"] += sum(b - a for a, b in p["bridges_m"])
        q["bridge_supports"] += sum(ceil((b - a) / 20) + 1 for a, b in p["bridges_m"])
    q["ground_concrete_m3"] = (
        q["ground_m"] * DEFAULTS["at_grade_concrete_m3_per_route_m"]
    )
    q["ground_earth_m3"] = q["ground_m"] * DEFAULTS["at_grade_formation_m3_per_route_m"]
    q["ground_rebar_t"] = q["ground_concrete_m3"] * P["ground_rebar_t_per_m3"]
    q["fencing_m"] = 2 * q["ground_m"]
    return q
