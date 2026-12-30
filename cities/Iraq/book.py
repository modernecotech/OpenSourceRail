"""Page layout and projected railway diagrams for the concession book."""

from .basemap import background
from . import cartography as charts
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
PALETTE = charts.COLOURS
BRIEF_PAGES = 30
FIRST_CITY_PAGE = BRIEF_PAGES + 3
CITY_PAGES = 15
REPO = "https://github.com/modernecotech/OpenSourceRail/blob/main/"


def money(v):
    # Settlement can leave a fraction of a cent on a zero balance.
    display = f"{abs(v):,.1f}"
    return ("-" if v < 0 and display != "0.0" else "") + f"${display}m"


def price(v):
    display = f"{abs(v):.2f}"
    return ("-" if v < 0 and display != "0.00" else "") + f"${display}"


def num(v):
    return f"{v:,.0f}"


class Book:
    def __init__(self, path, city=None):
        self.city = city
        self.navigation = None
        self.outline = []
        self.next_group = None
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

    def group(self, name, key):
        """Give the following pages one named expandable bookmark."""
        self.next_group = (name, key)

    def page(self, section, title, key=None, chapter=False):
        if self.n:
            if self.y > 784:
                raise ValueError(("overflow", self.n, self.y))
            self.c.showPage()
        self.n += 1
        page_key = f"page{self.n}"
        self.c.bookmarkPage(page_key)
        if self.next_group is not None:
            name, key = self.next_group
            self.next_group = None
            chapter = True
        else:
            name = section
        if chapter:
            key = key or page_key
            self.c.bookmarkPage(key)
            self.c.addOutlineEntry(name, key, 0, closed=True)
            self.outline.append((self.n, key, name))
        elif key and key != page_key:
            self.c.bookmarkPage(key)
        if not chapter or title != name:
            self.c.addOutlineEntry(title, page_key, 1)
        self.box(0, 0, 595, 842, PAPER)
        self.box(0, 0, 595, 7, SEA)
        label = self.navigation or section
        self.txt(43, 40, label.upper(), 10, SEA, True, width=376)
        first = self.n <= BRIEF_PAGES
        home, target = (
            ("GUIDE    /    03", "page3") if first else ("INDEX    /    31", "contents")
        )
        self.txt(552, 40, home, 9.5, SLATE, True, True)
        self.c.linkRect(
            "Reading guide", target, (448, 790, 554, 819), relative=0, thickness=0
        )
        self.box(43, 55, 509, 1, SEA)
        self.txt(43, 98, title, 25, INK, True, width=509)
        self.box(43, 791, 509, 1, SLATE)
        self.txt(
            43,
            810,
            "IRAQI RAILWAY COMPANY     /     FEASIBILITY PROPOSAL                                30 DEC 2026",
            9,
            SLATE,
            True,
        )
        self.txt(552, 810, f"{self.n:03}", 10, SEA, True, True)
        self.y = 121

    def cost_page(self, first):
        from engineering.cost_page import CostPage, TITLE

        self.page("Design and manufacture", TITLE)
        drawing = CostPage(first["cost_basis"])
        drawing.drawOn(self.c, 47, 842 - self.y - drawing.height)
        self.y += drawing.height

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

    def jump(self, title, target, *, size=10.5):
        self.txt(43, self.y + 11, title, size, SEA, True, width=505)
        self.c.linkRect(
            title,
            target,
            (43, 825 - self.y, 552, 845 - self.y),
            relative=0,
            thickness=0,
        )
        self.y += 22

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
                palette = PALETTE if colors is True else colors
                self.box(x, self.y, 5, height, palette[i - 1])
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

    def draw(self, ops):
        y = self.y
        canvas = self.c
        for kind, *values in ops:
            if kind == "path":
                points, colour, width, fill = values
                path = canvas.beginPath()
                u, v = points[0]
                path.moveTo(u + 43, 842 - y - v)
                for u, v in points[1:]:
                    path.lineTo(u + 43, 842 - y - v)
                if fill:
                    path.close()
                    canvas.setFillColor(HexColor(colour))
                else:
                    canvas.setStrokeColor(HexColor(colour))
                    canvas.setLineWidth(width)
                canvas.drawPath(path, fill=int(fill), stroke=int(not fill))
            elif kind == "point":
                u, v, radius, edge, fill = values
                canvas.setLineWidth(0.72)
                canvas.setStrokeColor(HexColor(edge))
                canvas.setFillColor(HexColor(fill))
                canvas.circle(u + 43, 842 - y - v, radius, fill=1)
            elif kind == "box":
                u, v, w, h, c = values
                self.box(u + 43, y + v, w, h, c)
            else:
                u, v, t, size, colour = values
                canvas.setFont("Helvetica-Bold", size)
                canvas.setFillColor(HexColor(colour))
                canvas.drawString(u + 43, 842 - y - v, t)

    def map(self, d, layers=(), *, civil=False, overlay=None, key=None, shift=0):
        """Draw the full dated extent, then add the detailed city layers."""
        y = self.y
        self.box(43, y, 509, 303, charts.PAPER)
        self.box(43, y + 303, 509, 29, MIST)
        project0, ratio = charts.projection(d)

        def project(p):
            u, v = project0(p)
            return u + shift, v

        def xy(p):
            u, v = project(p)
            return u + 43, 842 - y - v

        canvas = self.c
        canvas.saveState()
        clip = canvas.beginPath()
        clip.rect(43, 842 - y - 303, 509, 303)
        canvas.clipPath(clip, stroke=0)
        canvas.setLineJoin(1)
        canvas.setLineCap(1)

        self.draw(charts.context(d["geography"], project))
        if layers:
            background(canvas, layers, xy, 842 - y - 303)
        self.draw(
            overlay(d, project, ratio)
            if overlay
            else charts.content(d, civil, project, ratio)
        )
        canvas.restoreState()
        lines = d["geography"]["cases"]["extended"]["net"]["lines"]
        legend = key or (
            [
                ("Ground level", charts.LEVEL["ground"]),
                ("Viaduct", charts.LEVEL["elevated"]),
                ("Approach ramp", charts.LEVEL["ramp"]),
            ]
            if civil
            else zip(lines, PALETTE)
        )
        for i, (label, colour) in enumerate(legend):
            x = 52 + i * 492 / (len(key) if key else 3 if civil else len(lines))
            self.box(x, y + 315, 10, 4, colour)
            self.txt(x + 14, y + 321, label, 9, INK, True)
        self.y += 345
