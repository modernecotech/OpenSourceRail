import unittest, json, csv, hashlib
from .finance import evaluate, fare, tender, P
from .inputs import HERE
from .regional import region, CITIES

OUT = HERE / "Iraqi-Railway-Company"


class Concessions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((OUT / "accounts.json").read_text())
        cls.rows = cls.data["inputs"][:-1]

    def test_networks(self):
        self.assertEqual(len(set(r["name"] for r in self.rows)), 18)
        (a,) = [r for r in self.rows if r["name"] == "Baghdad"]
        self.assertEqual((a["lines"], a["sites"], a["fleet"]), (8, 256, 227))
        self.assertAlmostEqual(a["km"], 350.254448, 5)
        for r in self.rows:
            if r != a:
                self.assertGreater(r["base"]["land_saved"], 0)
        m, detail = region(self.rows)
        self.assertEqual(m, self.data["inputs"][-1])
        self.assertEqual(
            m["fleet"],
            detail["fleet"] + sum(a["fleet"] for a in self.rows if a["name"] in CITIES),
        )
        self.assertAlmostEqual(
            self.data["regional_substitution"]["km"] - self.data["standalone"]["km"],
            detail["km"],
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
        d = next(a for a in self.rows if a["name"] == "Diwaniyah")
        self.assertTrue(tender(d)[0]["screen"])
        self.assertFalse(tender(d, 0.5)[0]["screen"])
        self.assertAlmostEqual(tender(d)[0]["equity_npv"], 47.34613, 4)

    def test_annual(self):
        with (OUT / "scenarios.csv").open() as f:
            cases = {(a["name"], a["scenario"]): a for a in csv.DictReader(f)}
        with (OUT / "annual.csv").open() as f:
            reader = csv.DictReader(f)
            for key, case in cases.items():
                debt = fund = pv = 0.0
                for year in range(1, 36):
                    row = next(reader)
                    self.assertEqual((row.pop("name"), row.pop("scenario")), key)
                    x = {k: float(v) for k, v in row.items()}
                    self.assertEqual(x["year"], year)
                    self.assertAlmostEqual(debt * float(case["rate"]), x["interest"], 5)
                    debt += x["draw"] + x["interest"] - x["debt_service"]
                    fund += x["reserve"] - x["renewal_or_exit"] - x["release"]
                    self.assertGreaterEqual(fund, -1e-5)
                    self.assertAlmostEqual(debt, x["debt_balance"], 5)
                    pv += x["equity_cash"] / (1 + P["hurdle"]) ** year
                self.assertAlmostEqual(pv, float(case["equity_npv"]), 5)
                self.assertAlmostEqual(debt, 0, 5)
                self.assertAlmostEqual(fund, 0, 5)
            self.assertIsNone(next(reader, None))

    def test_sources(self):
        receipt = json.loads((OUT / "manifest.json").read_text())
        for key, root in [("inputs", HERE.parents[1]), ("outputs", HERE)]:
            for path, digest in receipt[key].items():
                self.assertEqual(
                    hashlib.sha256((root / path).read_bytes()).hexdigest(), digest
                )
