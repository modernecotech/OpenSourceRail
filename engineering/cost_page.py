"""The shared opening illustration in the platform and Iraqi investment books."""

from math import cos, fsum, isclose, radians, sin, sqrt, tan
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.platypus import Flowable

TITLE = "How OpenSourceRail cuts the cost of a railway"
DATA = "cities/Iraq/Iraqi-Railway-Company/cost-basis.json"
LINK = "https://github.com/modernecotech/OpenSourceRail/blob/main/"
INK, SEA, BODY = "#112E42", "#006D65", "#29495B"
MINT, AMBER, GOLD = "#E4F2EF", "#A04921", "#F1BE65"
PAPER = "#FFFFFF"


def dollars(amount):
    return f"${amount:,.1f}m"


class CostPage(Flowable):
    """Fixed-width shared page body. All currency is USD millions."""

    def __init__(self, data):
        super().__init__()
        self.data = data
        self.width, self.height = 500, 651

    def draw(self):
        canvas = self.canv
        x = self.data["stage"]
        bill = x["works_usd_m"]
        total = x["installed_usd_m"]
        if not isclose(fsum(bill.values()), total) or not isclose(
            total / x["km"], x["usd_m_per_km"]
        ):
            raise ValueError("The stage and its purchase orders differ")
        h = self.height

        def box(left, top, w, depth, colour):
            canvas.setFillColor(HexColor(colour))
            canvas.rect(left, h - top - depth, w, depth, stroke=0, fill=1)

        def text(
            left, y, words, size=10, colour=INK, bold=False, right=False, width=500
        ):
            face = "Helvetica-Bold" if bold else "Helvetica"
            extent = canvas.stringWidth(words, face, size)
            if (
                extent > width
                or y > h
                or (left - extent if right else left) < -0.01
                or (left if right else left + extent) > 500.01
            ):
                raise ValueError(("Cost page overflow", words, extent, y))
            canvas.setFont(face, size)
            canvas.setFillColor(HexColor(colour))
            (canvas.drawRightString if right else canvas.drawString)(left, h - y, words)

        def paragraph(left, top, width, words, lines, size=10.6, leading=13.7):
            wrap = simpleSplit(words, "Helvetica", size, width)
            if len(wrap) > lines:
                raise ValueError(("Cost page paragraph", words, len(wrap)))
            for j, line in enumerate(wrap):
                text(left, top + j * leading, line, size, BODY)

        def link(left, bottom, words, url):
            text(left, bottom, words, 9, SEA, True)
            width = canvas.stringWidth(words, "Helvetica-Bold", 9)
            box(left, bottom + 2, width, 0.5, SEA)
            canvas.linkURL(
                url,
                (left, h - bottom - 4, left + width, h - bottom + 10),
                relative=1,
                thickness=0,
            )

        paragraph(
            0,
            10,
            500,
            "Cities in developing countries can design the route, trains and workshops together. "
            "The savings add up across construction, equipment and decades of repairs. Local teams "
            "can keep the railway running with parts they can buy or make again.",
            3,
            11.6,
            15,
        )
        ground = self.data["ground_works"]["Baghdad"]
        text(0, 68, "Standardise the civil works", 12.5, SEA, True)
        paragraph(
            0,
            84,
            260,
            "Cast standard beams and platform panels in reusable moulds. In Baghdad’s six-minute service study, "
            f"{ground['ground_km']:.0f} km of protected ground track cuts the bill for affected structures by "
            f"{ground['structure_change_fraction']:.0%} and the full network cost by {ground['whole_network_change_fraction']:.1%}. "
            "Check drainage, roads and rights of way.",
            5,
        )
        turn = self.data["corner"]
        a, b = turn["fast"], turn["slow"]
        text(0, 164, "Choose speed to fit the street", 12.5, SEA, True)
        paragraph(
            0,
            180,
            260,
            f"A slower bend can avoid a costly diversion. Here the direct civil bill falls {turn['section_fraction']:.1%}. To halve it, the faster route would need another ${turn['avoidable_work_to_halve_usd_m']:.2f}m of work the tighter turn avoids. Survey both paths and check the fleet and timetable.",
            5,
        )
        box(275, 54, 225, 183, MINT)
        text(287, 72, "Inside track between two stops", 11, INK, True)
        self._bend(turn, h)
        for leg, colour, y in ((a, AMBER, 151), (b, SEA, 168)):
            box(288, y - 5, 13, 2.8, colour)
            text(306, y, f"{leg['cap_kmh']:.1f} km/h", 9.5, colour, True)
            text(412, y, f"{leg['radius_m']:.0f} m radius", 9.5, INK, False, True)
            text(487, y, f"{leg['motion_s']:.2f} seconds", 9.5, INK, False, True)
        paragraph(
            287,
            188,
            200,
            f"An extra {turn['delay_s']:.1f} seconds cuts the curved girders "
            f"from {a['beam_screen']['curved_girders']} to {b['beam_screen']['curved_girders']}. "
            f"The extra cost of curving them falls from ${a['beam_screen']['curved_increment_usd']:,.0f} "
            f"to ${b['beam_screen']['curved_increment_usd']:,.0f}. Both designs still need {a['beam_screen']['bays']} spans.",
            4,
            9.6,
            12,
        )

        text(0, 260, "Buy standard components", 12.5, SEA, True)
        paragraph(
            0,
            276,
            236,
            "Use commercial off-the-shelf (COTS) drives, sensors and computers where they meet rail duties. Assemble and repair them locally. Budget for cooling, protection, spares and testing.",
            5,
        )
        text(254, 260, "Reuse our own control software", 12.5, SEA, True)
        paragraph(
            254,
            276,
            246,
            "Reuse in-house software for train protection, doors, dispatch and diagnostics. Standard controllers reduce the need for bespoke boards and paid licences. Keep independent safety checks and long-term support.",
            5,
        )
        box(0, 347, 500, 48, INK)
        text(12, 367, f"Baghdad Stage 1     /     {x['km']:.1f} km", 13, PAPER, True)
        text(
            12,
            383,
            f"{x['stations']} stations and {x['trains']} trains    /    Optimised estimate in {self.data['price_year']} USD",
            9.5,
            PAPER,
        )
        text(488, 367, dollars(total), 15, GOLD, True, True)
        text(488, 383, f"${x['usd_m_per_km']:.2f}m per route km", 10, PAPER, True, True)
        for j, (name, value) in enumerate(bill.items()):
            y = 411 + 15.4 * j
            text(1, y, name, 9.8, INK, width=200)
            box(201, y - 7, 171, 7, MINT)
            box(201, y - 7, 171 * value / max(bill.values()), 7, SEA)
            text(441, y, dollars(value), 10, INK, True, True)
            text(499, y, f"{value/total:.1%}", 9.5, BODY, False, True)
        paragraph(
            0,
            535,
            500,
            f"Finance, start-up costs and reserves bring the first funding need to {dollars(x['uses_usd_m'])}. "
            f"Over 35 years, works, finance charges, operations and renewals total {dollars(fsum(x['concession_usd_m'].values()))} in nominal dollars before tax. Verify with surveys and bids.",
            2,
            10.1,
            13,
        )
        ref = self.data["legacy_imported"]
        opening = self.data["opening"]
        box(0, 562, 500, 1, SEA)
        text(0, 581, "Legacy imported costs", 11.5, SEA, True)
        text(500, 581, "FOR COMPARISON ONLY", 8.5, BODY, True, True)
        paragraph(
            0,
            598,
            500,
            f"Lahore’s Orange Line with imported trains was budgeted at ${ref['usd_m_per_km']:.2f}m/km in {ref['year']}. "
            f"Baghdad’s separate {opening['km']:.2f} km elevated option is ${opening['usd_m_per_km']:.2f}m/km, {ref['gap_fraction']:.0%} lower on paper. "
            "Dates, ground conditions, train capacity and scope differ. The gap cannot establish a saving on the same contract.",
            3,
            10,
            12.5,
        )
        link(0, 646, "Baghdad quantities and cost basis", LINK + "cities/Iraq/COSTS.md")
        link(220, 646, "Lahore works estimate", ref["cost_source"])
        link(379, 646, "Lahore project scope", ref["scope_source"])

    def _bend(self, turn, h):
        """True-scale plan detail around the intersection of the tangents."""
        c = self.canv
        c.saveState()
        c.translate(387.5, h - 85)
        angle = radians(turn["turn_degrees"] / 2)
        fast = turn["fast"]["radius_m"]
        scale = 97 / (fast * sin(angle) * 1.1)
        c.setStrokeColor(HexColor("#7A9396"))
        c.setDash(2, 2)
        c.setLineWidth(0.9)
        for sign in (-1, 1):
            c.line(sign * 97, -97 * tan(angle), 0, 0)
        c.setDash()
        for leg, colour in ((turn["fast"], AMBER), (turn["slow"], SEA)):
            r = leg["radius_m"] * scale
            c.setLineWidth(2.6)
            c.setStrokeColor(HexColor(colour))
            p = c.beginPath()
            for j in range(195):
                x = j - 97
                y = (
                    sqrt(r * r - x * x) - r / cos(angle)
                    if abs(x) < r * sin(angle)
                    else -abs(x) * tan(angle)
                )
                (p.lineTo if j else p.moveTo)(x, y)
            c.drawPath(p, stroke=1, fill=0)
        c.restoreState()
