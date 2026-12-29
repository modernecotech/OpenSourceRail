import unittest, json, csv, hashlib
from .finance import evaluate, fare, priced, P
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
        self.assertEqual(len(pages), 383)
        self.assertIn("Iraqi Railway Company", pages[0])
        self.assertIn("$2,168.0m", pages[0])
        for phrase in (
            "How OpenSourceRail cuts the cost of a railway",
            "7.1 seconds",
            "from 40 to 20",
            "$200,000",
            "$100,000",
            "$1,947.2m",
            "$12.74m",
            "$3.75m",
            "1.9%",
            "Legacy imported costs",
        ):
            self.assertIn(phrase, " ".join(pages[1].split()))
        for operator in (
            "London",
            "Sydney",
            "Dubai",
            "Tokyo",
        ):
            self.assertIn(operator, pages[2])
        self.assertIn("An origin budget", pages[24])
        self.assertIn("How should Iraq compare the bids?", pages[28])
        self.assertIn("28.03%", pages[28])
        for i, r in enumerate(self.data["inputs"]):
            first = 29 + 15 * i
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
            self.assertEqual(len([p for p in single if p.strip()]), 15)
            for j in range(15):
                chapter_text = " ".join(" ".join(single[j].splitlines()[2:-4]).split())
                book_text = " ".join(
                    " ".join(pages[first + j].splitlines()[2:-4]).split()
                )
                if j == 0:
                    self.assertIn("See page 15 for repayment", chapter_text)
                    chapter_text = chapter_text.replace(
                        "See page 15 for repayment",
                        f"See page {first+15} for repayment",
                    )
                self.assertEqual(chapter_text, book_text)
            self.assertIn(r["name"], pages[27])
            self.assertIn("What automation changes", pages[first])
            self.assertIn("Protomaps", pages[first + 1])
            self.assertIn("bills?", pages[first + 12])
            self.assertIn("Where the tracks can come down to ground", pages[first + 2])
            self.assertIn("driverless trains", pages[first + 7])
            self.assertIn("More staff", pages[first + 14])
            self.assertIn("SWOT for this concession", pages[first + 14])
            self.assertIn("Direct orders at the proposed timetable", pages[first + 4])
            self.assertIn("haul vehicles", pages[first + 5])
            self.assertIn("shopping centre", pages[first + 7])
            self.assertIn("What would the shops earn?", pages[first + 9])
            self.assertIn("Lease all units", pages[first + 9])
            self.assertIn("commercial street", pages[first + 8])
            self.assertIn("UK content", pages[first + 10])
            self.assertIn("35-year cash", pages[first + 13])
            self.assertIn("Investment decision", pages[first + 14])
        self.assertIn("Where would the work start?", pages[329])
        self.assertIn("How do you read a railway timetable?", pages[345])
        self.assertIn("System boundaries", pages[314])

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
