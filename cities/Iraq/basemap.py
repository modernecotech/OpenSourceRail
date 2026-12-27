"""Verified city geography for the concession overview maps."""

import gzip
import hashlib
import json
from reportlab.lib.colors import HexColor
from engineering.city_reports.maps import _simplify, scale_length
from .inputs import IQ, ROOT
from .regional import CITIES

LAND = {
    "residential": "#d7d5ce",
    "industrial": "#ccc6cc",
    "commercial": "#ded0c3",
    "park": "#b4d5aa",
    "forest": "#b4d5aa",
    "wood": "#b4d5aa",
    "grass": "#c4deba",
    "farmland": "#e6ebcf",
    "meadow": "#e6ebcf",
    "orchard": "#d2dfaf",
    "university": "#dfcabb",
    "hospital": "#e8c5bb",
    "aerodrome": "#c5cdd3",
}


def contexts(name, files):
    files.add(ROOT / "engineering/city_reports/maps.py")
    for city in CITIES if name == "Mid-Euphrates" else (name,):
        source = IQ / city / "map-context.json.gz"
        summary = source.parent / "engineering/outline/summary.json"
        files.update((summary, source))
        expected = json.loads(summary.read_bytes())["sources"]["calculation_sha256"][
            source.relative_to(ROOT).as_posix()
        ]
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"City layer changed for {city}")
        data = json.loads(gzip.decompress(raw))
        if data["schema"] != "osr-city-basemap-context/1" or not all(
            data["layers"][k] for k in ("roads", "landuse", "water")
        ):
            raise ValueError(f"Incomplete city layer for {city}")
        yield data["layers"]


def parts(geometry):
    shape = geometry["type"]
    coords = geometry["coordinates"]
    if shape == "Polygon":
        yield coords, True
    elif shape == "MultiPolygon":
        for polygon in coords:
            yield polygon, True
    elif shape == "LineString":
        yield [coords], False
    elif shape == "MultiLineString":
        for line in coords:
            yield [line], False


def background(canvas, layers, project, bottom):
    """Clip to the map neatline. Keep holes in polygons and simplify only context."""
    canvas.saveState()
    clip = canvas.beginPath()
    clip.rect(43, bottom, 509, 303)
    canvas.clipPath(clip, stroke=0)
    canvas.setLineJoin(1)
    canvas.setLineCap(1)
    for layer in ("landuse", "buildings", "water", "roads"):
        for city in layers:
            for feature in city[layer]:
                kind = feature["properties"].get("kind")
                if layer == "landuse":
                    colour = LAND.get(kind)
                    if not colour:
                        continue
                elif layer == "buildings":
                    colour = "#bcb6aa"
                elif layer == "water":
                    colour = "#83c2dc"
                else:
                    if kind not in ("highway", "major_road", "minor_road", "aeroway"):
                        continue
                    colour = "#b58952" if kind == "highway" else "#a89982"
                for rings, closed in parts(feature["geometry"]):
                    path = canvas.beginPath()
                    used = False
                    for ring in rings:
                        raw = [project(p) for p in ring]
                        if not raw:
                            continue
                        xs, ys = zip(*raw)
                        if (
                            max(xs) < 42
                            or min(xs) > 553
                            or max(ys) < bottom - 1
                            or min(ys) > bottom + 304
                        ):
                            continue
                        pts = [
                            (round(x, 1), round(y, 1)) for x, y in _simplify(raw, 0.24)
                        ]
                        if len(pts) < (4 if closed else 2):
                            continue
                        used = True
                        path.moveTo(*pts[0])
                        for point in pts[1:]:
                            path.lineTo(*point)
                        if closed:
                            path.close()
                    if not used:
                        continue
                    if closed:
                        canvas.setFillColor(HexColor(colour))
                        canvas.drawPath(path, stroke=0, fill=1, fillMode=0)
                    else:
                        width = {
                            "highway": 1.15,
                            "major_road": 0.65,
                            "river": 1.7,
                            "canal": 0.9,
                        }.get(kind, 0.36)
                        canvas.setStrokeColor(HexColor(colour))
                        canvas.setLineWidth(width)
                        canvas.drawPath(path)
                        if layer == "roads" and width > 0.5:
                            canvas.setStrokeColor(HexColor("#fff9ea"))
                            canvas.setLineWidth(width * 0.48)
                            canvas.drawPath(path)
    canvas.restoreState()


def labels(book, layers, project, bottom, coords, regional, scale):
    # Skip labels that would hide the tracks. Only use names encoded by the PDF font.
    c = book.c
    occupied = [(43, bottom, 129, bottom + 20), (513, bottom + 275, 552, bottom + 303)]
    if not regional:
        vertices = [project(xy) for xy in coords]
        candidates = sorted(
            layers[0]["places"], key=lambda f: -f["properties"].get("population", 0)
        )
        seen = set()
        for item in candidates:
            p = item["properties"]
            name = p.get("name:en") or p.get("name", "")
            if not name or name in seen or not name.isascii() or len(name) > 22:
                continue
            x, z = project(item["geometry"]["coordinates"])
            w = c.stringWidth(name, "Helvetica-Bold", 7.5)
            left, right = x - w / 2 - 2, x + w / 2 + 2
            if left < 45 or right > 549 or z < bottom + 7 or z > bottom + 296:
                continue
            if any(
                left < r + 6 and right > l - 6 and z + 10 > b and z - 10 < t
                for l, b, r, t in occupied
            ):
                continue
            if any(left - 4 < u < right + 4 and abs(v - z) < 9 for u, v in vertices):
                continue
            occupied.append((left, z - 6, right, z + 6))
            seen.add(name)
            book.box(left, 842 - z - 5, w + 4, 10, "#fffdf6")
            book.txt(left + 2, 842 - z + 2.6, name, 7.5, "#44555f", True)
            if len(seen) >= 9:
                break
    length = scale_length(scale / 111320, 72)
    width = length * scale / 111320
    book.box(43, 842 - bottom - 20, 84, 20, "#fffdf6")
    book.box(49, 842 - bottom - 5, width, 1.5, "#223c50")
    book.txt(49, 842 - bottom - 8, f"{length/1000:g} km", 8, "#223c50", True)
    book.box(523, 842 - bottom - 298, 20, 16, "#fffdf6")
    book.txt(529, 842 - bottom - 286, "N", 10, "#223c50", True)
