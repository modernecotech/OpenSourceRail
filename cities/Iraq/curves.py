"""Numerical fairing trial for clearance diversions."""

import numpy as np
import shapely as sh
from scipy import sparse
from scipy.optimize import minimize
from itertools import pairwise
from math import ceil
from .survey import PARAM

T = PARAM["alignment"]


def gauge(xy, loop):
    route = np.vstack((xy[-2], xy)) if loop else xy
    v = np.diff(route, axis=0)
    h = v / np.linalg.norm(v, axis=1)[:, None]
    t = np.arccos(np.clip(np.einsum("ij,ij->i", h[1:], h[:-1]), -1, 1))
    radius = np.linalg.norm(v[1:] + v[:-1], axis=1) / (2 * np.maximum(1e-10, np.sin(t)))
    return float(np.min(radius)), float(np.max(np.degrees(t)))


def fair(g, index, l, penalty):
    """Conserve calls, straighten platform zones and distribute changes of heading."""
    loop = l["loop"]
    step = T["step_m"]
    margin = T["margin_m"]
    iterations = []
    line = sh.LineString(g.xy(l["geometry"]))
    stops = np.array(g.xy([s["coordinates"] for s in l["stops"]]))
    at = sh.line_locate_point(line, sh.points(stops))
    at[0] = 0
    if loop:
        at = np.r_[at, line.length]
    else:
        at[-1] = line.length
    straight = T["straight_each_side_m"]
    chain = []
    ids = []
    for a, b in pairwise(at):
        ids.append(len(chain))
        chain.append(a)
        chain.extend(
            np.linspace(
                a + straight, b - straight, ceil((b - a - 2 * straight) / step) + 1
            )
        )
    if not loop:
        ids.append(len(chain))
        chain.append(line.length)
    chain = np.array(chain)
    original = sh.get_coordinates(sh.line_interpolate_point(line, chain))
    n = len(chain)
    ids = np.array(ids)
    original[ids] = stops
    interior = np.arange(n) if loop else np.arange(1, n - 1)
    lengths = np.diff(np.r_[chain, line.length] if loop else chain)
    t0 = lengths[interior - 1]
    t1 = lengths[interior]
    curves = sparse.csr_matrix(
        (
            np.array([1 / t0, -1 / t0 - 1 / t1, 1 / t1]).ravel(),
            (
                np.tile(np.arange(len(interior)), 3),
                np.r_[(interior - 1) % n, interior, (interior + 1) % n],
            ),
        ),
        shape=(len(interior), n),
    )
    bending = sparse.diags(penalty**2 * 2 / (t0 + t1)) @ curves
    H = sparse.eye(n) + bending.T @ bending
    fix = ids if loop else ids[1:-1]
    fixed = sparse.eye(n, format="csr")[ids]
    equal = sparse.vstack([fixed, curves[fix - int(not loop)] * 100])
    targets = np.vstack((stops, np.zeros((len(fix), 2))))
    # Protect both ends of the platform, with a shared tangent chosen by
    # fairing the complete service instead of easing each leg in isolation.
    for turn in range(2):
        if "start_direction" in l:
            axis = np.asarray(l["start_direction"])
            equal = sparse.vstack([equal, sparse.eye(n, format="csr")[[1]]])
            targets = np.vstack(
                [targets, stops[0] + straight * axis / np.linalg.norm(axis)]
            )
        Q = sparse.bmat([[H, equal.T], [equal, None]], format="csc")
        solve = sparse.linalg.splu(Q)
        rhs = np.vstack((original, targets))
        xy = solve.solve(rhs)[:n]
        if len(index.geometries):
            # Project only the binding constraints onto the low-dimensional dual.
            query = index.query(sh.points(original), predicate="dwithin", distance=325)
            if len(query[0]):
                u, j = query
                pts = original[u]
                near = sh.get_coordinates(
                    sh.shortest_line(index.geometries[j], sh.points(pts))
                )[::2]
                delta = pts - near
                dist = np.linalg.norm(delta, axis=1)
                valid = (dist > 1e-5) & (~np.isin(u, ids))
                u = u[valid]
                dist = dist[valid]
                near = near[valid]
                normal = delta[valid] / dist[:, None]
                limits = np.sum(near * normal, axis=1) + np.minimum(
                    margin, dist * 0.9 + 4
                )
                below = limits - np.sum(normal * xy[u], axis=1)
                if np.any(below > 0):

                    def reaction(lam):
                        load = np.zeros_like(rhs)
                        np.add.at(load, u, normal * lam[:, None])
                        return solve.solve(load)[:n]

                    def fun(lam):
                        act = reaction(lam)
                        score = np.einsum("ij,ij->i", act[u], normal) + 0.0005 * lam
                        return (0.5 * score - below) @ lam, score - below

                    sol = minimize(
                        fun,
                        np.zeros(len(u)),
                        method="L-BFGS-B",
                        jac=True,
                        bounds=[(0, None)] * len(u),
                        options=dict(maxiter=300, ftol=1e-11),
                    )
                    iterations.append(
                        dict(
                            success=bool(sol.success),
                            updates=int(sol.nit),
                            message=str(sol.message),
                        )
                    )
                    xy += reaction(sol.x)
        xy[ids] = stops
        if not turn:
            delta = xy[(fix + 1) % n] - xy[(fix - 1) % n]
            axis = delta / np.linalg.norm(delta, axis=1)[:, None]
            equal = sparse.eye(n, format="csr")[
                np.r_[ids, (fix + 1) % n, (fix - 1) % n]
            ]
            targets = np.vstack(
                (stops, xy[fix] + axis * straight, xy[fix] - axis * straight)
            )
    if loop:
        xy = np.vstack([xy, xy[0]])
    shape = sh.LineString(xy)
    hits = len(index.query(shape, predicate="intersects"))
    return (
        xy,
        ids,
        dict(
            cross=hits,
            simple=bool(shape.is_simple),
            iterations=iterations,
            weight=penalty,
            min_radius=gauge(xy, loop)[0],
            angle=gauge(xy, loop)[1],
            length=shape.length / 1000,
        ),
    )


def refine(g, index, item):
    """Search a bounded family. Sampled radii are a warning, never approval."""
    from .corridors import holistic_network

    before = gauge(g.xy(item["geometry"]), item["loop"])
    attempts = []
    best = None
    cache = getattr(g, "retained_approaches", None)
    if cache is None:
        cache = g.retained_approaches = {}
    key = (
        item["code"],
        tuple(tuple(p) for p in item["geometry"]),
        tuple(s["id"] for s in item["stops"]),
        tuple(item.get("start_direction", [])),
    )
    if key in cache:
        return cache[key]
    for w in T["weights_m"]:
        xy, ids, result = fair(g, index, item, w)
        attempts.append(result)
        if result["cross"] or not result["simple"] or result["angle"] >= 80:
            continue
        if best is None or result["min_radius"] > best[0]["min_radius"]:
            best = result, xy, ids
        if result["min_radius"] >= T["target_radius_m"]:
            break
    if best is None:
        raise ValueError(("No smooth clearance", g.name, item["code"], attempts))
    selected, xy, ids = best
    coords = np.round(g.ll(xy), 9).tolist()
    for i, s in zip(ids, item["stops"], strict=True):
        coords[i] = s["coordinates"]
    if item["loop"]:
        coords[-1] = coords[0]
    path = sh.LineString(g.xy(coords))
    if not path.is_simple or len(index.query(path, predicate="intersects")):
        raise ValueError("Lost clearance after coordinate export")
    if g.name == "Baghdad":
        chain = holistic_network.Track(coords).chainage / 1000
    else:
        chain = (
            np.r_[0, np.cumsum(np.linalg.norm(np.diff(g.xy(coords), axis=0), axis=1))]
            / 1000
        )
    revised = dict(
        item, geometry=coords, km=chain[ids].tolist(), one_way_km=float(chain[-1])
    )
    record = dict(
        line=item["code"],
        before_sampled_radius_m=before[0],
        before_max_turn_deg=before[1],
        trials=attempts,
        selected_weight=selected["weight"],
        target_reached=selected["min_radius"] >= T["target_radius_m"],
    )
    cache[key] = (revised, record)
    return revised, record


def curve_plan(line, scale, turns):
    """Bind the civil calculator's tangent points and inside radii to this route.

    The deck uses the original centreline for chainage. At each turn the
    calculator fits a circular arc and keeps interface holds. Apply the
    same fit to ground track, including the two offsets from the centreline.
    """
    from engineering.station_rail.common import identity

    spans = [
        {
            k: t[k]
            for k in (
                "vertex",
                "vertex_chainage_m",
                "trace_start_m",
                "trace_end_m",
                "candidate_inside_radius_m",
                "candidate_outside_radius_m",
                "signed_sweep_deg",
                "status",
            )
        }
        for t in turns
    ]
    return dict(
        alignment_id=identity([line, list(scale), spans]),
        turns=spans,
    )


def _single_peak(lengths, bounds, stops, accel):
    """Fastest trapezoid or triangle that respects every speed limit.

    A low limit near a stop may already be satisfied by accelerating from
    rest or braking to rest. Only a limit below the unconstrained peak
    reached within its segment restricts the common cruise speed.
    """
    caps = bounds.copy()
    for start, end in pairwise(stops):
        leg = slice(start, end)
        x = np.cumsum(lengths[leg])
        y = x[-1] - x + lengths[leg]
        fastest_squared = np.minimum(accel * x[-1], 2 * accel * np.minimum(x, y))
        critical = bounds[leg][fastest_squared > bounds[leg] ** 2 + 1e-10]
        if len(critical):
            caps[leg] = np.minimum(critical.min(), bounds[leg])
    return caps


def _run_profile(lengths, bounds, stops, accel, policy):
    """Maximum kinematic speed, tracing the approach to every lower limit."""
    from math import sqrt

    if policy == "single_peak":
        bounds = _single_peak(lengths, bounds, stops, accel)
    elif policy != "reaccelerate":
        raise ValueError("Unknown interstation traction policy")
    speed = np.minimum(np.r_[bounds[0], bounds], np.r_[bounds, bounds[-1]])
    speed[stops] = 0
    for j, x in enumerate(lengths):
        speed[j + 1] = min(speed[j + 1], sqrt(speed[j] ** 2 + 2 * accel * x))
    for j in reversed(range(len(lengths))):
        speed[j] = min(speed[j], sqrt(speed[j + 1] ** 2 + 2 * accel * lengths[j]))
    top = np.minimum(
        bounds, np.sqrt((speed[:-1] ** 2 + speed[1:] ** 2) / 2 + accel * lengths)
    )
    cruise = np.maximum(
        0, lengths - (2 * top**2 - speed[:-1] ** 2 - speed[1:] ** 2) / (2 * accel)
    )
    seconds = (2 * top - speed[:-1] - speed[1:]) / accel + cruise / top
    work = np.maximum(0, top**2 - speed[:-1] ** 2) / 2
    if not np.all(np.isfinite(seconds)) or np.any(seconds < -1e-8):
        raise ValueError("Invalid time at a turn or station")

    def legs(values):
        return np.diff(np.r_[0, np.cumsum(values)][stops])

    peaks = np.maximum.reduceat(top, stops[:-1])
    if policy == "single_peak" and not np.allclose(
        legs(work), peaks**2 / 2, rtol=1e-8, atol=1e-7
    ):
        raise ValueError("Unexpected acceleration between stops")
    return top, legs(seconds), legs(work), legs(lengths), peaks


def running(line, scale, assumptions, plan, *, detail=False, policy=None):
    """Point-mass timing on both tracks of the proposed girder alignment.

    The mapped chord screen remains a second precaution. Split it at the
    actual tangent points. Apply one common speed to both directions based
    on the inside track. Time both arc lengths, then budget the larger time,
    acceleration work and rolling distance per leg. Assumes level track,
    no cant, symmetric acceleration and braking. Provisional geometry at a
    hold remains a cost allowance, never a released speed.
    """
    from math import isclose, radians, sqrt
    from cities.Baghdad.engineering.mechanical.civil import alignment_beams as beams
    from engineering.station_rail.common import identity

    turns = plan["turns"]
    if identity([line, list(scale), turns]) != plan["alignment_id"]:
        raise ValueError("Different motion and civil alignment")
    xy = np.asarray(line["geometry"]) * scale
    radius, angle = gauge(xy, line["loop"])
    v = np.diff(xy, axis=0)
    length = np.linalg.norm(v, axis=1)
    limit = assumptions.speed_cap_km_h / 3.6
    accel = assumptions.acceleration_m_s2
    lateral = T["lateral_acceleration_m_s2"]
    if np.any(length <= 0) or min(limit, accel, lateral) <= 0:
        raise ValueError("Nonpositive chord or speed assumption")
    chain = np.r_[0.0, np.cumsum(length)]
    end = chain[-1]
    targets = np.array(
        [1000 * line["station_chainage_km"][sid] for sid in line["station_ids"]]
    )
    if line["loop"]:
        targets = np.r_[targets, end]
    if (
        len(targets) < 2
        or abs(targets[0]) > 0.001
        or abs(targets[-1] - end) > 0.001
        or np.any(np.diff(targets) <= 0)
    ):
        raise ValueError("Unpriced approach or invalid stopping sequence")
    targets[0], targets[-1] = 0.0, end

    # Reference-chainage intervals. A turn at a loop seam straddles zero.
    pieces = []
    for i, t in enumerate(turns):
        lo, hi = t["trace_start_m"], t["trace_end_m"]
        inside, outside = (
            t["candidate_inside_radius_m"],
            t["candidate_outside_radius_m"],
        )
        width = hi - lo
        if (
            not 0 < inside < outside
            or not isclose(outside - inside, beams.PITCH_M)
            or not 0 < width < end
            or not lo < t["vertex_chainage_m"] < hi
            or abs(chain[t["vertex"]] - t["vertex_chainage_m"]) > 0.001
        ):
            raise ValueError("Invalid civil turn")
        if lo < 0 or hi > end:
            if not line["loop"]:
                raise ValueError("Open route cannot wrap a curve")
            pieces.extend([(0.0, hi % end, i), (lo % end, end, i)])
        else:
            pieces.append((lo, hi, i))
    pieces.sort()
    if any(a[1] > b[0] + 1e-6 for a, b in pairwise(pieces)):
        raise ValueError("Overlapping civil curves")
    points = np.unique(
        np.r_[chain, targets, [p for lo, hi, _ in pieces for p in (lo, hi)]]
    )
    stops = np.searchsorted(points, targets)
    dist = np.diff(points)
    lengths = np.tile(dist, (2, 1))
    unit = v / length[:, None]
    sine = abs(unit[1:, 0] * unit[:-1, 1] - unit[1:, 1] * unit[:-1, 0])
    radii = np.linalg.norm(v[1:] + v[:-1], axis=1) / (2 * np.maximum(1e-10, sine))
    if np.any(radii <= beams.PITCH_M / 2):
        raise ValueError("Sampled turn leaves no inside track")
    caps = np.r_[limit, np.sqrt((radii - beams.PITCH_M / 2) * lateral), limit]
    edges = np.minimum(np.minimum(caps[:-1], caps[1:]), limit)
    bounds = edges[np.searchsorted(chain, points[:-1], side="right") - 1]
    owner = np.full(len(bounds), -1)
    for lo, hi, i in pieces:
        t = turns[i]
        indices = slice(*np.searchsorted(points, [lo, hi]))
        owner[indices] = i
        inside = t["candidate_inside_radius_m"]
        bounds[indices] = np.minimum(bounds[indices], sqrt(inside * lateral))
        sweep = radians(t["signed_sweep_deg"])
        track_radii = [inside, t["candidate_outside_radius_m"]]
        if sweep < 0:
            track_radii.reverse()
        # Replace the occupied tangent lengths with actual inside/outside arcs.
        factor = abs(sweep) / (t["trace_end_m"] - t["trace_start_m"])
        lengths[:, indices] *= np.asarray(track_radii)[:, None] * factor
    policy = T["traction_policy"] if policy is None else policy
    profiles = [_run_profile(x, bounds, stops, accel, policy) for x in lengths]
    top, seconds, work, travelled, leg_peaks = (
        np.maximum(a, b) for a, b in zip(*profiles, strict=True)
    )
    physical = owner >= 0
    peaks = np.zeros(len(turns))
    np.maximum.at(peaks, owner[physical], top[physical])
    inside = np.asarray([t["candidate_inside_radius_m"] for t in turns])
    achieved = peaks**2 / inside
    if np.any(achieved > lateral + 1e-10):
        raise ValueError("Speed exceeds curve allowance on the inside track")
    review = []
    for t, peak, lat in zip(turns, peaks, achieved, strict=True):
        tight = t["candidate_inside_radius_m"] < beams.MIN_RADIUS_M
        if detail or tight:
            review.append(
                dict(
                    **t,
                    minimum_radius_hold=tight,
                    uncanted_cap_kmh=3.6
                    * sqrt(t["candidate_inside_radius_m"] * lateral),
                    peak_kmh=float(peak * 3.6),
                    lateral_m_s2=float(lat),
                )
            )
    return dict(
        alignment_id=plan["alignment_id"],
        traction_policy=policy,
        lateral_screen_m_s2=lateral,
        leg_peak_kmh=np.round(3.6 * leg_peaks, 6).tolist(),
        turn_count=len(turns),
        held_turns=sum(t["status"] == "held" for t in turns),
        minimum_radius_holds=int(np.sum(inside < beams.MIN_RADIUS_M)),
        minimum_inside_radius_m=float(min(inside)) if turns else None,
        max_lateral_m_s2=float(achieved.max(initial=0)),
        turn_review=review,
        sampled_minimum_radius_m=round(radius, 2),
        largest_vertex_turn_deg=round(angle, 3),
        restricted_m=round(float(np.sum(dist[bounds < limit])), 2),
        arc_limits_m=round(float(np.sum(dist[physical & (bounds < limit)])), 2),
        track_m=np.round(lengths.sum(axis=1), 4).tolist(),
        kinetic_j_per_kg=np.round(work, 6).tolist(),
        rolling_km=np.round(travelled / 1000, 8).tolist(),
        leg_seconds=np.round(seconds, 6).tolist(),
    )
