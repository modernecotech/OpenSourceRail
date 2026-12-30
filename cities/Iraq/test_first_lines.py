"""Reconcile first services without relying on the words in the proposal."""

from collections import Counter
import csv, json, math, unittest, subprocess
from .first_routes import load_survey, PILOT, ranked
from .first_cash import capacity, engineering, preparation, run, trips
from .finance import P
from .inputs import study


class FirstServices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = load_survey()
        cls.cases = cls.records["cases"]
        cls.summary = json.loads((PILOT / "summary.json").read_text())
        cls.choices = cls.summary["candidate"]

    def test_selection_and_urban_identity(self):
        s = self.summary
        self.assertFalse(s["physical_acceptance"] or s["commercial_approval"])
        self.assertEqual(
            (s["windows"], s["eligible"], s["comparisons"]), (1599, 1536, 22)
        )
        self.assertEqual(s["survey"], self.records["survey_id"])
        self.assertEqual(len(self.records["shortlist"]), 18)
        rows = self.records["windows"]
        top = ranked(rows)
        self.assertEqual(
            (top["city"], top["line"], top["calls"]), ("Baghdad", "M09", 10)
        )
        self.assertEqual((top["short_walk"], top["long_walk"]), (320016.3, 770299.8))
        for r in rows:
            self.assertTrue(8 <= r["route_km"] <= 12)
            self.assertTrue(6 <= len(set(r["stops"])) == r["calls"] <= 12)
            self.assertLessEqual(r["short_walk"], r["long_walk"])
        for item in self.cases.values():
            parent = study(item["city"])
            self.assertEqual(item["parent"], parent["study_id"])
            source = parent["geography"]["cases"]["extended"]["net"]
            for k, line in item["net"]["lines"].items():
                original = source["lines"][k]
                calls = line["station_ids"]
                self.assertFalse(line["loop"])
                start = original["station_ids"].index(calls[0])
                self.assertEqual(
                    calls, (original["station_ids"] * 2)[start : start + len(calls)]
                )
                for end, i in ((0, 0), (-1, -1)):
                    self.assertEqual(
                        line["geometry"][i],
                        source["stations"][calls[end]]["coordinates"],
                    )
                pos = original["station_chainage_km"]
                self.assertAlmostEqual(
                    line["one_way_km"],
                    (pos[calls[-1]] - pos[calls[0]]) % original["one_way_km"],
                    places=5,
                )

    def test_joint_opening(self):
        pair = self.cases["Together"]
        net = pair["net"]
        self.assertEqual(len(net["stations"]), 20)
        (cross,) = net["transfers"]
        self.assertEqual(
            [l["station_ids"].index(cross["id"]) + 1 for l in net["lines"].values()],
            [4, 5],
        )
        self.assertEqual(pair["access"]["short_walk"], 504334.3)
        self.assertAlmostEqual(
            max(x.get("combined_short", 0) for x in self.records["windows"]),
            pair["access"]["short_walk"],
        )
        self.assertLess(
            pair["access"]["short_walk"],
            sum(self.cases[x]["access"]["short_walk"] for x in ("First", "Crossing")),
        )
        self.assertAlmostEqual(
            sum(trips(self.cases, "Together")["shares"].values()), 1.12
        )
        with (PILOT / "stations.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 21)
        self.assertEqual(
            [r["line"] + r["call"] for r in rows if r["building_check"]],
            ["M094", "T031", "T035"],
        )
        self.assertTrue(any(r["nearby_arabic"] for r in rows))
        geo = json.loads((PILOT / "network.geojson").read_text())
        self.assertEqual(
            Counter(x["geometry"]["type"] for x in geo["features"]),
            dict(LineString=2, Point=20),
        )

    def test_integer_revenue_boundary(self):
        for k, lower, limit in (
            ("First", 30456, 209849),
            ("Together", 55493, 326295),
        ):
            case = self.cases[k]
            journey = trips(self.cases, k)
            first, *_, last = engineering(case)
            params = preparation(k, case, journey, last, first, "optimised")
            for paid, pass_case in ((lower - 1, False), (lower, True)):
                a, c, e, _ = run(
                    params, journey, "boundary", paid, km_price=0.30, debt=0.60
                )
                self.assertEqual(a["investor_minimum_daily"], lower)
                self.assertEqual(
                    e["min_dscr"] >= P["coverage"] and e["npv"] >= 0, pass_case
                )
                self.assertAlmostEqual(a["annual_paid_m"] * 1e6, 350 * paid)
            self.assertEqual(capacity(700, 120, journey, 0.08), limit)
            full_volume = self.choices[k]["field"]["paid"]
            self.assertLess(lower, full_volume)
            self.assertLess(capacity(276, 120, journey, 0.08), full_volume)
            self.assertLess(capacity(700, 120, journey, 0.10), full_volume)
            with self.assertRaises(ValueError):
                capacity(700, 120, journey, 0)

    def test_finance_and_peak_decisions_are_independent(self):
        m = self.choices["First"]
        p = self.choices["Together"]
        t = {(r["trial"], r["headway_s"]): r for r in m["scenarios"]}
        self.assertEqual(
            [k for k, v in t.items() if k[0] == "field test" and v["clear"]],
            [("field test", 120)],
        )
        self.assertTrue(t["field test", 180]["finance_pass"])
        self.assertFalse(t["field test", 180]["peak_pass"])
        self.assertTrue(t["lower volume", 150]["clear"])
        self.assertTrue(t["lower volume", 120]["clear"])
        self.assertTrue(m["field"]["clear"])
        self.assertTrue(p["field"]["clear"])
        self.assertAlmostEqual(p["field"]["cover"], 10.470316, places=5)
        self.assertEqual(m["field"]["paid"], 183943)
        self.assertAlmostEqual(
            m["field"]["required_reference_capture"], 0.024836, places=4
        )
        self.assertAlmostEqual(
            t["interest and lower volume", 120]["cover"], 7.15, places=2
        )
        self.assertLess(
            t["interest and lower volume", 120]["cover"],
            t["lower volume", 120]["cover"],
        )
        self.assertEqual(t["interest paid", 120]["installed"], m["cost"]["installed"])
        self.assertTrue(t["flat 0.50", 120]["peak_pass"])
        self.assertFalse(t["flat 0.50", 120]["finance_pass"])
        self.assertFalse(t["flat 0.50", 120]["clear"])
        for rate in ("0.20", "0.25", "0.30"):
            unfunded = t[rate + "/km 100% debt", 120]
            self.assertFalse(unfunded["clear"])
            self.assertGreater(unfunded["deposit_shortfall"], 0)
        excess = t["20% capture", 120]
        self.assertTrue(excess["finance_pass"])
        self.assertFalse(excess["peak_pass"])
        for key in (
            "interest paid",
            "overrun",
            "freeze fares",
            "flat 1.50",
            "unhedged",
            "5% capture",
            "flat 0.75",
            "flat 1.00",
        ):
            self.assertTrue(t[key, 120]["clear"])
        self.assertEqual(m["field"]["other"], 0)
        self.assertGreater(t["shops", 120]["net_other"], 0)
        self.assertEqual(t["public service", 120]["service_payment"], 0)
        self.assertEqual(t["public works", 120]["service_payment"], 0)

    def test_accounting(self):
        with (PILOT / "annual.csv").open() as f:
            data = list(csv.DictReader(f))
        for k, item in self.choices.items():
            cost = item["cost"]
            terms = item["terms"]
            inv = item["investor"]
            self.assertEqual(cost["peak"], 30)
            self.assertEqual(cost["runs_per_direction"], 340)
            self.assertAlmostEqual(cost["train_km"], cost["km"] * 2 * 340 * 365)
            self.assertAlmostEqual(
                cost["installed"],
                sum(
                    cost[key]
                    for key in (
                        "direct",
                        "design",
                        "testing",
                        "allowance",
                        "frequency",
                        "sourcing",
                        "automation",
                    )
                ),
            )
            self.assertAlmostEqual(terms["buyer_loan"], terms["contract"] * 0.85)
            self.assertAlmostEqual(terms["uk_target"], terms["contract"] * 0.2)
            self.assertAlmostEqual(
                inv["through_opening"],
                sum(
                    inv[q]
                    for q in (
                        "construction_cash",
                        "formation",
                        "loan_fee",
                        "debt_reserve",
                        "working",
                    )
                ),
            )
            rows = [r for r in data if r["scenario"] == "field test" and r["name"] == k]
            self.assertEqual(len(rows), 36)
            flows = [float(r["sponsor_flow"]) for r in rows]
            self.assertEqual(flows, inv["flows"])
            self.assertAlmostEqual(
                -sum(v for v in flows if v < 0), inv["total_equity_calls"]
            )
            self.assertAlmostEqual(
                sum(v / 1.12**i for i, v in enumerate(flows)), inv["npv"]
            )
            if inv["irr"] is not None:
                self.assertAlmostEqual(
                    sum(v / (1 + inv["irr"]) ** i for i, v in enumerate(flows)),
                    0,
                    places=5,
                )
            bal = 0
            for row in rows[1:]:
                bal += (
                    float(row["draw"])
                    + float(row["interest"])
                    - float(row["debt_service"])
                )
                self.assertAlmostEqual(bal, float(row["debt_balance"]))
                self.assertGreaterEqual(float(row["fund"]), -1e-7)
            self.assertAlmostEqual(bal, 0, places=6)
        self.assertAlmostEqual(
            self.choices["First"]["investor"]["irr"], 0.561414, places=5
        )
        self.assertAlmostEqual(
            self.choices["First"]["cost"]["installed"], 205.535, places=3
        )

    def test_books(self):
        """The short samples belong to the field survey of the four full lines."""

        from .report import directory
        from .survey import NAMES

        _, _, start, end = next(
            r for r in directory(NAMES) if r[0] == "Baghdad fieldwork"
        )
        book = PILOT.parent / "Iraqi-Railway-Company" / "Investment-plan.pdf"
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", str(start), "-l", str(end), str(book), "-"]
        ).decode()
        pages = [" ".join(p.split()) for p in text.removesuffix("\f").split("\f")]
        self.assertEqual(len(pages), end - start + 1)
        self.assertEqual(len(pages), 6)
        guide = (PILOT / "README.md").read_text()
        self.assertIn("cannot open as independent railways", guide)
        self.assertNotIn("Field-book.pdf", guide)
        for n in (start, start + 1):
            self.assertIn(f"(../Iraqi-Railway-Company/{book.name}#page={n})", guide)
        self.assertIn("Where should the survey begin?", pages[0])
        self.assertIn(f"{self.summary['windows']:,} sections", pages[0])
        self.assertIn(f"{self.summary['eligible']:,} reach", pages[0])
        self.assertIn("Survey sections only", pages[1])
        self.assertIn("Neither end of the sample provides a depot site", pages[1])
        people = self.cases["Together"]["access"]["short_walk"]
        self.assertIn(f"{people:,.0f} residents", pages[1])
        self.assertIn("They cannot operate independently", pages[4])
        self.assertIn("Repeat the count on T01 and T02", pages[5])

        # Survey stop numbers restart at one. Check them against the complete
        # passenger lines so the two sample ends cannot become new terminals.
        survey = self.cases["Together"]["net"]
        full = study("Baghdad")["geography"]["cases"]["extended"]["net"]
        transfer = survey["transfers"][0]["id"]
        for code, page in zip(("M09", "T03"), pages[2:4], strict=True):
            short = survey["lines"][code]["station_ids"]
            calls = full["lines"][code]["station_ids"]
            local = short.index(transfer) + 1
            stop = calls.index(transfer) + 1
            first, last = calls.index(short[0]) + 1, calls.index(short[-1]) + 1
            self.assertEqual(short, calls[first - 1 : last])
            self.assertIn(f"{code} {local} {stop} {first} to {last}", pages[1])
            self.assertIn(f"{code} Where to walk and count", page)
            self.assertIn(f"{local}* ", page)
