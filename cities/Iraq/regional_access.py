"""Bounded station search on the village and airport parts of through services.

No changes to the three city services. Find nearby street entrances on both
sides of a trial platform and measure the total network anew after each move.
"""

import numpy as np
import shapely as sh
from .survey import A, PARAM
from .corridors import pack, smooth, splice


def recover(g, lines, joins, settings):
    """Optimise intermediate platforms, retaining other stations as alternatives."""
    from .avoidance import protected, clear

    index = protected(g)
    net = pack(lines)
    xy = {k: g.xy(s["coordinates"]) for k, s in net["stations"].items()}
    actions = []
    original = g.screen(list(xy.values()))
    achieved = original
    for l in lines:
        code = l["code"]
        if code not in joins:
            continue
        for station in joins[code]["town_platforms"]:
            if not station.startswith(code + "-"):
                continue
            ids = net["lines"][code]["station_ids"]
            i = ids.index(station)
            p, u, v = xy[station], xy[ids[i - 1]], xy[ids[i + 1]]
            # Keep the old alternative for every call. Only a selected shift
            # goes into a freshly eased trace between the original city lines.
            step = settings["step_m"]
            delta = settings["limit_m"]
            gap = PARAM["search"]["minimum_interval_m"]
            extra = settings["lateral_m"]
            unit = (v - u) / np.linalg.norm(v - u)
            band = p + np.arange(-delta, delta + 1, step)[:, None] * unit
            seeds = [g.snap(row, extra) for row in band]
            seeds = [z for z in seeds if z is not None]
            short = {}
            for z in seeds:
                d = float(np.linalg.norm(z - p))
                if d < step / 2 or d > delta or tuple(z) in short:
                    continue
                a, b = float(np.linalg.norm(z - u)), float(np.linalg.norm(z - v))
                if min(a, b) < gap or max(a, b) > max(
                    PARAM["search"]["gap_review_m"],
                    np.linalg.norm(p - u),
                    np.linalg.norm(p - v),
                ):
                    continue
                if (
                    a + b
                    > np.linalg.norm(p - u)
                    + np.linalg.norm(p - v)
                    + settings["extra_length_m"]
                ):
                    continue
                if not clear(index, sh.LineString([u, z, v])):
                    continue
                # Do not put a new station on a mapped building or drainage feature.
                if any(
                    g.features[j][0] in {"W", "B"}
                    for j in g.index.query(
                        sh.Point(z),
                        predicate="dwithin",
                        distance=PARAM["civil"]["footprint_half_width_m"],
                    )
                ):
                    continue
                short[tuple(z)] = (g.heat(z), d, z)
            valid = sorted(short.values(), key=lambda k: (-k[0], k[1], tuple(k[2])))
            considered = []
            best = None
            for _, distance, z in valid:
                if any(np.linalg.norm(z - other) < step for other in considered):
                    continue
                considered.append(z)
                proposal = g.screen(list(dict(xy, **{station: z}).values()))
                changes = proposal["people"] - achieved["people"]
                walking = proposal["people_800m"] - achieved["people_800m"]
                places = proposal["near"] - achieved["near"]
                if (
                    changes >= settings["minimum_gain"]
                    and walking >= 0
                    and places >= 0
                    and not (
                        achieved["settlement_walk_m"].keys()
                        - proposal["settlement_walk_m"].keys()
                    )
                ):
                    score = (changes, walking, places, -distance)
                    if best is None or score > best[0]:
                        best = (score, z, proposal)
                if len(considered) >= settings["trials_per_stop"]:
                    break
            item = dict(
                line=code,
                station=station,
                before=g.ll(p),
                eligible=len(valid),
                trials=len(considered),
            )
            if best:
                score, z, new = best
                xy[station] = z
                achieved = new
                item.update(
                    after=g.ll(z),
                    gain=round(score[0], 1),
                    short_gain=round(score[1], 1),
                    extra_poi=score[2],
                )
            actions.append(item)
    return xy, dict(
        steps=actions,
        before=original["people"],
        after=achieved["people"],
        short=achieved["people_800m"],
        near=achieved["near"],
    )


def additional(g, lines, joins, xy, settings):
    from .avoidance import protected, clear

    index = protected(g)
    actions = []
    achieved = g.screen(list(xy.values()))
    shr = settings["addition_step_m"]
    for code, join in joins.items():
        l = next(z for z in lines if z["code"] == code)
        ids = [s["id"] for s in l["stops"]]
        start = ids.index(join["town_platforms"][0]) - 1
        end = ids.index(join["town_platforms"][-1]) + 1
        for j in range(start, end):
            a, b = ids[j], ids[j + 1]
            u, v = xy[a], xy[b]
            span = np.linalg.norm(v - u)
            margin = settings["addition_spacing_m"]
            if span < 2 * margin:
                continue
            unit = (v - u) / span
            seeds = np.arange(margin, span - margin + shr * 0.5, shr)
            points = u + unit * seeds[:, None]
            test = {}
            for row in points:
                coords = g.snap(row, settings["addition_lateral_m"])
                if coords is None or tuple(coords) in test:
                    continue
                z = coords
                left, right = np.linalg.norm(z - u), np.linalg.norm(v - z)
                if (
                    min(left, right) < margin
                    or left + right > span + settings["addition_length_m"]
                ):
                    continue
                if not clear(index, sh.LineString([u, z, v])):
                    continue
                if any(
                    g.features[x][0] in {"W", "B"}
                    for x in g.index.query(
                        sh.Point(z),
                        predicate="dwithin",
                        distance=PARAM["civil"]["footprint_half_width_m"],
                    )
                ):
                    continue
                test[tuple(z)] = (g.heat(z), z)
            chosen = None
            considered = []
            for _, z in sorted(test.values(), key=lambda k: (-k[0], tuple(k[1]))):
                if any(np.linalg.norm(z - y) < shr * 1.5 for y in considered):
                    continue
                considered.append(z)
                alt = g.screen([*xy.values(), z])
                delta = alt["people"] - achieved["people"]
                if chosen is None or chosen[0] < delta:
                    chosen = (delta, z, alt)
                if len(considered) >= settings["trials_per_gap"]:
                    break
            if chosen is None:
                continue
            d, z, alt = chosen
            actions.append(
                dict(
                    code=code,
                    left=a,
                    right=b,
                    position=g.ll(z),
                    gain=round(d, 1),
                    trials=len(considered),
                )
            )
            if d < settings["minimum_site_people"] and not (
                span >= settings["long_gap_m"] and d >= settings["long_gap_gain"]
            ):
                continue
            key = code + "-W%02d" % (j - start + 1)
            xy[key] = z
            actions[-1]["station"] = key
            achieved = alt
    return dict(
        options=actions,
        people=achieved["people"],
        short=achieved["people_800m"],
        near=achieved["near"],
    )


def variants(g, lines, original, joins, settings):
    """Apply shifts and insertions only between existing outer urban stations."""
    from .corridors import site

    xy, record = recover(g, lines, joins, settings)
    additions = additional(g, lines, joins, xy, settings)
    record.update(additions)

    def alternative(mode):
        result = []
        local = {}
        for l in lines:
            key = l["code"]
            if key not in joins:
                result.append(l)
                continue
            left, right = [original[i] for i in joins[key]["urban_lines"]]
            a, b = left["stops"][-1], right["stops"][0]
            calls = [
                dict(item, coordinates=g.ll(xy[item["id"]]))
                for item in l["stops"]
                if item["id"] in joins[key]["town_platforms"]
            ]
            stops = [a]
            for station in calls + [b]:
                p = stops[-1]
                for action in additions["options"]:
                    if (action["left"], action["right"]) != (p["id"], station["id"]):
                        continue
                    key2 = action.get("station")
                    if mode == "relocated":
                        continue
                    if mode == "extended":
                        distance = np.linalg.norm(
                            xy[action["left"]] - xy[action["right"]]
                        )
                        if action["gain"] >= settings["priority_gain"] or (
                            distance >= settings["long_gap_m"]
                            and action["gain"] >= settings["long_gap_gain"]
                        ):
                            key2 = action["station"]
                            action["selected"] = True
                        else:
                            key2 = None
                    if key2:
                        stops.append(site(g, key2, xy[key2]))
                stops.append(station)
            begin = np.diff(g.xy(left["geometry"][-2:]), axis=0)[0]
            end = np.diff(g.xy(right["geometry"][:2]), axis=0)[0]
            trace = smooth(g, dict(code=key, stops=stops, loop=False), begin, end)
            service = splice(key, left, trace, right)
            result.append(service)
            local[key] = dict(
                urban_lines=joins[key]["urban_lines"],
                town_platforms=[s["id"] for s in stops[1:-1]],
                from_m=left["one_way_km"] * 1000,
                to_m=(left["one_way_km"] + trace["one_way_km"]) * 1000,
            )
        return result, local

    variants = {}
    for key in ("relocated", "infill", "extended"):
        variants[key], details = alternative(key)
    return variants, details, record
