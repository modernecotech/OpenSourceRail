import csv
from functools import cache
import hashlib
from importlib.util import find_spec
import json
import os
import subprocess
import unittest

from .finance import evaluate, fare, priced, P
from .inputs import HERE
from .regional import region, CITIES
from .report import directory
from .survey import NAMES, REGION

OUT = HERE / "data"
COMPANY = HERE / "Iraqi-Railway-Company"
BOOK = COMPANY / "Investment-plan.pdf"
BRIEF = COMPANY / "Investor-brief.pdf"


def _pages(path):
    # Keep blank pages, since dropping one would hide a broken printed range.
    text = subprocess.check_output(["pdftotext", "-layout", str(path), "-"]).decode()
    return text.removesuffix("\f").split("\f")


@cache
def _book():
    return _pages(BOOK)


def _label(name):
    return "Central Euphrates" if name == REGION else name


class Concessions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((OUT / "accounts.json").read_text())
        cls.rows = cls.data["inputs"][:-1]

    def test_networks(self):
        self.assertEqual(len(set(r["name"] for r in self.rows)), 18)
        (a,) = [r for r in self.rows if r["name"] == "Baghdad"]
        self.assertEqual((a["lines"], a["sites"], a["fleet"]), (8, 291, 317))
        self.assertAlmostEqual(a["km"], 455.930921, 5)
        for r in self.rows:
            if r != a:
                self.assertGreater(r["optimised"]["land_saved"], 0)
        m, detail = region(
            [
                {
                    k: v
                    for k, v in r.items()
                    if k not in ("trip_km", "blocks", "strips", "markets", "travel")
                }
                for r in self.rows
            ]
        )
        self.assertEqual(
            m, {k: v for k, v in self.data["inputs"][-1].items() if k in m}
        )
        self.assertEqual(m["fleet"], detail["fleet"])
        self.assertAlmostEqual(m["km"], detail["km"])
        self.assertEqual((m["lines"], m["sites"], m["fleet"]), (10, 156, 240))
        self.assertEqual(set(detail["city_networks"]), set(CITIES))
        self.assertEqual(
            (detail["fare_zones"], detail["transfer_entry_charge"]), (1, 0)
        )

    def test_fares_and_finance(self):
        self.assertEqual(fare(1), 1.2)
        self.assertEqual(fare(3 + 2), 2)
        with self.assertRaises(ValueError):
            fare(0)
        for r in self.rows:
            low = evaluate(r, rate=0.07)[0]
            high = evaluate(r, rate=0.075)[0]
            self.assertLess(high["equity_npv"], low["equity_npv"])
            self.assertAlmostEqual(high["uk_target"], 0.2 * high["contract"])
            self.assertAlmostEqual(high["loan"], 0.85 * high["contract"])
            self.assertAlmostEqual(
                high["annual_paid_m"] * high["ticket"], high["fares"]
            )
            self.assertFalse(high["screen"])
            self.assertIs(priced(r)["bid"], r["optimised"])
            self.assertFalse({"low", "base", "high"}.intersection(r))
            with self.assertRaises(KeyError):
                evaluate(r, case="high")

    def test_strip_exclusions(self):
        from .estate import clear_runs

        self.assertEqual(
            list(
                clear_runs(0, 1000, [(-20, 100), (400, 510), (500, 600), (900, 1100)])
            ),
            [(100, 400), (600, 900)],
        )
        self.assertEqual(list(clear_runs(150, 230, [(110, 250)])), [])
        for r in self.data["inputs"]:
            for s in r["strips"]:
                self.assertAlmostEqual(s["end_m"] - s["start_m"], s["blocks"] * 100)
            self.assertEqual(
                r["blocks"], int(0.30 * sum(s["blocks"] for s in r["strips"]))
            )

    def test_independent(self):
        from .capital import equity
        from .independent import options, passes

        self.assertNotIn("standalone", self.data)
        with (OUT / "independent.csv").open() as f:
            terms = {r["network"]: r for r in csv.DictReader(f)}
        self.assertEqual(len(terms), 19)
        for r in self.data["inputs"]:
            n = r["name"]
            cases = {a["scenario"]: (a, c) for a, c in options(r)}
            a, c = cases["independent"]
            e = equity(a, c)
            self.assertEqual(a, self.data["independent"][n])
            self.assertGreater(e["irr"], P["hurdle"])
            self.assertGreater(a["steady_cash_per_trip"], 0)
            self.assertAlmostEqual(e["npv"], float(terms[n]["npv"]))
            self.assertAlmostEqual(e["later_calls"], 0)
            self.assertAlmostEqual(e["loan"], equity(*cases["matched overrun"])["loan"])
            self.assertAlmostEqual(
                cases["matched overrun"][0]["installed"], 1.1 * a["installed"]
            )
            self.assertGreaterEqual(a["availability"], 0)
            self.assertAlmostEqual(a["loan"], 0.80 * a["installed"])
            self.assertAlmostEqual(e["construction_cash"], 0.20 * a["installed"])
            self.assertAlmostEqual(
                e["total_equity_calls"], -sum(min(v, 0) for v in e["flows"])
            )
            self.assertAlmostEqual(e["roi"], sum(e["flows"]) / e["total_equity_calls"])
            self.assertAlmostEqual(
                e["annual_cash_yield"],
                (
                    a["fares"]
                    + a["commercial"]
                    + a["availability"]
                    - a["opex"]
                    - a["reserve"]
                    - a["annual_payment"]
                )
                / e["total_equity_calls"],
            )
            self.assertAlmostEqual(
                a["ticket"], fare(a["stops"]) + a["trip_km"] * a["km_rate"]
            )
            self.assertLess(
                a["annual_paid_m"], cases["matched base"][0]["annual_paid_m"]
            )
            self.assertEqual(a["load"], 1.0)
            self.assertEqual(passes(cases["matched private"]), not a["availability"])
            from .mobility import plan, D

            self.assertEqual(a["cost_basis"], "optimised")
            self.assertNotIn("capital_weight", a)
            self.assertNotIn("price_reduction", terms[n])
            current = plan(r)
            self.assertEqual(a["fleet"], current["fleet"])
            self.assertGreaterEqual(a["fleet"], r["fleet"])
            self.assertAlmostEqual(
                sum(m["trips"] for m in current["markets"]), current["trips"]
            )
            self.assertLessEqual(current["intervals"], current["capacity"])
            self.assertFalse(a["frequency_hold"])
            # More solar power can lower the electricity bill at unchanged
            # frequency. Reconcile the actual operational change in either direction.
            self.assertAlmostEqual(
                a["extra_operations"], current["bid"]["opex"] - r["optimised"]["opex"]
            )
            self.assertGreater(current["bid"]["opex"], 0)
            self.assertGreaterEqual(a["extra_infrastructure"], 0)
            for x in current["service"]:
                self.assertLessEqual(x["peak"], x["usable"])
                self.assertGreaterEqual(x["peak"], x["common_profile_peak"])
                origin = next(
                    l
                    for g in r["travel"]
                    if g["name"] == x["group"]
                    for l in g["services"]
                    if l["code"] == x["line"]
                )
                self.assertGreaterEqual(
                    x["active"] * x["seconds"],
                    origin["minutes"] * 60 * origin["circuits"] - 1e-6,
                )
                self.assertAlmostEqual(
                    x["train_km"], origin["train_km"] * x["tph"] / origin["tph"]
                )
                ratio = 1 if x["gaps"] == 1 else D["section"]
                stops = current["markets"][current["service"].index(x)]["stops"]
                self.assertAlmostEqual(
                    x["common_profile_peak"] * 11 * 1.8 * ratio,
                    x["daily"] * stops / x["gaps"],
                )
            if n == "Sulaymaniyah":
                self.assertEqual(a["fleet"], 87)
                strong = cases["matched strong"][0]
                self.assertEqual((strong["fleet"], strong["max_tph"]), (104, 20))
                self.assertFalse(strong["frequency_hold"])
            if n in D["targets"]:
                for k, target in zip(("low", "high"), D["targets"][n]):
                    check = cases["matched range " + k][0]
                    self.assertAlmostEqual(check["annual_paid_m"] * 1e6 / 365, target)
                    if check["frequency_hold"]:
                        self.assertFalse(passes(cases["matched range " + k]))
            if n in ("Baghdad", "Mid-Euphrates"):
                for case in ("matched ten percent fewer", "matched lower leverage"):
                    self.assertTrue(passes(cases[case]))
                self.assertTrue(passes(cases["matched resilient"]))
                self.assertTrue(passes(cases["matched walk"]))
                walk = cases["matched walk"][0]
                self.assertAlmostEqual(walk["installed"], a["installed"])
                self.assertEqual(walk["fleet"], a["fleet"])
                self.assertLess(walk["annual_paid_m"], a["annual_paid_m"])
                self.assertAlmostEqual(
                    walk["min_dscr"], 2.30 if n == "Baghdad" else 2.26, places=2
                )
                self.assertGreater(
                    walk["annual_paid_m"] * 1e6 / 365, a["investor_minimum_daily"]
                )
                self.assertEqual(a["availability"], 0)
                prior = cases["matched prior bid"][0]
                self.assertGreater(a["annual_paid_m"], prior["annual_paid_m"])
                self.assertGreater(a["installed"], prior["installed"])
            if n == "Mid-Euphrates":
                self.assertEqual((a["fleet"], a["max_tph"]), (267, 13))
                self.assertEqual({l["group"] for l in current["service"]}, {n})
                self.assertTrue(
                    {"E1", "E2", "E3"} <= {l["line"] for l in current["service"]}
                )
                upper = cases["matched range high"][0]
                self.assertFalse(upper["frequency_hold"])
                self.assertEqual((upper["fleet"], upper["max_tph"]), (336, 17))
            if n == "Baghdad":
                for key, limit in [
                    ("matched concentrated", 22),
                    ("matched range high", 17),
                    ("matched strong", 17),
                ]:
                    self.assertEqual(cases[key][0]["max_tph"], limit)
                    self.assertEqual(passes(cases[key]), limit <= 30)
            if n == "Baghdad":
                with self.assertRaises(ValueError):
                    plan(r, 6)
                self.assertEqual(a["active_trains"], 300)
                self.assertAlmostEqual(a["annual_paid_m"] * 1e6 / 365, 2500000)
            flat = cases["matched flat"][1]
            frozen = cases["matched frozen fares"][1]
            for row, fixed, capped in zip(c, flat, frozen):
                factor = 1.03 ** max(0, row["year"] - a["build"] - 1)
                for key in ("fares", "opex", "commercial", "renewal_or_exit"):
                    self.assertAlmostEqual(row[key], fixed[key] * factor)
                self.assertAlmostEqual(row["debt_service"], fixed["debt_service"])
                self.assertAlmostEqual(capped["fares"], fixed["fares"])
                self.assertAlmostEqual(capped["opex"], row["opex"])
            lease = cases["matched leases"][0]
            half = cases["matched half orders"][0]
            prev = cases["matched previous"][0]
            extra = cases["matched more staff"][0]
            self.assertEqual(a["driver_posts"], 0)
            self.assertEqual(a["first_service_year"], 2027 + r["build"])
            self.assertEqual(a["security_posts"], r["sites"])
            self.assertEqual(extra["security_posts"], 2 * r["sites"])
            self.assertEqual(extra["admin_fte"], 2 * a["admin_fte"])
            self.assertGreater(extra["opex"], a["opex"])
            self.assertEqual(extra["loan"], a["loan"])
            self.assertAlmostEqual(
                a["installed"] - prev["installed"], a["automation_capex"]
            )
            self.assertAlmostEqual(
                a["opex"] - prev["opex"],
                a["rail_payroll"]
                + a["systems_support"]
                - a["removed_payroll"]
                + a["shop_fixed"]
                - prev["shop_fixed"],
            )
            for count, hours, staff in [
                (r["sites"], 18, a["security_fte"]),
                (r["sites"], 8, a["station_staff"]),
                (r["blocks"], 8, a["street_staff"]),
            ]:
                self.assertLessEqual(count * hours * 365, staff * 1800)
                self.assertGreater(count * hours * 365, (staff - 1) * 1800)
            self.assertEqual(a["shops"] + a["other"], 0)
            self.assertEqual(a["station_m2"], 120 * r["sites"])
            self.assertEqual(a["owned_m2"], 120 * r["blocks"])
            self.assertAlmostEqual(
                a["retail"] + a["services"],
                0.75 * (lease["retail"] + lease["services"]),
            )
            self.assertAlmostEqual(a["station_orders_m"], a["annual_paid_m"] * 0.05)
            self.assertAlmostEqual(a["street_orders_m"], r["blocks"] * 365 * 180 / 1e6)
            self.assertAlmostEqual(a["installed"] - lease["installed"], a["fitout"])
            self.assertEqual(a["buyer_loan"], lease["buyer_loan"])
            self.assertEqual(a["shop_fixed"], half["shop_fixed"])
            self.assertAlmostEqual(
                a["shop_net"] + a["shop_fixed"],
                2 * (half["shop_net"] + half["shop_fixed"]),
            )
            self.assertAlmostEqual(e["working"], a["opex"] / 4 + a["shop_stock"])
            for x in c:
                self.assertAlmostEqual(
                    x["commercial"],
                    x["shop_sales"] - x["shop_variable"] + x["property_income"],
                )
                self.assertEqual(
                    x["shop_fixed"],
                    a["shop_fixed"] * x["cost_index"] if x["year"] > a["build"] else 0,
                )
            self.assertEqual(a["area"], r["blocks"] * 480)
            self.assertEqual(cases["matched station"][0]["area"], 0)
            self.assertEqual(cases["matched no rent"][0]["commercial"], 0)
            self.assertEqual(cases["matched no rent"][0]["installed"], a["installed"])
            self.assertNotIn("matched central", cases)
            self.assertAlmostEqual(
                -e["flows"][0],
                e["formation"] + a["buyer_deposit"] + a["signing_charges"],
            )
            self.assertAlmostEqual(a["buyer_deposit"], 0.15 * a["contract"])
            self.assertAlmostEqual(a["credit_premium"], 0.05 * a["buyer_loan"])
            self.assertAlmostEqual(
                a["standby_fees"], a["loan"] * 0.005 * (a["build"] + 1) / 2
            )
            self.assertAlmostEqual(
                c[-1]["renewal_or_exit"] / c[-1]["cost_index"],
                P["handback_share"] * a["installed"],
            )
            self.assertAlmostEqual(a["buyer_loan"], a["contract"] * 0.85)
            self.assertAlmostEqual(a["loan"], a["buyer_loan"] + a["partner"])
            for x in c:
                self.assertEqual(
                    x["service_fee"], a["availability"] if x["year"] > a["build"] else 0
                )
                self.assertAlmostEqual(
                    x["available"],
                    x["fares"]
                    + x["commercial"]
                    + x["service_fee"]
                    - x["opex"]
                    - x["reserve"],
                )
            for offset in (-1, 0):
                daily = a["investor_minimum_daily"] + offset
                ratio = daily * 365 / 1e6 / a["annual_paid_m"]
                net = [
                    v
                    + (x["fares"] + x["paid_m"] * x["cost_index"] * 0.05 * 3.25 * 0.45)
                    * (ratio - 1)
                    for v, x in zip(e["flows"][1:], c)
                ]
                pv = e["flows"][0] + sum(v / 1.12**t for t, v in enumerate(net, 1))
                cover = min(
                    (
                        x["available"]
                        + (
                            x["fares"]
                            + x["paid_m"] * x["cost_index"] * 0.05 * 3.25 * 0.45
                        )
                        * (ratio - 1)
                    )
                    / x["debt_service"]
                    for x in c
                    if x["debt_service"]
                )
                self.assertEqual(pv >= 0 and cover >= 1.30, offset == 0)

    def test_demand_publication(self):
        with (OUT / "demand.csv").open() as f:
            scenarios = {(r["network"], r["scenario"]): r for r in csv.DictReader(f)}
        with (OUT / "service.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(scenarios), 69)
        for key, case in scenarios.items():
            lines = [x for x in rows if (x["network"], x["scenario"]) == key]
            self.assertAlmostEqual(
                sum(float(x["paid_daily"]) for x in lines), float(case["paid_daily"])
            )
            self.assertEqual(sum(int(x["active"]) for x in lines), int(case["active"]))
            self.assertEqual(
                int(case["fleet"]), int(case["active"]) + int(case["spares"])
            )
            self.assertEqual(
                case["review"] == "Frequency hold", float(case["max_tph"]) > 30
            )
            for line in lines:
                self.assertGreaterEqual(float(line["usable"]), float(line["peak"]))
                self.assertGreaterEqual(
                    float(line["active"]) * float(line["seconds"]) + 1e-6,
                    float(line["cycle_minutes"]) * 60 * int(line["circuits"]),
                )
        b = scenarios["Baghdad", "independent"]
        self.assertEqual(int(b["fleet"]), 360)
        self.assertEqual(int(b["active"]), 300)

    def test_staffing_schedule(self):
        with (OUT / "staffing.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 38)
        for row in rows:
            self.assertEqual(int(row["driver_posts"]), 0)
            a = self.data["independent"][row["network"]]
            self.assertAlmostEqual(
                float(row["automation_capex"]), 1 + 0.075 * int(row["sites"])
            )
            if row["scenario"] == "independent":
                self.assertAlmostEqual(float(row["annual_opex"]), a["opex"])
            if row["network"] == "Baghdad":
                self.assertEqual(float(row["removed_payroll"]), 0)
            self.assertGreater(float(row["systems_support"]), 0)

    def test_annual(self):
        with (OUT / "scenarios.csv").open() as f:
            cases = {(a["name"], a["scenario"]): a for a in csv.DictReader(f)}
        with (OUT / "annual.csv").open() as f:
            reader = csv.DictReader(f)
            for key, case in cases.items():
                partner = debt = fund = pv = 0.0
                for year in range(1, 36):
                    row = next(reader)
                    self.assertEqual((row.pop("name"), row.pop("scenario")), key)
                    x = {k: float(v) for k, v in row.items() if v != ""}
                    self.assertEqual(x["year"], year)
                    self.assertAlmostEqual(
                        (debt - partner) * float(case["rate"]) + partner * 0.09,
                        x["interest"],
                        5,
                    )
                    if "partner_interest" in x:
                        self.assertAlmostEqual(x["partner_interest"], partner * 0.09, 5)
                        partner += (
                            x["partner_draw"]
                            + x["partner_interest"]
                            - x["partner_service"]
                        )
                        self.assertAlmostEqual(partner, x["partner_balance"], 5)
                        self.assertAlmostEqual(
                            x["debt_balance"], partner + x["buyer_balance"], 5
                        )
                        self.assertAlmostEqual(
                            x["equity_cash"],
                            x["available"]
                            + x["release"]
                            + x["draw"]
                            - x["capital"]
                            - x["fees"]
                            - x["debt_service"],
                            5,
                        )
                    debt += x["draw"] + x["interest"] - x["debt_service"]
                    fund += x["reserve"] - x["renewal_or_exit"] - x["release"]
                    self.assertGreaterEqual(fund, -1e-5)
                    self.assertAlmostEqual(debt, x["debt_balance"], 5)
                    pv += x["equity_cash"] / (1 + P["hurdle"]) ** year
                self.assertAlmostEqual(pv, float(case["equity_npv"]), 5)
                self.assertAlmostEqual(partner, 0, 5)
                self.assertAlmostEqual(debt, 0, 5)
                self.assertAlmostEqual(fund, 0, 5)
            self.assertIsNone(next(reader, None))

    def test_origin_exercise(self):
        with (OUT / "origin-budget.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 190)
        for r in self.data["inputs"]:
            a = self.data["independent"][r["name"]]
            selected = [x for x in rows if x["network"] == r["name"]]
            self.assertEqual(len(selected), 10)
            self.assertTrue(all(x["verified_origin"] == "Pending" for x in selected))
            for group, share in (("UK", 0.2), ("Iraq or other", 0.8)):
                subtotal = sum(
                    float(x["budget_usd_m"])
                    for x in selected
                    if x["origin_target"] == group
                )
                self.assertAlmostEqual(subtotal, a["contract"] * share)
            self.assertAlmostEqual(
                a["construction_equity"] + a["loan"],
                a["installed"] + a["signing_charges"] + a["standby_fees"],
            )

    def test_overview_layers(self):
        """Check the actual map area on the second page of every city chapter."""
        from io import BytesIO
        from PIL import Image

        for name, _, start, _ in list(directory(NAMES))[:19]:
            page = str(start + 1)
            with self.subTest(city=name, page=page):
                raster = subprocess.check_output(
                    [
                        "pdftoppm",
                        "-f",
                        page,
                        "-l",
                        page,
                        "-singlefile",
                        "-r",
                        "144",
                        "-x",
                        "86",
                        "-y",
                        "424",
                        "-W",
                        "1018",
                        "-H",
                        "604",
                        str(BOOK),
                    ]
                )
                with Image.open(BytesIO(raster)) as pixels:
                    self.assertEqual(pixels.size, (1018, 604))
                    colours = {
                        rgb: count
                        for count, rgb in pixels.getcolors(pixels.width * pixels.height)
                    }
                    # Development, water and streets must be visible beneath rail.
                    self.assertGreater(colours.get((215, 213, 206), 0), 100)
                    self.assertGreater(colours.get((131, 194, 220), 0), 100)
                    self.assertGreater(colours.get((168, 153, 130), 0), 0)
                    self.assertGreater(colours.get((0, 111, 105), 0), 5)

    def test_investor_route_key_matches_the_map(self):
        from io import BytesIO
        from PIL import Image, ImageColor
        from .stage_publication import PHASE

        from xml.etree import ElementTree

        # Read the whole page. The journey above the table can wrap, so sample
        # each stripe at the height of the actual service label. At 144 dpi
        # the sum of a word's PDF y bounds is its centre in rendered pixels.
        page = ["-f", "4", "-l", "4"]
        boxes = subprocess.check_output(["pdftotext", "-bbox", *page, str(BRIEF), "-"])
        rows = sorted(
            (round(float(w.get("yMin")) + float(w.get("yMax"))), w.text)
            for w in ElementTree.fromstring(boxes).iterfind(".//{*}word")
            if w.text in PHASE and abs(float(w.get("xMin")) - 53) < 0.5
        )
        self.assertEqual([line for _, line in rows], list(PHASE))
        data = subprocess.check_output(
            [
                "pdftoppm",
                *page,
                "-singlefile",
                "-r",
                "144",
                "-x",
                "89",
                "-W",
                "3",
                str(BRIEF),
            ]
        )
        with Image.open(BytesIO(data)) as strip:
            for middle, line in rows:
                pixels = [
                    strip.getpixel((1, y)) for y in range(middle - 17, middle + 18)
                ]
                self.assertGreater(
                    pixels.count(ImageColor.getrgb(PHASE[line])), 30, line
                )

    def test_book(self):
        from .evaluation import folder

        self.assertEqual(set(HERE.rglob("*.pdf")), {BRIEF, BOOK})
        raw = _book()
        brief = _pages(BRIEF)
        self.assertEqual(len(brief), 30)
        for n, (short, long) in enumerate(zip(brief, raw[:30], strict=True), 1):
            self.assertEqual(short, long, f"Different text on brief page {n}")
        pages = [" ".join(p.split()) for p in raw]
        for n, page in enumerate(pages, 1):
            self.assertTrue(page.endswith(f" {n:03}"), f"Printed page {n}")
        self.assertIn("Iraqi Railway Company", pages[0])
        self.assertIn("BAGHDAD / PHASE 1", pages[0])
        opening = " ".join(pages[:30])
        for phrase in (
            "The Baghdad vision",
            "When would the other four lines follow?",
            "reduce net present value for all shareholders by $13.7m",
            "291 stations across 455.9 km",
            "M15, M16, T04, U01",
            "M09 Interchange ring 52.0 42 51 month 45",
            "T01 Airport and Nahrawan 51.3 38 46 month 45",
            "T02 Sab al Bor via Basmaya to Al Hafriyah 85.5 58 69 month 48",
            "T03 Al Nasr Wal Salam via Abu Ghraib to Khan Bani Saad 73.2 48 58 month 45",
            "262.0 km of railway, 171 stations, 224 trains",
            "T02 would have 69 trains, with 58 in service and 11 spare",
            "no tunnels",
            "depot access",
            "90 days",
            "How OpenSourceRail cuts the cost of a railway",
            "Legacy imported costs",
        ):
            self.assertIn(phrase, opening)

        with (OUT / "independent.csv").open() as f:
            names = [r["network"] for r in csv.DictReader(f)]
        self.assertEqual(len(names), 19)
        self.assertEqual(names, list(NAMES))
        self.assertEqual(names, [r["name"] for r in self.data["inputs"]])
        entries = list(directory(names))
        self.assertEqual(len(pages), entries[-1][3])
        self.assertEqual(entries[19][2], 318)
        self.assertIn("Find a city or an engineering drawing", pages[30])
        self.assertIn("How to read a city proposal", pages[31])
        self.assertIn("Route length 262.0 km 455.9 km", pages[31])
        self.assertIn("Revenue days a year 350 365", pages[31])
        self.assertIn("Daily paid trips 750,958 2,500,000", pages[31])
        self.assertIn("Loans as share of works 32.2% 80%", pages[31])
        self.assertIn("Equity through opening $2,294.3m $1,741.2m", pages[31])
        self.assertIn(
            "Only the Phase 1 figures form the shareholder request.", pages[31]
        )
        self.assertIn("Do not add the city accounts", pages[31])
        guide = (COMPANY / "README.md").read_text()
        for path in (
            "Investor-brief.pdf",
            "Investment-plan.pdf",
            "Investment-plan.pdf#page=31",
        ):
            self.assertIn(f"({path})", guide)
        self.assertNotIn("Proposals/", guide)
        rows = [s for s in guide.splitlines() if s.startswith("|") and "#page=" in s]
        index = [" ".join(s.split()) for s in raw[30].splitlines()]
        sections = {}
        previous = 32
        for (name, _, start, end), row in zip(entries, rows, strict=True):
            with self.subTest(section=name):
                self.assertEqual(start, previous + 1)
                self.assertGreaterEqual(end, start)
                label = _label(name)
                span = str(start) if start == end else f"{start}–{end}"
                self.assertIn(label, row)
                if name in names:
                    plan = folder(name) / "README.md"
                    self.assertTrue(plan.is_file(), plan)
                    self.assertIn(f"]({os.path.relpath(plan, COMPANY)})", row)
                self.assertIn(f"[{span}](Investment-plan.pdf#page={start})", row)
                printed = span.replace("–", " to ")
                self.assertTrue(
                    any(
                        s.startswith(label + " ") and s.endswith(" " + printed)
                        for s in index
                    ),
                    (label, printed),
                )
            sections[name] = pages[start - 1 : end]
            previous = end

        self.assertIn("System boundaries", sections["Technical annex"][0])
        plates = sections["Illustrated guide"]
        self.assertIn("Where would the work start?", plates[0])
        self.assertIn("How do you read a railway timetable?", " ".join(plates))
        feeders = sections["Feeder transport"]
        self.assertIn("A return trip on local streets", feeders[0])
        self.assertIn("How many routes survive the return trip?", " ".join(feeders))
        self.assertIn("Why the bus connection matters", feeders[-1])
        for operator in ("London", "Sydney", "Dubai", "Tokyo"):
            self.assertIn(operator, sections["Operating comparisons"][0])

    def test_city_chapters(self):
        with (OUT / "independent.csv").open() as f:
            accounts = list(csv.DictReader(f))
        entries = list(directory(NAMES))
        pages = [" ".join(p.split()) for p in _book()]
        for i, (r, bid) in enumerate(zip(self.data["inputs"], accounts, strict=True)):
            name = r["name"]
            label = _label(name)
            first = 33 + 15 * i
            with self.subTest(city=name):
                self.assertEqual(entries[i][0], name)
                self.assertEqual(bid["network"], name)
                self.assertEqual(entries[i][2:], (first, first + 14))
                chapter = pages[first - 1 : first + 14]
                for n, page in enumerate(chapter, first):
                    self.assertTrue(
                        page.startswith(
                            f"FULL NETWORK STUDY / {label.upper()} INDEX / 31 "
                        ),
                        n,
                    )
                self.assertIn(f"{label} / Full network", chapter[0])
                self.assertIn(f"See page {first + 14} for repayment", chapter[0])
                self.assertIn(f"{float(bid['irr']):.2%}", chapter[0])
                self.assertIn(
                    f"{r['km']:,.1f} km {r['sites']} {bid['fleet']} "
                    f"${float(bid['installed_usd_m']):,.1f}m",
                    chapter[1],
                )
                for j, phrase in enumerate(
                    (
                        "What automation changes",
                        "Protomaps",
                        "Where the tracks can come down to ground",
                        "Routes, journey times and fleet",
                        "Direct orders at the proposed timetable",
                        "haul vehicles",
                        "Passenger market and fares",
                        "driverless trains",
                        "commercial street",
                        "What would the shops earn?",
                        "UK content",
                        "Construction capital and borrowing",
                        "cover the bills?",
                        "35-year cash",
                        "Investment decision",
                    )
                ):
                    self.assertIn(phrase, chapter[j])
                self.assertIn("shopping centre", chapter[7])
                self.assertIn("Lease all units", chapter[9])
                self.assertIn("More staff", chapter[-1])
                self.assertIn("SWOT for this concession", chapter[-1])
                if name == "Baghdad":
                    self.assertIn("includes the Phase 1 routes", chapter[0])
                elif name == REGION:
                    self.assertIn(
                        "replaces the separate Karbala, Hillah and Najaf", chapter[0]
                    )
                elif name in CITIES:
                    self.assertIn("The two plans overlap", chapter[0])

    @unittest.skipUnless(find_spec("pypdf"), "PDF navigation needs pypdf")
    def test_book_navigation(self):
        from pypdf import PdfReader
        from .book import REPO

        book, brief = PdfReader(BOOK), PdfReader(BRIEF)
        # Text equality alone would miss a missing drawing or changed map.
        for n, page in enumerate(brief.pages):
            self.assertEqual(
                page.get_contents().get_data(),
                book.pages[n].get_contents().get_data(),
                f"Drawing commands on page {n + 1}",
            )
        destinations = {
            p.indirect_reference.idnum: n for n, p in enumerate(book.pages, 1)
        }
        sources = {}
        for n, page in enumerate(book.pages, 1):
            links = {}
            for ref in page["/Annots"]:
                link = ref.get_object()
                if "/Dest" in link:
                    links[link["/Contents"]] = destinations[link["/Dest"][0].idnum]
                elif 33 <= n <= 317:
                    uri = link.get("/A", {}).get("/URI")
                    sources.setdefault(uri, []).append(n)
            self.assertEqual(links["Reading guide"], 3 if n <= 30 else 31, n)
            if n == 31:
                self.assertIn(1, links.values())
                self.assertIn(32, links.values())
                for name, _, start, _ in directory(NAMES):
                    self.assertEqual(links[_label(name)], start, name)
        bookmarks = [
            book.get_destination_page_number(item) + 1
            for item in book.outline
            if not isinstance(item, list)
        ]
        self.assertEqual(
            [n for n in bookmarks if n >= 31],
            [31, *(start for _, _, start, _ in directory(NAMES))],
        )
        for filename, offset in (
            ("annual.csv", 13),
            ("financing.csv", 14),
            ("commercial-sites.csv", 8),
        ):
            url = REPO + "cities/Iraq/data/" + filename
            expected = [33 + 15 * i + offset for i in range(19)]
            self.assertEqual(sources.get(url, []), expected, url)

    @unittest.skipUnless(find_spec("pypdf"), "Chapter extraction needs pypdf")
    def test_chapter_extract(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from pypdf import PdfReader
        from . import publish
        from .book import REPO

        # The CLI's all-city export takes about a minute. Exercise its last
        # chapter and public alias by default. Run all 19 for a packet review.
        full = os.environ.get("OSR_TEST_ALL_EXTRACTS") == "1"
        request = "all" if full else "  CENTRAL Euphrates  "
        chapters = list(directory(NAMES))[:19]
        expected = chapters if full else chapters[-1:]
        home = REPO + "cities/Iraq/Iraqi-Railway-Company/Investment-plan.pdf#page=31"
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()) as output:
            target = Path(tmp) / "exports"
            with self.assertRaisesRegex(ValueError, "Use all"):
                publish.extract("../Baghdad", destination=target)
            # A reordered register or a changed book must fail before export.
            source = Path(tmp) / "fixture"
            data = source / "data"
            data.mkdir(parents=True)
            register = data / "independent.csv"
            register.write_text("network\n" + "\n".join(reversed(NAMES)))
            with self.assertRaisesRegex(ValueError, "order"):
                publish.extract("all", source, target)
            register.write_bytes((OUT / register.name).read_bytes())
            (data / "manifest.json").write_bytes((OUT / "manifest.json").read_bytes())
            (source / COMPANY.name).mkdir()
            (source / COMPANY.name / BOOK.name).write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "publication record"):
                publish.extract("all", source, target)
            self.assertFalse(target.exists())

            publish.extract(request, destination=target)
            self.assertEqual(
                {p.name for p in target.iterdir()},
                {name + ".pdf" for name, *_ in expected},
            )
            for name, _, start, end in expected:
                with self.subTest(city=name):
                    path = target / (name + ".pdf")
                    self.assertIn(f"Pages {start} to {end}   {path}", output.getvalue())
                    self.assertEqual(_pages(path), _book()[start - 1 : end])
                    extract = PdfReader(path)
                    self.assertEqual(
                        extract.metadata.title,
                        _label(name) + " | Independent railway proposal",
                    )
                    self.assertEqual(len(extract.pages), 15)
                    self.assertEqual(
                        [
                            extract.get_destination_page_number(x)
                            for x in extract.outline
                        ],
                        list(range(15)),
                    )
                    for page in extract.pages:
                        urls = [
                            x.get_object().get("/A", {}).get("/URI")
                            for x in page["/Annots"]
                        ]
                        self.assertEqual(urls.count(home), 1)

    def test_pitch(self):
        with (OUT / "investor-capital.csv").open() as f:
            terms = {
                (x["network"], x["case"], x["structure"]): x for x in csv.DictReader(f)
            }
        self.assertEqual(len(terms), 640)
        with (OUT / "investor-cash.csv").open() as f:
            cash = csv.DictReader(f)
            for key, x in terms.items():
                flows = []
                for year in range(36):
                    item = next(cash)
                    self.assertEqual(
                        (item["network"], item["case"], item["structure"]), key
                    )
                    self.assertEqual(int(item["year"]), year)
                    flows.append(float(item["net_equity_usd_m"]))

                def pv(rate):
                    return sum(v / (1 + rate) ** i for i, v in enumerate(flows))

                self.assertAlmostEqual(pv(0.12), float(x["npv"]), 5)
                if x["irr"]:
                    self.assertAlmostEqual(pv(float(x["irr"])), 0, 5)
                self.assertAlmostEqual(
                    float(x["through_opening"]),
                    sum(
                        float(x[k])
                        for k in (
                            "construction_equity",
                            "formation",
                            "working",
                            "debt_reserve",
                        )
                    ),
                    6,
                )
            self.assertIsNone(next(cash, None))
        pilot = terms["Baghdad", "matched buyer", "buyer"]
        self.assertAlmostEqual(float(pilot["irr"]), 0.214274, 5)
        self.assertAlmostEqual(float(pilot["through_opening"]), 4481.394, 3)
        private = terms["Baghdad", "independent", "two loans"]
        self.assertLess(
            float(private["through_opening"]), float(pilot["through_opening"])
        )
        self.assertGreater(float(private["irr"]), float(pilot["irr"]))
        with (OUT / "land-concession.csv").open() as f:
            land = list(csv.DictReader(f))
        self.assertEqual(len(land), 19)
        self.assertTrue(
            all(
                r["annual_land_rent_usd"] == "0"
                and "depots" in r["rights"]
                and "factories" in r["rights"]
                for r in land
            )
        )
        for x in land:
            self.assertGreater(float(x["depot_m2"]), 0)
            self.assertGreater(float(x["precast_yard_m2"]), 0)
            self.assertGreater(float(x["vehicle_floor_m2"]), 0)
            self.assertEqual(
                int(x["fleet"]), self.data["independent"][x["network"]]["fleet"]
            )

    def test_parallel_cash(self):
        deals = json.loads((OUT / "pilot-financing.json").read_text())["cases"]
        self.assertEqual(
            deals["target"]["payments"], deals["lower traffic"]["payments"]
        )
        for k, d in deals.items():
            balance = 0
            pv = -d["signing_cash"]
            self.assertAlmostEqual(-pv, d["seed"] + d["upfront_charges"] + d["deposit"])
            covers = []
            for x in d["annual"]:
                balance = (
                    balance * (1 + d["rate"]) + x["partner_draw"] - x["partner_service"]
                )
                self.assertAlmostEqual(x["partner_balance"], balance, 5)
                self.assertAlmostEqual(
                    x["partner_draw"] + x["buyer_draw"], x["capital"], 5
                )
                service = x["partner_service"] + x["buyer_service"]
                if service:
                    covers.append(x["available"] / service)
                net = (
                    x["available"]
                    - service
                    + x["exit_release"]
                    - x["fee"]
                    - x["liquidity_deposit"]
                )
                self.assertAlmostEqual(x["equity_cash"], net)
                pv += net / (1 + d["irr"]) ** x["year"]
            self.assertAlmostEqual(pv, 0, 5)
            self.assertAlmostEqual(min(covers), d["minimum"])
            self.assertGreaterEqual(min(covers), 1.3)
            if k == "lower traffic":
                self.assertLess(min(covers), deals["target"]["minimum"])
                self.assertAlmostEqual(min(covers), 2.732880, places=5)
            self.assertAlmostEqual(balance, 0, 5)
        self.assertAlmostEqual(deals["target"]["through_opening"], 1126.92, 2)

    def test_sources(self):
        receipt = json.loads((OUT / "manifest.json").read_text())
        for key, root in [("inputs", HERE.parents[1]), ("outputs", HERE)]:
            for path, digest in receipt[key].items():
                self.assertEqual(
                    hashlib.sha256((root / path).read_bytes()).hexdigest(), digest
                )
