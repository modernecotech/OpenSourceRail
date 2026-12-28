"""Street walks and physical obstacles on one fixed local metric grid per study."""

from collections import defaultdict
from itertools import pairwise
from math import ceil
import numpy as np
import shapely as sh
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from .survey import A, DEST, PLACES, ROADS, bounds, centre, scale, layers, paths


def population(box, path):
    import rasterio

    with rasterio.open(path) as ds:
        if ds.crs.to_epsg() != 4326:
            raise ValueError("Expected geographic WorldPop cells")
        start, left = ds.index(box[0], box[3])
        end, right = ds.index(box[2], box[1])
        data = ds.read(
            1,
            window=rasterio.windows.Window(
                left, start, right - left + 1, end - start + 1
            ),
            masked=True,
        )
        r, c = np.nonzero((data > 0).filled(False))
        return np.column_stack(ds.xy(r + start, c + left)), data.data[r, c].astype(
            float
        )


def graph(nodes, links, step):
    """Keep OSM topology, splitting long edges only for the walk-to-street joins."""
    xy = np.array(nodes)
    a, b = np.array(sorted(links), dtype=int).T
    count = np.maximum(
        1, np.ceil(np.linalg.norm(xy[a] - xy[b], axis=1) / step).astype(int)
    )
    ok = count == 1
    src, dst = a[ok].tolist(), b[ok].tolist()
    extra = []
    for i in np.flatnonzero(~ok):
        tail = a[i]
        for j in range(1, count[i]):
            k = len(xy) + len(extra)
            extra.append(xy[a[i]] + (xy[b[i]] - xy[a[i]]) * j / count[i])
            src.append(tail)
            dst.append(k)
            tail = k
        src.append(tail)
        dst.append(b[i])
    if extra:
        xy = np.vstack([xy, extra])
    cost = np.linalg.norm(xy[src] - xy[dst], axis=1)
    matrix = csr_matrix((np.maximum(cost, 0.001), (src, dst)), shape=(len(xy),) * 2)
    return matrix + matrix.T, cKDTree(xy)


class Area:
    """Every walk uses an origin join, the street graph and a station join."""

    def __init__(self, name, folder):
        self.name = name
        self.center = np.array(centre(name))
        self.factor = np.array(scale(name))
        self.box = bounds(name)
        self.poi = []
        self.towns = []
        self.features = []
        nodes, seen, links = [], {}, set()

        def ix(n, p):
            if n not in seen:
                seen[n] = len(nodes)
                nodes.append(p)
            return seen[n]

        objects = []
        for item in layers(name):
            tag, key, kind = item[:3]
            if tag == "P":
                x, y, en, title, sub = item[3:]
                if not (
                    self.box[0] <= x <= self.box[2] and self.box[1] <= y <= self.box[3]
                ):
                    continue
                record = dict(
                    id=key,
                    kind=kind,
                    label=en or title or sub or key,
                    local=title,
                    detail=sub,
                    xy=self.xy([x, y]).tolist(),
                )
                if kind in PLACES:
                    if title or en:
                        self.towns.append(record)
                elif kind in DEST:
                    self.poi.append(record)
                continue
            xy = self.xy(item[3])
            if tag == "R" and item[4]:
                ids = [ix(k, p) for k, p in zip(item[4], xy, strict=True)]
                links.update((min(i, j), max(i, j)) for i, j in pairwise(ids) if i != j)
            if tag == "R":
                tag = (
                    "arterial"
                    if kind in ROADS
                    else (
                        "foot"
                        if kind
                        in (
                            "steps",
                            "path",
                            "footway",
                            "pedestrian",
                            "cycleway",
                            "track",
                            "bridleway",
                        )
                        else "street"
                    )
                )
            if tag in ("B", "L", "W") and len(xy) > 3 and np.array_equal(xy[0], xy[-1]):
                geom = sh.Polygon(xy)
                if not geom.is_valid:
                    geom = sh.make_valid(geom)
            else:
                geom = sh.LineString(xy)
            if geom.is_empty:
                continue
            self.features.append((tag, key, kind))
            objects.append(geom)
        self.index = sh.STRtree(objects)
        self.wet = sh.STRtree(
            [o for o, (tag, *_) in zip(objects, self.features) if tag == "W"]
        )
        self.matrix, self.streets = graph(nodes, links, A["street_sample_m"])
        coords, self.pop = population(self.box, paths(folder)[1])
        self.pixels = self.xy(coords)
        self.tree = cKDTree(self.pixels)
        self.places = self.poi + self.towns
        self.points = np.vstack([self.pixels, np.array([p["xy"] for p in self.places])])
        self.join, self.near = self.streets.query(self.points)
        self.snaps = {}
        self.heat_cache = {}
        self.pool = cKDTree(np.array([p["xy"] for p in self.poi]))
        if not self.poi or not self.towns or not len(self.pop):
            raise ValueError("Missing demand evidence " + name)

    def xy(self, coords):
        return (np.asarray(coords) - self.center) * self.factor

    def ll(self, points):
        return (np.asarray(points) / self.factor + self.center).tolist()

    def heat(self, p):
        """Cheap shortlist score only. Use graph calculations for reported reach."""
        key = tuple(np.round(np.asarray(p) / 100).astype(int))
        if key not in self.heat_cache:
            q = np.array(key) * 100
            self.heat_cache[key] = float(
                self.pop[self.tree.query_ball_point(q, 1000)].sum()
                + 120 * len(self.pool.query_ball_point(q, 800))
            )
        return self.heat_cache[key]

    def dry(self, p):
        return not len(self.wet.query(sh.Point(p), predicate="dwithin", distance=10))

    def snap(self, p, max_m=150):
        distances, idx = self.streets.query(p, k=12, distance_upper_bound=max_m)
        for d, i in zip(distances, idx):
            if np.isfinite(d) and self.dry(self.streets.data[i]):
                return self.streets.data[i].copy()
        return None

    def walk(self, sites, radius=A["walk_m"]):
        """Minimum path over all stations, charging the individual entrance joins."""
        from scipy.sparse import vstack

        off, idx = self.streets.query(np.array(sites))
        links = {}
        for distance, i in zip(off, idx):
            if distance <= A["street_join_m"]:
                links[i] = min(float(distance), links.get(i, np.inf))
        if not links:
            return np.full(len(self.points), np.inf)
        # Connect a virtual origin with a one-way edge to each street entrance.
        from scipy.sparse import hstack

        n = self.matrix.shape[0]
        extra = csr_matrix(
            (np.maximum(list(links.values()), 1e-8), ([0] * len(links), list(links))),
            shape=(1, n),
        )
        augmented = hstack(
            [vstack([self.matrix, extra]), csr_matrix((n + 1, 1))], format="csr"
        )
        distances = dijkstra(augmented, directed=True, indices=n, limit=radius)
        walk = distances[self.near] + self.join
        walk[(self.join > A["street_join_m"]) | (walk > radius)] = np.inf
        return walk

    def screen(self, sites):
        reached = self.walk(sites)
        count = len(self.pop)
        poi_end = count + len(self.poi)
        cover = np.isfinite(reached[:count])
        around = np.isfinite(reached[poi_end:])
        kinds = np.array([p["kind"] for p in self.poi])
        near = np.isfinite(reached[count:poi_end])
        return dict(
            people=round(float(self.pop[cover].sum()), 1),
            people_800m=round(float(self.pop[reached[:count] <= 800].sum()), 1),
            population=round(float(self.pop.sum()), 1),
            mapped=len(self.poi),
            near=int(near.sum()),
            by_use={k: int(sum(near & (kinds == k))) for k in DEST},
            settlement_walk_m={
                self.towns[i]["id"]: round(float(reached[poi_end + i]), 2)
                for i in np.flatnonzero(around)
            },
        )
