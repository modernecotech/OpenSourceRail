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
            m["km"] - sum(a["km"] for a in self.rows if a["name"] in CITIES),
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

    def test_independent(self):
        from .capital import equity
        from .independent import options, passes

        self.assertNotIn("standalone", self.data)
        with (OUT / "independent.csv").open() as f:
            terms = {r["network"]: r for r in csv.DictReader(f)}
        self.assertEqual(len(terms), 19)
        for r in self.data["inputs"]:
            n = r["name"]
            trial = tender(r)
            cases = {
                a["scenario"]: (a, c)
                for a, c in options(r, trial[0] if trial else None)
            }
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
            self.assertEqual(
                a["availability"], {"Baghdad": 2405, "Mid-Euphrates": 502}.get(n, 0)
            )
            self.assertEqual(a["load"], 0.95 if n in ("Mosul", "Basra") else 0.75)
            self.assertEqual(passes(cases["fares alone"]), not a["availability"])
            for x in c:
                self.assertEqual(x["commercial"], 0)
                self.assertEqual(
                    x["service_fee"], a["availability"] if x["year"] > a["build"] else 0
                )
                self.assertAlmostEqual(
                    x["available"],
                    x["fares"] + x["service_fee"] - x["opex"] - x["reserve"],
                )
            for offset in (-1, 0):
                daily = a["investor_minimum_daily"] + offset
                ratio = daily * 365 / 1e6 / a["annual_paid_m"]
                net = [v + x["fares"] * (ratio - 1) for v, x in zip(e["flows"][1:], c)]
                pv = e["flows"][0] + sum(v / 1.12**t for t, v in enumerate(net, 1))
                cover = min(
                    (x["available"] + x["fares"] * (ratio - 1)) / x["debt_service"]
                    for x in c
                    if x["debt_service"]
                )
                self.assertEqual(pv >= 0 and cover >= 1.30, offset == 0)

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
                a["installed"] + a["loan"] * P["fee"],
            )

    def test_overview_layers(self):
        """The first proposal map used to have routes on a uniform background."""
        from io import BytesIO
        import subprocess
        from PIL import Image

        for r in self.data["inputs"]:
            with self.subTest(city=r["name"]):
                pdf = OUT / "Proposals" / (r["name"] + ".pdf")
                raster = subprocess.check_output(
                    [
                        "pdftoppm",
                        "-f",
                        "2",
                        "-l",
                        "2",
                        "-singlefile",
                        "-r",
                        "144",
                        "-png",
                        str(pdf),
                    ]
                )
                with Image.open(BytesIO(raster)) as page:
                    pixels = page.convert("RGB").crop((86, 424, 1104, 1028))
                    colours = {
                        rgb: count
                        for count, rgb in pixels.getcolors(pixels.width * pixels.height)
                    }
                    # Development polygons and roads must be visible beneath the railway.
                    self.assertGreater(colours.get((215, 213, 206), 0), 100)
                    self.assertGreater(colours.get((131, 194, 220), 0), 100)
                    self.assertGreater(colours.get((168, 153, 130), 0), 0)
                    self.assertGreater(colours.get((0, 111, 105), 0), 5)

    def test_book(self):
        import subprocess

        pages = (
            subprocess.check_output(
                ["pdftotext", "-layout", str(OUT / "Investment-plan.pdf"), "-"]
            )
            .decode()
            .split("\f")
        )
        pages = [p for p in pages if p.strip()]
        self.assertEqual(len(pages), 297)
        self.assertIn("Iraqi Railway Company", pages[0])
        self.assertIn("An origin budget", pages[12])
        for i, r in enumerate(self.data["inputs"]):
            first = 17 + 13 * i
            self.assertIn(r["name"], pages[first])
            single = (
                subprocess.check_output(
                    [
                        "pdftotext",
                        "-layout",
                        str(OUT / "Proposals" / (r["name"] + ".pdf")),
                        "-",
                    ]
                )
                .decode()
                .split("\f")
            )
            self.assertEqual(len([p for p in single if p.strip()]), 13)
            for j in range(13):
                self.assertEqual(
                    " ".join(single[j].splitlines()[2:-4]).split(),
                    " ".join(pages[first + j].splitlines()[2:-4]).split(),
                )
            self.assertIn(r["name"], pages[15])
            self.assertIn("Protomaps", pages[first + 1])
            self.assertIn("bills?", pages[first + 10])
            self.assertIn(
                "regional lines" if i == 18 else "railway go?", pages[first + 2]
            )
            self.assertIn("UK content", pages[first + 8])
            self.assertIn("35-year cash", pages[first + 11])
            self.assertIn("Investment decision", pages[first + 12])
        self.assertIn("Where would the work start?", pages[279])
        self.assertIn("How do you read a railway timetable?", pages[295])
        self.assertIn("System boundaries", pages[264])

    def test_pitch(self):
        with (OUT / "investor-capital.csv").open() as f:
            terms = {
                (x["network"], x["case"], x["structure"]): x for x in csv.DictReader(f)
            }
        self.assertEqual(len(terms), 147 + 19 * 8)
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
        pilot = terms["Diwaniyah", "bid", "buyer"]
        self.assertAlmostEqual(float(pilot["irr"]), 0.136064, 5)
        self.assertAlmostEqual(float(pilot["through_opening"]), 273.8504, 3)
        self.assertAlmostEqual(
            float(terms["Diwaniyah", "bid", "full debt"]["min_dscr"]), 0.6076, 3
        )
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
        self.assertEqual(float(land[4]["depot_m2"]), 59280.0)
        self.assertEqual(land[1]["depot_m2"], "")

    def test_parallel_cash(self):
        deals = json.loads((OUT / "pilot-financing.json").read_text())["cases"]
        self.assertEqual(
            deals["target"]["payments"], deals["lower traffic"]["payments"]
        )
        for k, d in deals.items():
            balance = 0
            pv = -d["seed"]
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
            self.assertEqual(min(covers) >= 1.3, k == "target")
            self.assertAlmostEqual(balance, 0, 5)
        self.assertAlmostEqual(deals["target"]["through_opening"], 44.46, 2)

    def test_sources(self):
        receipt = json.loads((OUT / "manifest.json").read_text())
        for key, root in [("inputs", HERE.parents[1]), ("outputs", HERE)]:
            for path, digest in receipt[key].items():
                self.assertEqual(
                    hashlib.sha256((root / path).read_bytes()).hexdigest(), digest
                )
