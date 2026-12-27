"""Page layout and projected railway diagrams for the concession book."""

from .basemap import background, labels
from math import cos, radians, hypot
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

INK = "#112e42"
SEA = "#006f69"
GOLD = "#e6ad49"
PAPER = "#faf9f5"
MIST = "#e2efec"
WHITE = "#ffffff"
SLATE = "#466075"
PALETTE = [
    SEA,
    "#c65a25",
    "#4264a1",
    "#982a52",
    "#887221",
    "#743d91",
    "#40834a",
    "#b82c27",
    "#455360",
    "#3087aa",
    "#9e5e30",
]
REPO = "https://github.com/modernecotech/OpenSourceRail/blob/main/"


def money(v):
    return ("-" if v < 0 else "") + f"${abs(v):,.1f}m"


def price(v):
    return ("-" if v < 0 else "") + f"${abs(v):.2f}"


def num(v):
    return f"{v:,.0f}"


class Book:
    def __init__(self, path, city=None):
        self.city = city
        self.c = Canvas(str(path), pagesize=(595, 842), invariant=1, pageCompression=1)
        self.c.setTitle(
            "Iraqi Railway Company | " + (city or "Urban railway concessions")
        )
        self.c.setAuthor("OpenSourceRail / Iraq")
        self.c.setCreator("Iraqi Railway Company planning study")
        self.n = 0
        self.c.showOutline()

    def box(self, x, y, w, h, colour):
        self.c.setFillColor(HexColor(colour))
        self.c.rect(x, 842 - y - h, w, h, fill=1, stroke=0)

    def txt(self, x, y, t, size=11, color=INK, bold=False, right=False, width=None):
        t = str(t)
        font = "Helvetica-Bold" if bold else "Helvetica"
        w = self.c.stringWidth(t, font, size)
        if width and w > width:
            size *= width / w
        if size < 7.2 or y > 816:
            raise ValueError((self.n, t, size, y))
        self.c.setFillColor(HexColor(color))
        self.c.setFont(font, size)
        (self.c.drawRightString if right else self.c.drawString)(x, 842 - y, t)

    def page(self, section, title, key=None, chapter=False):
        if self.n:
            if self.y > 784:
                raise ValueError(("overflow", self.n, self.y))
            self.c.showPage()
        self.n += 1
        key = key or "page" + str(self.n)
        self.c.bookmarkPage(key)
        self.c.addOutlineEntry(
            section if chapter else title, key, 0 if chapter else 1, closed=chapter
        )
        self.box(0, 0, 595, 842, PAPER)
        self.box(0, 0, 595, 7, SEA)
        self.txt(43, 40, section.upper(), 10, SEA, True, width=380)
        self.txt(
            552,
            40,
            "INVESTMENT   /   01" if self.city else "CONTENTS    /    16",
            9,
            SLATE,
            True,
            True,
        )
        self.c.linkRect(
            "Contents",
            "chapter0" if self.city else "contents",
            (448, 790, 554, 819),
            relative=0,
            thickness=0,
        )
        self.box(43, 55, 509, 1, SEA)
        self.txt(43, 98, title, 25, INK, True, width=509)
        self.box(43, 791, 509, 1, SLATE)
        self.txt(
            43,
            810,
            "IRAQI RAILWAY COMPANY     /     CONCESSION STUDY                                    27 DEC 2026",
            9,
            SLATE,
            True,
        )
        self.txt(552, 810, f"{self.n:03}", 10, SEA, True, True)
        self.y = 121

    def h(self, t):
        self.txt(43, self.y + 15, t, 15, SEA, True, width=509)
        self.y += 29

    def p(self, t, size=11.5):
        for line in simpleSplit(t, "Helvetica", size, 506):
            self.txt(43, self.y + size, line, size, INK if size >= 11 else SLATE)
            self.y += size * 1.41
        self.y += 13

    def call(self, t):
        lines = simpleSplit(t, "Helvetica-Bold", 11, 475)
        self.box(43, self.y, 509, 24 + 16 * len(lines), MIST)
        self.box(43, self.y, 4, 24 + 16 * len(lines), SEA)
        for j, line in enumerate(lines):
            self.txt(58, self.y + 21 + 16 * j, line, 11, INK, True)
        self.y += 38 + 16 * len(lines)

    def kpis(self, *pairs):
        step = 509 / len(pairs)
        self.box(43, self.y, 509, 73, INK)
        for j, (v, t) in enumerate(pairs):
            self.txt(55 + j * step, self.y + 32, v, 19, WHITE, True, width=step - 17)
            self.txt(55 + j * step, self.y + 54, t, 10, GOLD, True, width=step - 17)
        self.y += 91

    def table(self, header, rows, widths, height=25, size=10.5, colors=False):
        assert sum(widths) == 509
        for i, row in enumerate([header, *rows]):
            self.box(
                43, self.y, 509, height, INK if i == 0 else WHITE if i % 2 else MIST
            )
            x = 43
            if colors and i:
                self.box(x, self.y, 5, height, PALETTE[i - 1])
            for j, (v, w) in enumerate(zip(row, widths, strict=True)):
                self.txt(
                    x + 10 if not j else x + w - 7,
                    self.y + height * 0.5 + size * 0.34,
                    v,
                    size,
                    WHITE if i == 0 else INK,
                    i == 0 or j == 0,
                    j != 0,
                    w - 16,
                )
                x += w
            self.y += height
        self.y += 16

    def link(self, t, url):
        self.txt(43, self.y + 11, t, 10.5, SEA, True, width=505)
        self.c.linkURL(
            url if url.startswith("https:") else REPO + url,
            (43, 825 - self.y, 552, 845 - self.y),
        )
        self.y += 22

    def image(self, path, height):
        self.c.drawImage(
            str(path) if not hasattr(path, "getSize") else path,
            43,
            842 - self.y - height,
            509,
            height,
            preserveAspectRatio=True,
            anchor="c",
        )
        self.y += height + 15

    def map(self, lines, points, layers, regional=False):
        y = self.y
        self.box(43, y, 509, 303, "#f6f3e9")
        self.box(43, y + 303, 509, 29, MIST)
        coords = [xy for line in lines for xy in line["coords"]]
        lon, lat = zip(*coords)
        mid = (max(lat) + min(lat)) / 2
        scale = min(
            (345 if regional else 461) / ((max(lon) - min(lon)) * cos(radians(mid))),
            265 / (max(lat) - min(lat)),
        )

        centre = (max(lon) + min(lon)) / 2

        def project(xy):
            x, z = xy
            return (
                293 + (x - centre) * cos(radians(mid)) * scale,
                842 - y - 151.5 + (z - mid) * scale,
            )

        bottom = 842 - y - 303
        background(self.c, layers, project, bottom)
        labels(self, layers, project, bottom, coords, regional, scale)
        self.c.saveState()
        self.c.setLineJoin(1)
        self.c.setLineCap(1)
        paths = []
        for line in lines:
            path = self.c.beginPath()
            x, z = project(line["coords"][0])
            path.moveTo(x, z)
            for xy in line["coords"][1:]:
                u, v = project(xy)
                if hypot(u - x, v - z) > 0.42 or xy == line["coords"][-1]:
                    path.lineTo(u, v)
                    x, z = u, v
            paths.append(path)
        for halo in (True, False):
            self.c.setLineWidth(4.5 if halo else 2.6)
            for i, path in enumerate(paths):
                self.c.setStrokeColor(HexColor(WHITE if halo else PALETTE[i]))
                self.c.drawPath(path)
        self.c.setLineWidth(0.8)
        self.c.setStrokeColor(HexColor(INK))
        self.c.setFillColor(HexColor(WHITE))
        for name, xy in points:
            x, z = project(xy)
            self.c.circle(x, z, 2 if len(points) < 120 else 1.35, fill=1)
            if regional:
                dx, dy = {
                    "Karbala": (-29, -10),
                    "Karbala Airport": (-91, 3),
                    "Najaf": (-34, 13),
                    "Al Hindiyah": (0, -10),
                }.get(name, (8, 4))
                w = self.c.stringWidth(name, "Helvetica-Bold", 10)
                self.box(x + dx - 1, 842 - z + dy - 9, w + 2, 11, "#fffdf6")
                self.txt(x + dx, 842 - z + dy, name, 10, INK, True)
                self.c.setFillColor(HexColor(WHITE))
        self.c.restoreState()
        for i, line in enumerate(lines):
            x = 54 + i * min(80, 483 / len(lines))
            self.box(x, y + 316, 11, 4, PALETTE[i])
            self.txt(
                x + 14,
                y + 322,
                line["code"],
                9,
                INK,
                True,
                width=min(64, 483 / len(lines) - 16),
            )
        self.y += 345
