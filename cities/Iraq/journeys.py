"""Peak walk–rail–walk comparisons on the retained Baghdad concession.

The numerical core uses the standard library. Pass the verified Baghdad study, both
current five-minute orders, and load(path) for the retained walks. Models
elapsed time for random arrivals. Timetabled connections need separate proof.
"""

from collections import Counter, defaultdict
from hashlib import sha256
import gzip
from heapq import heappush, heappop
from itertools import pairwise
import json
from math import fsum, hypot, isclose, isfinite
from pathlib import Path

SNAPSHOT = Path(__file__).with_name("data") / "journey-walks.json.gz"
METHOD = "baghdad-passenger-clock/1"
HEADWAY = 300
CUTS = (30, 45, 60)
PHASE = ("M09", "T01", "T02", "T03")
CASES = {
    "two": ("M09", "T03"),
    "three": ("M09", "M15", "T03"),
    "phase1": PHASE,
    "full": (*PHASE, "M15", "M16", "T04", "U01"),
}
ORIGINS = {
    "abu_ghraib": "n4381386254",
    "al_adil": "n11527453132",
    "al_kadhimiya": "n12044401993",
}
EXAMPLES = {
    "medical_city": ("abu_ghraib", "n997416381"),
    "medicine": ("abu_ghraib", "w1506933627"),
    "airport": ("al_adil", "w28647537"),
    "theatre": ("al_kadhimiya", "w85932455"),
}


NETWORKS = {
    "two": "TwoLines",
    "three": "ThreeLines",
    "phase1": "Order1",
    "full": "Order2",
}


def stage_walks():
    """Read the checked project reviews once. No raw geographic layers required."""
    from cities.Iraq import stage_access

    smaller = stage_access.smaller_reviews()
    first, full = stage_access.load()[:2]
    return {**smaller, "Order1": first, "Order2": full}


def _id(value):
    return sha256(
        (
            json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
            + "\n"
        ).encode()
    ).hexdigest()


def _without(row, key):
    return {k: v for k, v in row.items() if k != key}


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _number(x, lo, hi):
    return type(x) in (float, int) and isfinite(x) and lo <= x <= hi


def load(path=SNAPSHOT):
    """Read a compact snapshot. assess also checks its binding to the study."""
    data = json.loads(gzip.decompress(Path(path).read_bytes()))
    _require(
        data["snapshot_id"] == _id(_without(data, "snapshot_id")),
        "Journey snapshot digest",
    )
    source = Path(__file__).with_name("journey_geography.py")
    _require(
        data["basis"]["refresh_sha256"] == sha256(source.read_bytes()).hexdigest(),
        "Rebuild the journey snapshot after changing its extractor",
    )
    return data


def _candidate(lines, codes):
    # Same identity as corridors.route_id without loading the numerical stack.
    return (
        "iraq-route-"
        + _id(
            {
                k: {
                    f: lines[k][f]
                    for f in ("geometry", "station_ids", "loop", "station_chainage_km")
                }
                for k in codes
            }
        )[:18]
    )


def _binding(study, snapshot):
    _require(
        study["name"] == "Baghdad"
        and study["study_id"] == _id(_without(study, "study_id")),
        "Unverified Baghdad study",
    )
    active = study["geography"]["cases"]["extended"]
    net = active["net"]
    lines, sites = net["lines"], net["stations"]
    source = snapshot["basis"]
    _require(
        snapshot["schema"] == "baghdad-journey-walks/1"
        and snapshot["snapshot_id"] == _id(_without(snapshot, "snapshot_id")),
        "Journey snapshot identity",
    )
    _require(
        set(lines) == set(CASES["full"])
        and _candidate(lines, lines)
        == source["candidate"]
        == net["candidate_id"]
        == study["systems"]["candidate_id"]
        and source["study_id"] == study["study_id"]
        and source["scale"] == study["geography"]["scale"]
        and source["access"] == study["inputs"]["access"]
        and source["osm_sha256"] == study["inputs"]["inputs"]["osm_sha256"]
        and source["extractor_sha256"]
        == study["source_sha256"]["cities/Iraq/survey.py"]
        and source["geography_sha256"]
        == study["source_sha256"]["cities/Iraq/geography.py"],
        "Street or network source mismatch",
    )
    seq = defaultdict(set)
    sx, sy = source["scale"]
    for code, line in lines.items():
        points = line["geometry"]
        metres = {tuple(points[0]): 0.0}
        distance = 0.0
        for (x, y), (u, v) in pairwise(points):
            distance += hypot((u - x) * sx, (v - y) * sy)
            metres.setdefault((u, v), distance)
        _require(
            (points[0] == points[-1]) == line["loop"]
            and abs(distance - 1000 * line["one_way_km"]) < 0.001,
            "Mapped length " + code,
        )
        for site in line["station_ids"]:
            seq[site].add(code)
            pos = tuple(sites[site]["coordinates"])
            _require(
                pos in metres
                and abs(metres[pos] - line["station_chainage_km"][site] * 1000) < 0.001,
                "Station chainage " + site,
            )
    _require(
        dict(seq) == {s: set(v["lines"]) for s, v in sites.items()}
        and all(s == v["id"] for s, v in sites.items()),
        "Station membership",
    )
    shared = {s: v for s, v in seq.items() if len(v) > 1}
    _require(
        len(net["transfers"]) == len(shared)
        and {
            r["id"]: set(r["lines"])
            for r in net["transfers"]
            if r["station_ids"] == [r["id"]]
        }
        == shared,
        "Only shared physical stations can be used as interchanges",
    )
    dest = snapshot["destinations"]
    access = active["access"]
    origins = snapshot["origins"]
    _require(
        len(dest) == access["mapped"]
        and set(snapshot["direct"]) == set(origins) == set(ORIGINS.values())
        and set(dest).isdisjoint(origins)
        and Counter(k for k, v in dest.values() if v) == access["by_use"],
        "Destination universe",
    )
    cap = source["access"]["walk_m"]
    _require(
        all(
            s in sites and _number(m, 0, cap)
            for links in (*origins.values(), *(v[1] for v in dest.values()))
            for s, m in links.items()
        ),
        "Invalid station walk",
    )
    _require(
        all(
            k in dest and _number(m, 0, source["direct_m"])
            for links in snapshot["direct"].values()
            for k, m in links.items()
        ),
        "Invalid walking-only path",
    )
    for key in (*origins, *(r[1] for r in EXAMPLES.values())):
        marker = snapshot["markers"][key]
        paths = marker["paths"]
        links = origins[key] if key in origins else dest[key][1]
        _require(
            marker["id"] == key
            and links
            and links == {s: p["total_m"] for s, p in paths.items()},
            "Example walks " + key,
        )
        for p in paths.values():
            _require(
                all(
                    _number(p[v], 0, source["access"]["street_join_m"])
                    for v in ("marker_join_m", "station_join_m")
                )
                and _number(p["street_m"], 0, cap)
                and isclose(
                    p["marker_join_m"] + p["street_m"] + p["station_join_m"],
                    p["total_m"],
                    abs_tol=1e-7,
                ),
                "Walk components " + key,
            )
    return net


def _timings(study, orders, net):
    """Use the stage dwell on the same per-interval speed screen as reserve_vehicle."""
    full = CASES["full"]
    service = study["systems"]["service"]
    lines = net["lines"]
    _require(
        len(orders) == 2 and service["speed_cap_kmh"] == 72,
        "Expected the two five-minute orders",
    )
    clocks = {}
    for o, codes in zip(orders, (PHASE, full), strict=True):
        sites = set().union(*(set(lines[k]["station_ids"]) for k in codes))
        supply = o["delivery"]["supply"]
        _require(
            o["interval"] == HEADWAY
            and set(o["codes"]) == set(supply["lines"]) == set(codes)
            and len(o["codes"]) == len(codes)
            and o["candidate"] == _candidate(lines, codes)
            and o["sites"] == len(sites)
            and supply["name"] == "Baghdad"
            and isclose(
                o["km"], fsum(lines[c]["one_way_km"] for c in codes), abs_tol=1e-6
            ),
            "Unmatched order or headway",
        )
        for k in codes:
            v = lines[k]
            ids = v["station_ids"]
            km = [v["station_chainage_km"][s] for s in ids]
            if v["loop"]:
                km.append(v["one_way_km"])
            r = service["rolling_stock_lines"][k]
            duty = supply["lines"][k]
            run = r["speed_screen"]["leg_seconds"]
            dwell = duty["dwell_s"]
            _require(
                supply["frequencies"][k][0] * HEADWAY == 3600
                and len(set(ids)) == len(ids) == r["station_calls"]
                and km[0] == 0
                and isclose(km[-1], v["one_way_km"])
                and isclose(km[-1], r["route_km"])
                and len(run) == len(km) - 1
                and all(
                    a < b
                    and isfinite(t)
                    and t >= 3600 * (b - a) / service["speed_cap_kmh"] - 1e-5
                    for (a, b), t in zip(pairwise(km), run)
                ),
                "Interval coverage " + k,
            )
            _require(
                _number(dwell, 1, HEADWAY)
                and duty["reduced_power_clear"]
                and set(duty["stations"]) <= set(ids),
                "Invalid dwell or station roster " + k,
            )
            intermediate = len(ids) if v["loop"] else len(ids) - 2
            travel = fsum(run) + dwell * intermediate
            cycle = (
                travel if v["loop"] else 2 * (travel + service["terminal_turnback_s"])
            )
            _require(
                isclose(cycle, duty["circulation_s"], rel_tol=0, abs_tol=1e-6)
                and isclose(
                    fsum(run) + r["dwell_s"] * intermediate,
                    r["one_direction_running_and_dwell_s"],
                    rel_tol=0,
                    abs_tol=1e-6,
                ),
                "Inconsistent running and dwell on " + k,
            )
            timing = (run, dwell)
            _require(
                k not in clocks or clocks[k] == timing,
                "Different clocks on shared line " + k,
            )
            clocks[k] = timing
    return clocks


def _rides(code, line, clock, board):
    """Each edge is one passenger ride from departure to arrival on a train.

    Passengers pay dwell only at intervening stops. Reverse travel uses
    the same physical interval, including the last-to-first ring interval.
    """
    run, dwell = clock
    seq = line["station_ids"]
    start = seq.index(board)
    loop = line["loop"]
    km = line["station_chainage_km"]
    if loop:
        area2 = fsum(x * b - y * a for (x, y), (a, b) in pairwise(line["geometry"]))
        _require(
            area2 != 0 and line["geometry"][0] == line["geometry"][-1],
            "Open ring " + code,
        )
    for sign in (1, -1):
        direction = (
            ("counterclockwise" if area2 * sign > 0 else "clockwise")
            if loop
            else ("increasing" if sign > 0 else "decreasing")
        )
        path = [board]
        seconds = 0.0
        for step in range(1, len(seq)):
            pos = start + step * sign
            if not loop and not 0 <= pos < len(seq):
                break
            i = pos % len(seq)
            path.append(seq[i])
            seconds += run[(i - 1) % len(seq) if sign == 1 else i]
            distance = sign * (km[seq[i]] - km[board])
            if distance < 0:
                distance += line["one_way_km"]
            yield dict(
                line=code,
                direction=direction,
                toward=path[1] if loop else seq[-1 if sign == 1 else 0],
                board_km=km[board],
                alight_km=km[seq[i]],
                board=board,
                alight=seq[i],
                stops=path.copy(),
                km=distance,
                running_s=seconds,
                intermediate_stops=step - 1,
                dwell_s=(step - 1) * dwell,
            )


def _arrivals(net, codes, clocks, entry, trial):
    # State includes the line used. Continuing on a train is covered by
    # longer ride edges. Only a change of trains incurs a new wait.
    v = trial["walk_m_s"]
    gate = trial["station_access_s"]
    wait = trial["expected_wait_s"]
    best = {}
    queue = []
    paths = {}
    arrivals = {}
    for s, m in sorted(entry.items()):
        if not set(net["stations"][s]["lines"]).intersection(codes):
            continue
        at = m / v + gate
        best[s, ""] = at
        paths[s, ""] = ()
        heappush(queue, (at, s, ""))
    while queue:
        at, s, prev = heappop(queue)
        if at > best[s, prev]:
            continue
        path = paths[s, prev]
        if prev:
            arrivals.setdefault(s, (at, path))
        for code in sorted(
            set(net["stations"][s]["lines"]).intersection(codes) - {prev}
        ):
            depart = at + wait + (trial["transfer_walk_s"] if prev else 0)
            for leg in _rides(code, net["lines"][code], clocks[code], s):
                dest = leg["alight"]
                if path and dest == path[0]["board"]:
                    continue
                t = depart + leg["running_s"] + leg["dwell_s"]
                if t < best.get((dest, code), float("inf")):
                    best[dest, code] = t
                    paths[dest, code] = path + (leg,)
                    heappush(queue, (t, dest, code))
    return arrivals


def _trips(snapshot, arrivals, trial):
    """One minimum across every qualifying egress walk, keyed by typed OSM id."""
    reached = {}
    for key, (_, links) in snapshot["destinations"].items():
        for site, m in sorted(links.items()):
            if site not in arrivals:
                continue
            arrival, path = arrivals[site]
            total = arrival + trial["station_access_s"] + m / trial["walk_m_s"]
            if key not in reached or total < reached[key][0]:
                reached[key] = (total, path)
    return reached


def _pin(snapshot, key, sid):
    marker = snapshot["markers"][key]
    return dict(
        _without(marker, "paths"),
        station=sid,
        **_without(marker["paths"][sid], "street_lonlat")
    )


def _example(snapshot, origin, destination, trip, trial):
    total, path = trip
    access = _pin(snapshot, origin, path[0]["board"])
    exit_walk = _pin(snapshot, destination, path[-1]["alight"])
    changes = [
        a["alight"]
        for a, b in pairwise(path)
        if a["alight"] == b["board"] and a["line"] != b["line"]
    ]
    _require(len(changes) == len(path) - 1, "Discontinuous journey")
    parts = dict(
        access_walk_s=access["total_m"] / trial["walk_m_s"],
        entry_s=trial["station_access_s"],
        waiting_s=len(path) * trial["expected_wait_s"],
        running_s=fsum(leg["running_s"] for leg in path),
        dwell_s=fsum(leg["dwell_s"] for leg in path),
        transfer_walk_s=len(changes) * trial["transfer_walk_s"],
        exit_s=trial["station_access_s"],
        egress_walk_s=exit_walk["total_m"] / trial["walk_m_s"],
    )
    _require(
        isclose(fsum(parts.values()), total, rel_tol=0, abs_tol=1e-7),
        "Journey time counted twice",
    )
    return dict(
        origin=access,
        destination=exit_walk,
        legs=list(path),
        transfers=changes,
        rail_km=fsum(leg["km"] for leg in path),
        seconds=parts,
        total_s=total,
        minutes=total / 60,
    )


def _difference(here, phase):
    return dict(
        both=len(here & phase),
        phase1_only=len(phase - here),
        case_only=len(here - phase),
        net_to_phase1=len(phase) - len(here),
    )


def _by_use(keys, places):
    return dict(sorted(Counter(places[k][0] for k in keys).items()))


def assess(
    study,
    orders,
    snapshot,
    *,
    reviews=None,
    walk_m_s=1.2,
    station_access_s=60,
    transfer_walk_s=120
):
    """Compare fixed service subsets on the same streets and five-minute peak.

    study is the Baghdad concession record. orders is plan["orders"]["300"].
    Pass reviews=stage_walks() when reusing the checked project inputs.
    The default fetches them once. within includes walking alone. rail_within requires boarding and travelling
    at least one interval. Counts refer to distinct mapped destination records.
    """
    net = _binding(study, snapshot)
    clocks = _timings(study, orders, net)
    if reviews is None:
        reviews = stage_walks()
    _require(
        set(reviews) == set(NETWORKS.values()),
        "Expected the four retained walk reviews",
    )
    _require(
        _number(walk_m_s, 0, snapshot["basis"]["direct_m"] / (60 * max(CUTS)))
        and walk_m_s > 0
        and all(
            _number(x, 0, float("inf")) for x in (station_access_s, transfer_walk_s)
        ),
        "Walking trial outside snapshot domain",
    )
    trial = dict(
        walk_m_s=walk_m_s,
        station_access_s=station_access_s,
        transfer_walk_s=transfer_walk_s,
        headway_s=HEADWAY,
        expected_wait_s=HEADWAY / 2,
        threshold_minutes=list(CUTS),
        max_station_walk_m=snapshot["basis"]["access"]["walk_m"],
        join_limit_m=snapshot["basis"]["access"]["street_join_m"],
    )
    places = snapshot["destinations"]
    cases, examples, footprints, timed = {}, {}, {}, {}
    example_times = {key: {} for key in EXAMPLES}
    for key, network in NETWORKS.items():
        review = reviews[network]
        codes = tuple(review["codes"])
        _require(codes == CASES[key], "Unexpected lines in " + network)
        sites = set().union(*(set(net["lines"][k]["station_ids"]) for k in codes))
        footprint = {
            k for k, (_, links) in places.items() if not sites.isdisjoint(links)
        }
        footprints[key] = footprint
        metrics = {}
        for name, origin in ORIGINS.items():
            arrivals = _arrivals(net, codes, clocks, snapshot["origins"][origin], trial)
            trips = _trips(snapshot, arrivals, trial)
            direct = snapshot["direct"][origin]
            stats = dict(
                origin=origin,
                within={},
                rail_within={},
                walk_within={},
                additional_with_rail={},
                by_use={},
                to_phase1={},
            )
            for minutes in CUTS:
                cut = str(minutes)
                rail = {
                    k for k, (seconds, _) in trips.items() if seconds <= 60 * minutes
                }
                foot = {k for k, m in direct.items() if m / walk_m_s <= 60 * minutes}
                union = rail | foot
                timed[key, name, cut] = union
                stats["within"][cut] = len(union)
                stats["rail_within"][cut] = len(rail)
                stats["walk_within"][cut] = len(foot)
                stats["additional_with_rail"][cut] = len(rail - foot)
                stats["by_use"][cut] = _by_use(union, places)
            metrics[name] = stats
            for example, (who, destination) in EXAMPLES.items():
                if name != who:
                    continue
                trip = trips.get(destination)
                example_times[example][key] = trip[0] if trip else None
                if key == "phase1":
                    _require(trip is not None, "Unserved example " + example)
                    examples[example] = _example(
                        snapshot, origin, destination, trip, trial
                    )
        cases[key] = dict(
            network=network,
            candidate=_candidate(net["lines"], codes),
            codes=list(codes),
            km=fsum(net["lines"][k]["one_way_km"] for k in codes),
            sites=len(sites),
            transfers=sum(
                len(set(net["stations"][s]["lines"]).intersection(codes)) > 1
                for s in sites
            ),
            places=len(footprint),
            by_use=_by_use(footprint, places),
            origins=metrics,
        )
        _require(
            all(
                cases[key][field] == review[field]
                for field in ("candidate", "sites", "transfers", "places", "by_use")
            )
            and isclose(cases[key]["km"], review["km"], rel_tol=0, abs_tol=1e-7),
            "Street review differs for " + network,
        )
    for name, row in examples.items():
        row["rail_seconds_by_case"] = example_times[name]
    for key, row in cases.items():
        row["to_phase1"] = _difference(footprints[key], footprints["phase1"])
        for name, stats in row["origins"].items():
            for cut in stats["within"]:
                stats["to_phase1"][cut] = _difference(
                    timed[key, name, cut], timed["phase1", name, cut]
                )
    for key, order in zip(("phase1", "full"), orders, strict=True):
        _require(
            all(
                order[field] == cases[key][field]
                for field in ("places", "transfers", "sites", "candidate")
            ),
            "Published walk union " + key,
        )
    sources = dict(
        snapshot["basis"],
        stage_reviews_id=_id(reviews),
        snapshot_id=snapshot["snapshot_id"],
        mapped=len(places),
        concession_evaluation=study["systems"]["evaluation_id"],
        stage_evaluations=[o["evaluation"] for o in orders],
        timing_id=_id(clocks),
        dwells_s={k: t[1] for k, t in clocks.items()},
    )
    record = dict(
        method=METHOD,
        sources=sources,
        assumptions=trial,
        cases=cases,
        examples=examples,
        physical_acceptance=False,
    )
    return dict(record, evaluation_id=_id(record))
