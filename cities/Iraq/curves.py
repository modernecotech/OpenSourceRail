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


def running(line, scale, assumptions):
    """Planar point-mass speed screen with stops, no cant credit and no grade credit.

    Apply the tighter sampled curvature of either end to each chord. The
    kinematic envelope between stops includes acceleration and braking on
    the approach. It is not evidence of an actual safe speed or brake curve.
    """
    from math import sqrt

    xy = np.array(line["geometry"]) * scale
    radius, angle = gauge(xy, line["loop"])
    v = np.diff(xy, axis=0)
    length = np.linalg.norm(v, axis=1)
    unit = v / length[:, None]
    # |sin(theta)| via vector product avoids loss of precision for shallow bends.
    sine = abs(unit[1:, 0] * unit[:-1, 1] - unit[1:, 1] * unit[:-1, 0])
    radii = np.linalg.norm(v[1:] + v[:-1], axis=1) / (2 * np.maximum(1e-10, sine))
    limit = assumptions.speed_cap_km_h / 3.6
    accel = assumptions.acceleration_m_s2
    capped = np.minimum(np.sqrt(radii * T["lateral_acceleration_m_s2"]), limit)
    caps = np.r_[limit, capped, limit]
    edges = np.minimum(caps[:-1], caps[1:])
    chain = np.r_[0.0, np.cumsum(length)]
    targets = [1000 * line["station_chainage_km"][sid] for sid in line["station_ids"]]
    if line["loop"]:
        targets.append(chain[-1])
    # A retained station may have been projected between stored GIS vertices.
    # Split the relevant simulation step without moving the platform.
    points = np.unique(np.r_[chain, targets])
    points = points[points <= chain[-1]]
    dist = np.diff(points)
    bounds = edges[np.searchsorted(chain, points[:-1], side="right") - 1]
    cap = np.minimum(np.r_[limit, bounds], np.r_[bounds, limit])
    stopped = np.searchsorted(points, np.minimum(targets, chain[-1]))
    cap[stopped] = 0
    speed = cap.copy()
    for j, x in enumerate(dist):
        speed[j + 1] = min(speed[j + 1], sqrt(speed[j] ** 2 + 2 * accel * x))
    for j in reversed(range(len(dist))):
        speed[j] = min(speed[j], sqrt(speed[j + 1] ** 2 + 2 * accel * dist[j]))
    top = np.minimum(
        bounds, np.sqrt((speed[:-1] ** 2 + speed[1:] ** 2) / 2 + accel * dist)
    )
    cruise = np.maximum(
        0, dist - (2 * top**2 - speed[:-1] ** 2 - speed[1:] ** 2) / (2 * accel)
    )
    elapsed = np.r_[
        0, np.cumsum((2 * top - speed[:-1] - speed[1:]) / accel + cruise / top)
    ]
    return dict(
        sampled_minimum_radius_m=round(radius, 2),
        largest_vertex_turn_deg=round(angle, 3),
        restricted_m=round(float(np.sum(dist[bounds < limit])), 2),
        kinetic_j_per_kg=np.round(
            np.diff(
                np.r_[0, np.cumsum(np.maximum(0, top**2 - speed[:-1] ** 2) / 2)][
                    stopped
                ]
            ),
            6,
        ).tolist(),
        leg_seconds=np.round(np.diff(elapsed[stopped]), 6).tolist(),
    )
