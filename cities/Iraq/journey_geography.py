"""Offline refresh for the Baghdad journey inputs. No GIS imports in journeys.py.

Run from the project root on the retained layers. See Baghdad-stages/README.md.
"""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from itertools import pairwise
import json
import math
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import dijkstra

from cities.Iraq import geography, survey

CITY = "Baghdad"
STUDY = survey.ROOT / "cities/Baghdad/concession/study.json.gz"
ORIGINS = ("n4381386254", "n11527453132", "n12044401993")
MARKERS = ("n997416381", "w1506933627", "w28647537", "w85932455")
DIRECT_M = 7200
SCHEMA = "baghdad-journey-walks/1"


def encode(value):
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode()


def signature(value):
    return sha256(encode(value)).hexdigest()


def required(ok, reason):
    if not ok:
        raise ValueError(reason)


def basis(study):
    spec = study["inputs"]
    cache = survey.WORK / "data"
    verified = json.loads((cache / "verified.json").read_bytes())
    layers = cache / "Baghdad.jsonl.gz"
    raw = survey.paths(survey.ROOT / "build/irc/investor")[0]
    req = study["source_sha256"]
    for path in (Path(survey.__file__), Path(geography.__file__), survey.SPEC):
        required(
            survey.checksum(path) == req[path.relative_to(survey.ROOT).as_posix()],
            f"Changed source {path}",
        )
    required(
        survey.checksum(raw) == spec["inputs"]["osm_sha256"], "Street source changed"
    )
    required(
        verified["sources"] == spec["inputs"]
        and verified["extractor"] == req["cities/Iraq/survey.py"]
        and verified["settings"] == spec["access"] == survey.A
        and verified["centres"][CITY] == survey.centre(CITY)
        and verified["files"][CITY] == survey.checksum(layers),
        "Check the retained Baghdad streets",
    )
    required(
        survey.bounds(CITY) == study["geography"]["box"]
        and list(survey.scale(CITY)) == study["geography"]["scale"],
        "Mismatched planning grid",
    )
    return dict(
        study_id=study["study_id"],
        candidate=study["geography"]["cases"]["extended"]["net"]["candidate_id"],
        licence="© OpenStreetMap contributors, ODbL 1.0",
        osm=spec["inputs"]["osm"],
        osm_sha256=spec["inputs"]["osm_sha256"],
        access=survey.A,
        centre=survey.centre(CITY),
        scale=list(survey.scale(CITY)),
        direct_m=DIRECT_M,
        street_layer_sha256=verified["files"][CITY],
        extractor_sha256=verified["extractor"],
        geography_sha256=req["cities/Iraq/geography.py"],
        refresh_sha256=survey.checksum(Path(__file__)),
    )


def streets():
    # Same OSM-node connectivity, edge ordering and destination classes as Area.
    # Skip civil obstacles, population cells and the rest of the country.
    refs, nodes, edges, features = {}, [], set(), {}
    left, bottom, right, top = survey.bounds(CITY)
    for tag, key, kind, *row in survey.layers(CITY):
        if tag == "P":
            lon, lat, en, local, detail = row
            if not (left <= lon <= right and bottom <= lat <= top):
                continue
            if kind not in survey.DEST and key not in ORIGINS:
                continue
            required(key not in features, "Repeated OSM identity " + key)
            features[key] = dict(
                id=key,
                kind=kind,
                coordinates=[lon, lat],
                name=en or local,
                local=local,
                detail=detail,
            )
        elif tag == "R" and row[1]:
            seq = []
            for node, coord in zip(row[1], row[0], strict=True):
                if node not in refs:
                    refs[node] = len(nodes)
                    nodes.append(coord)
                seq.append(refs[node])
            edges.update((min(i, j), max(i, j)) for i, j in pairwise(seq) if i != j)
    centre = np.asarray(survey.centre(CITY))
    scale = np.asarray(survey.scale(CITY))

    def xy(ll):
        return (np.asarray(ll) - centre) * scale

    def ll(points):
        return (np.asarray(points) / scale + centre).round(9).tolist()

    matrix, tree = geography.graph(xy(nodes), edges, survey.A["street_sample_m"])
    return features, xy, ll, matrix, tree


def rebuild():
    study = json.loads(gzip.decompress(STUDY.read_bytes()))
    required(
        study["study_id"]
        == signature({k: v for k, v in study.items() if k != "study_id"}),
        "Study was modified",
    )
    start = basis(study)
    active = study["geography"]["cases"]["extended"]
    stations = active["net"]["stations"]
    features, xy, ll, g, tree = streets()
    keys = list(features)
    dest = {k: [v["kind"], {}] for k, v in features.items() if v["kind"] in survey.DEST}
    origins = {k: {} for k in ORIGINS}
    walks = {k: v[1] for k, v in dest.items()} | origins
    required(
        len(dest) == active["access"]["mapped"] and set(dest).isdisjoint(origins),
        "Check destination universe",
    )
    pins = {k: features[k] for k in (*ORIGINS, *MARKERS)}
    off, nodes = tree.query(xy([v["coordinates"] for v in features.values()]))
    join = survey.A["street_join_m"]
    cap = survey.A["walk_m"]
    for site, s in sorted(stations.items()):
        gap, node = tree.query(xy(s["coordinates"]))
        if gap > join:
            continue
        street = dijkstra(g, indices=node, directed=True, limit=cap - gap)
        length = street[nodes] + off + gap
        for j in np.flatnonzero((off <= join) & (length <= cap)):
            walks[keys[j]][site] = float(length[j])
    # All station links are retained. The quickest trip need not use the nearest station.
    expected = {p["osm"]: p for p in active["access"]["settlements"]}
    for key, sites in origins.items():
        required(
            sites
            and expected[key]["coordinates"] == features[key]["coordinates"]
            and abs(min(sites.values()) - expected[key]["walk_m"]) <= 0.051,
            "Origin differs from retained settlement " + key,
        )
    counts = Counter(kind for kind, sites in dest.values() if sites)
    required(
        counts == active["access"]["by_use"]
        and sum(counts.values()) == active["access"]["near"],
        "Street union differs",
    )
    direct = {}
    # Keep a trace only for the named examples. Compare independent reverse paths.
    for key, item in pins.items():
        j = keys.index(key)
        cap_here = DIRECT_M if key in origins else cap
        distances, prev = dijkstra(
            g, indices=nodes[j], directed=True, limit=cap_here, return_predecessors=True
        )
        if key in origins:
            length = off[j] + distances[nodes] + off
            direct[key] = {
                keys[i]: float(length[i])
                for i in np.flatnonzero((off <= join) & (length <= DIRECT_M))
                if keys[i] in dest
            }
        item["paths"] = {}
        for sid, total in walks[key].items():
            s_gap, node = tree.query(xy(stations[sid]["coordinates"]))
            path = [int(node)]
            while path[-1] != nodes[j]:
                pred = int(prev[path[-1]])
                required(pred >= 0 and len(path) < g.shape[0], "Trace disconnected")
                path.append(pred)
            street = float(distances[node])
            required(
                math.isclose(s_gap + street + off[j], total, abs_tol=1e-7),
                "Asymmetric walk",
            )
            item["paths"][sid] = dict(
                marker_join_m=float(off[j]),
                street_m=street,
                station_join_m=float(s_gap),
                total_m=total,
                street_lonlat=ll(tree.data[path[::-1]]),
            )
        required(item["paths"], "No access to example " + key)
    required(
        start == basis(study)
        and json.loads(gzip.decompress(STUDY.read_bytes())) == study,
        "Source changed during extraction",
    )
    payload = dict(
        schema=SCHEMA,
        basis=start,
        vertices=g.shape[0],
        edges=g.nnz // 2,
        origins=origins,
        direct=direct,
        destinations=dest,
        markers=pins,
    )
    return dict(payload, snapshot_id=signature(payload))


def verify_approach():
    """The site B map shares the same dated export as the passenger streets."""
    import osmium
    import tomllib

    path = survey.paths(survey.ROOT / "build/irc/investor")[0]
    reference = tomllib.loads((survey.HERE / "commercial-delivery.toml").read_text())[
        "site_b"
    ]
    required(
        survey.checksum(path) == reference["source_sha256"], "Different site extract"
    )
    remaining = {x["way"]: x for x in reference.values() if isinstance(x, dict)}

    class Roads(osmium.SimpleHandler):
        def way(self, way):
            if way.id not in remaining:
                return
            item = remaining.pop(way.id)
            nodes = [[n.ref, n.lon, n.lat] for n in way.nodes]
            start = nodes.index(item["nodes"][0])
            required(
                nodes[start : start + len(item["nodes"])] == item["nodes"],
                "Site B way changed",
            )
            if "ref" in item:
                required(way.tags.get("ref") == item["ref"], "Trunk route changed")
            if "voltage_v" in item:
                required(
                    way.tags.get("power") == "line"
                    and way.tags.get("voltage") == str(item["voltage_v"]),
                    "Voltage tag changed",
                )

    Roads().apply_file(str(path), locations=True)
    required(not remaining, "Unresolved road or power way")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path, help="Write to a new path only")
    group.add_argument(
        "--check", type=Path, help="Reproduce and check the stored payload"
    )
    args = parser.parse_args()
    verify_approach()
    result = rebuild()
    data = encode(result)
    if args.check:
        required(
            gzip.decompress(args.check.read_bytes()) == data,
            "Journey walk data changed",
        )
    else:
        with args.output.open("xb") as stream:
            stream.write(gzip.compress(data, compresslevel=9, mtime=0))
    print(result["snapshot_id"], len(result["destinations"]), "destinations")


if __name__ == "__main__":
    main()
