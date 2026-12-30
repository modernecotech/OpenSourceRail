"""The Baghdad investment decision as seen by a reader of the public files."""

from collections import Counter, defaultdict
import csv
import json
from math import fsum
import subprocess
import unittest

from .inputs import HERE
from . import raises, stage_access

ROOT = HERE / "Baghdad-stages"


def rows(name):
    with (ROOT / "reference" / (name + ".csv")).open() as fp:
        return list(csv.DictReader(fp))


class Orders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "reference/plan.json").read_bytes())
        cls.orders = cls.data["orders"]["300"]
        cls.main = cls.data["primary"]
        cls.terms = {x["case"]: x for x in rows("tests")}
        cls.cash = defaultdict(list)
        for row in rows("quarterly"):
            cls.cash[row["case"]].append(row)

    def test_settled_cash_displays_as_zero(self):
        from .book import money, price

        self.assertEqual(money(-1e-12), "$0.0m")
        self.assertEqual(money(-1234.56), "-$1,234.6m")
        self.assertEqual(price(-1e-12), "$0.00")
        self.assertEqual(price(-0.02), "-$0.02")

    def test_lines_walks_and_price_increments(self):
        items = json.loads((ROOT / "network.geojson").read_bytes())["features"]
        sites = [x["properties"] for x in items if x["geometry"]["type"] == "Point"]
        lines = {
            x["properties"]["line"]: x["properties"]
            for x in items
            if x["geometry"]["type"] == "LineString"
        }
        self.assertEqual(len(sites), len({x["id"] for x in sites}))
        self.assertEqual(Counter(x["open_stage"] for x in sites), {1: 171, 2: 120})
        self.assertEqual(
            set(lines), {"M09", "M15", "M16", "T01", "T02", "T03", "T04", "U01"}
        )
        self.assertEqual(
            {k for k, x in lines.items() if x["stage"] == 1},
            {"M09", "T01", "T02", "T03"},
        )
        parent = stage_access.study("Baghdad")["geography"]["cases"]["extended"]["net"]
        self.assertEqual(len(sites), len(parent["stations"]))
        for x in items:
            if x["geometry"]["type"] == "LineString":
                line = parent["lines"][x["properties"]["line"]]
                self.assertEqual(x["geometry"]["coordinates"], line["geometry"])
                self.assertEqual(x["properties"]["calls"], line["station_ids"])
            else:
                station = parent["stations"][x["properties"]["id"]]
                self.assertEqual(x["geometry"]["coordinates"], station["coordinates"])
        a, b = self.orders[:2]
        self.assertEqual((a["transfers"], b["transfers"]), (5, 22))
        self.assertAlmostEqual(a["km"], 261.987272, 6)
        self.assertAlmostEqual(b["km"], 455.930921, 6)
        for case, n in ((a, 1), (b, 2)):
            allowed = {key for key, line in lines.items() if line["stage"] <= n}
            self.assertEqual(set(case["codes"]), allowed)
            self.assertEqual(
                case["sites"], len({s for key in allowed for s in lines[key]["calls"]})
            )
            self.assertAlmostEqual(case["km"], fsum(lines[x]["km"] for x in allowed))
            trips = case["boarding"]
            near = fsum(v["walk_800"] for v in trips["lines"])
            wide = fsum(v["walk_1300"] for v in trips["lines"])
            self.assertEqual(round(near, 1), case["near"])
            self.assertEqual(round(wide, 1), case["reached"])
            self.assertAlmostEqual(
                trips["paid"], (near + wide) * 0.5 * 2.4 * 0.15 * 0.95, 4
            )
            self.assertLessEqual(trips["peak"], trips["usable"])
        self.assertAlmostEqual(
            self.main["terms"]["installed"], b["rates"]["optimised"]["installed"]
        )
        self.assertAlmostEqual(self.main["terms"]["daily"], b["boarding"]["paid"])
        self.assertAlmostEqual(
            self.main["facilities"][1]["additional_paid"],
            b["boarding"]["paid"] - a["boarding"]["paid"],
        )
        # Six minutes gives just enough room for walking-only demand in
        # this older comparison. Recheck the commercial case with feeders.
        self.assertEqual(self.terms["longer interval"]["capacity"], "True")
        self.assertGreater(
            self.data["boundary"]["required_extra"],
            self.main["facilities"][1]["additional_paid"],
        )
        self.assertAlmostEqual(
            self.data["boundary"]["alternative_npv"],
            self.data["first"]["terms"]["npv"],
            4,
        )

    def test_every_named_destination_and_one_ticket_transfers(self):
        from itertools import combinations
        from .stage_publication import PHASE

        places = stage_access.destinations()
        self.assertEqual(
            {k: v["lines"] for k, v in places.items()},
            {
                "Nahrawan": ["T01"],
                "Airport": ["T01"],
                "Basmaya": ["T02"],
                "Abu Ghraib": ["T03"],
            },
        )
        self.assertEqual(places["Airport"]["id"], "Airport-00")
        self.assertAlmostEqual(places["Basmaya"]["walk_m"], 1041, delta=1)
        self.assertAlmostEqual(places["Nahrawan"]["walk_m"], 795, delta=1)
        self.assertAlmostEqual(places["Abu Ghraib"]["walk_m"], 22, delta=1)
        first, full = stage_access.stages()
        through = ["T01", "T02", "T03"]
        stops = {k: set(x["station_ids"]) for k, x in first["net"]["lines"].items()}
        for k, j in combinations(through, 2):
            self.assertFalse(stops[k] & stops[j])
        self.assertEqual([len(stops[k] & stops["M09"]) for k in through], [1, 2, 2])
        self.assertEqual(
            {p["id"] for p in first["net"]["stations"].values()},
            set().union(*stops.values()),
        )
        svg = (ROOT / "network.svg").read_text()
        for label in [
            *places,
            "M16",
            "M15",
            "U01",
            "T04",
            "455.9 km",
            "262.0 km",
            *PHASE.values(),
            "OpenStreetMap",
        ]:
            self.assertIn(label, svg)
        self.assertEqual(svg.count("<circle"), len(full["net"]["stations"]) + 4)
        old, ring, inner, outer, both = stage_access.opening_review()
        self.assertEqual(old["sites"], 109)
        self.assertLess(old["reached"], ring["reached"])
        self.assertEqual(ring["candidate"], first["net"]["candidate_id"])
        self.assertEqual(ring["reached"], 2920831)
        self.assertAlmostEqual(both["reached"] - ring["reached"], 247843.1)
        self.assertLess(ring["km"], outer["km"])
        self.assertGreater(ring["places"], outer["places"])
        for alternative in (inner, outer):
            self.assertGreater(
                ring["reached"] / ring["km"], alternative["reached"] / alternative["km"]
            )

    def test_build_before_service(self):
        runs = defaultdict(list)
        for x in rows("construction"):
            stage = int(x["stage"])
            begin = float(x["begin_day"])
            end = float(x["finish_day"])
            self.assertGreaterEqual(begin, (stage - 1) * 365)
            self.assertLessEqual(end + 365 / 2, 365 * (6 if stage == 1 else 8))
            self.assertGreater(end, begin)
            method = "road" if x["method"].startswith("road_") else x["method"]
            runs[method, x["crew"]].append((begin, end))
            self.assertEqual(
                int(x["budget_girders"]),
                2
                * sum(
                    int(x[k])
                    for k in ("straight_bays", "special_bays", "reserved_bays")
                ),
            )
            self.assertEqual(int(x["bearings"]), 4 * int(x["budget_girders"]))
        for work in runs.values():
            ordered = sorted(work)
            for (_, finish), (start, _) in zip(ordered, ordered[1:]):
                self.assertLessEqual(finish, start)
        for case, call_q, live_q in (("two closes", 5, 33), ("second delayed", 9, 37)):
            ledger = self.cash[case]
            self.assertEqual(float(ledger[call_q - 1]["second_investor"]), 200)
            self.assertGreater(
                float(ledger[live_q - 1]["trips_m"]),
                float(ledger[live_q - 2]["trips_m"]),
            )
            self.assertFalse(any(float(x["paid_out"]) for x in ledger[: live_q - 1]))
        self.assertFalse(
            self.data["financial_close"] or self.data["construction_release"]
        )
        for bad in (
            dict(delay=3),
            dict(accepted=1.1),
            dict(export_term=35),
            dict(count=3),
            dict(option=0),
        ):
            with self.assertRaises(ValueError):
                raises.programme("invalid", **bad)

    def test_local_debt_follows_work_and_does_not_advance_the_deposit(self):
        baseline = self.main["facilities"]
        alternative = [x for x in rows("facilities") if x["case"] == "pro rata bank"]
        self.assertEqual(len(alternative), 2)
        self.assertEqual(self.terms["pro rata bank"]["screen"], "False")
        for f, alt in zip(baseline, alternative, strict=True):
            principal = 0.0
            installed = 0.0
            for row in rows("tranches"):
                if int(row["stage"]) != f["stage"]:
                    continue
                installed += float(row["work_after_deposit"]) - float(row["buyer_draw"])
                principal += float(row["bank_draw"])
                self.assertAlmostEqual(
                    principal, max(0, installed - (f["local"] - f["bank"]))
                )
            self.assertAlmostEqual(installed, f["local"])
            self.assertAlmostEqual(principal, f["bank"])
            self.assertEqual(f["local_equity_first"], True)
            self.assertGreater(f["first_bank_draw"], f["start"] + 1)
            for k in ("installed", "bank", "buyer", "deposit"):
                self.assertAlmostEqual(f[k], float(alt[k]))
            self.assertLess(
                f["interest"] + f["undrawn_fee"],
                float(alt["interest"]) + float(alt["undrawn_fee"]),
            )
            self.assertGreater(float(alt["total"]), 2000)
            # A zero local borrowing offer cannot generate a rounding draw.
            self.assertEqual(sum(x[1] for x in raises.invoices(f, 0)), 0)

    def test_fixed_commitment_policy_checks(self):
        loans = [f["bank"] for f in self.main["facilities"]]
        both = raises.programme("locked", locked=loans)
        first = raises.programme("first", count=1, locked=loans[:1])
        above = raises.programme("locked plus one", locked=[x + 1 for x in loans])
        self.assertTrue(both["terms"]["stress_ok"])
        self.assertTrue(both["terms"]["leverage_ok"])
        self.assertFalse(
            both["terms"]["screen"]
        )  # The old fixed envelope is too small.
        self.assertFalse(above["terms"]["screen"])
        self.assertFalse(above["facilities"][0]["stress_ok"])
        self.assertFalse(above["facilities"][1]["leverage_ok"])
        later = raises.programme("delayed", delay=8, locked=loans)
        self.assertIsNone(self.data["issue"]["midpoint"])
        test = raises.price_second_issue(later, first)
        self.assertFalse(test["possible"])
        self.assertIsNone(test["proposed_price"])
        self.assertGreater(test["minimum"], test["maximum"])
        self.assertFalse(any(x["feasible"] for x in test["groups"]))
        failing = raises.price_second_issue(later, first, 1.1)
        self.assertFalse(failing["groups"][-1]["feasible"])
        with self.assertRaisesRegex(ValueError, "positive"):
            raises.price_second_issue(later, first, -1)

    def test_first_order_survives_a_failed_raise(self):
        first = self.data["first"]
        self.assertEqual(first["facilities"], self.main["facilities"][:1])
        a, b = self.main["facilities"]
        self.assertEqual([x["first_unfunded"] for x in (a, b)], [2, 7])
        self.assertEqual(first["investors"]["start_investor"]["paid"], 200)
        self.assertGreater(first["terms"]["lead_irr"], self.main["terms"]["lead_irr"])
        for x in (a, b):
            self.assertGreater(x["total"], raises.TARGET)
            self.assertGreater(x["partner"], 500)
            self.assertAlmostEqual(x["contract"] * 0.15, x["deposit"])
            self.assertAlmostEqual(x["contract"] * 0.85, x["buyer"])
            self.assertAlmostEqual(x["contract"] * 0.20, x["uk"])
            self.assertLessEqual(x["buyer"] + x["bank"], 0.8 * x["installed"] + 1e-7)
        self.assertLess(b["incremental_cover"], 1.3)
        self.assertAlmostEqual(float(self.terms["90% traffic"]["coverage"]), 1.30)
        # These are the historical fixed subscriptions and six-year
        # calendar. The actual Phase 1 offer derives four calls from costs.
        for label in ("first only", "two closes", "second delayed"):
            self.assertEqual(self.terms[label]["cash_test"], "True", label)
            self.assertEqual(self.terms[label]["within_envelopes"], "False", label)
        for label, row in self.terms.items():
            self.assertEqual(row["screen"], "False", label)
        self.assertEqual(self.terms["90% traffic"]["cash_test"], "False")
        self.assertEqual(self.terms["80% debt"]["stress_ok"], "False")
        self.assertLess(float(self.terms["all local debt"]["coverage"]), 1.3)
        self.assertGreater(float(self.terms["all local debt"]["additional"]), 700)
        self.assertLess(float(self.terms["expansion slow"]["increment_npv"]), 0)
        self.assertLess(float(self.terms["expansion slow"]["npv"]), 0)
        self.assertEqual(self.terms["higher rate"]["within_envelopes"], "False")
        self.assertGreater(
            float(self.terms["add M16 U01"]["increment_npv"]),
            self.main["terms"]["increment_npv"],
        )
        self.assertLess(self.main["terms"]["increment_npv"], 0)
        self.assertGreater(float(self.terms["add M16 T04"]["increment_npv"]), 0)
        self.assertGreater(
            float(self.terms["add M16 U01"]["increment_npv"]),
            float(self.terms["add M16 T04"]["increment_npv"]),
        )

    def test_supplier_settlement_and_renewals(self):
        normal = self.cash["two closes"]
        early = self.cash["advance invoices"]
        self.assertEqual(
            max(normal, key=lambda x: float(x["before_reimbursement"]))["q"], "20"
        )
        self.assertAlmostEqual(
            max(float(x["before_reimbursement"]) for x in normal), 269.693, 3
        )
        self.assertLess(max(float(x["before_reimbursement"]) for x in early), 1e-6)
        for l, r in zip(normal, early, strict=True):
            self.assertAlmostEqual(
                float(l["bank_draw"]) + float(l["buyer_draw"]), float(r["bridge_draw"])
            )
            self.assertAlmostEqual(float(r["bridge_draw"]), float(r["bridge_repaid"]))
            self.assertAlmostEqual(
                float(r["bridge_interest"]), float(r["bridge_draw"]) * 0.09 / 4
            )
            self.assertAlmostEqual(float(r["works"]), float(l["works"]))
        replacement = [x for x in rows("renewals") if x["level"] == "optimised"]
        for y, record in enumerate(self.main["annual"], 1):
            base = fsum(
                float(x["amount"])
                for x in replacement
                if (age := y - (6 if x["stage"] == "1" else 8)) > 0
                and age % int(x["age"]) == 0
            )
            if y == 35:
                self.assertGreater(base, 0)
                base += self.main["terms"]["installed"] * 0.03
            self.assertAlmostEqual(record["renewal_bill"], base * 1.03 ** (y - 7))
        self.assertAlmostEqual(self.main["annual"][-1]["renewal_bill"], 443.136, 3)

    def test_second_round_preserves_value_only_at_agreed_terms(self):
        groups = defaultdict(list)
        for x in rows("issues"):
            groups[x["case"], float(x["second_price"])].append(x)
        self.assertEqual(
            {case for case, price in groups if price == 1},
            {"two closes", "second delayed", "90% traffic", "add M16 U01"},
        )
        (trial,) = [key for key in groups if key[1] != 1]
        self.assertEqual(trial[0], "add M16 U01")
        limits = groups[trial][0]
        self.assertAlmostEqual(
            trial[1], (float(limits["floor"]) + float(limits["ceiling"])) / 2
        )
        self.assertIn("75% traffic", self.data["deferred_issues"])
        for (case, price), group in groups.items():
            for x in group:
                floor = float(x["floor"]) if x["floor"] else float("inf")
                ceiling = float(x["ceiling"])
                self.assertEqual(x["interval_feasible"] == "True", floor <= ceiling)
                self.assertEqual(x["feasible"] == "True", floor <= price <= ceiling)
            self.assertAlmostEqual(fsum(float(x["fraction"]) for x in group), 1)
            self.assertAlmostEqual(
                fsum(float(x["npv"]) for x in group), float(self.terms[case]["npv"])
            )
            self.assertAlmostEqual(
                fsum(float(x["gain"]) for x in group),
                float(self.terms[case]["increment_npv"]),
            )
            units = fsum(float(x["paid"]) / float(x["price"]) for x in group)
            self.assertEqual(len(group), 4)
            for x in group:
                self.assertAlmostEqual(
                    float(x["paid"]) / float(x["price"]) / units, float(x["fraction"])
                )
            founder = group[0]
            if case == "add M16 U01":
                self.assertLess(float(founder["floor"]), price)
                self.assertGreater(float(founder["ceiling"]), price)
                self.assertTrue(all(float(x["gain"]) >= 0 for x in group))
            else:
                self.assertGreater(float(founder["floor"]), float(founder["ceiling"]))
                self.assertTrue(all(x["feasible"] == "False" for x in group))
                self.assertLess(float(founder["gain"]), 0)

    def test_requested_limits_are_distinct_from_balances(self):
        limits = self.data["limits"]
        loan = rows("lenders")
        self.assertEqual(len(loan), 140)
        for i, (l, x) in enumerate(zip(loan, self.cash["two closes"], strict=True)):
            self.assertEqual(int(l["q"]), i + 1)
            signed = self.main["facilities"][: 1 + int(i >= 4)]
            for kind in ("buyer", "bank"):
                self.assertAlmostEqual(
                    float(l[kind + "_signed"]), sum(f[kind] for f in signed)
                )
                self.assertAlmostEqual(
                    float(l[kind + "_balance"]), float(x[kind + "_out"])
                )
            self.assertAlmostEqual(
                float(l["debt_balance"]), float(x["buyer_out"]) + float(x["bank_out"])
            )
        self.assertEqual(limits["buyer_peak"]["q"], 31)
        self.assertEqual(limits["overall_peak"]["q"], 32)
        self.assertLess(
            limits["buyer_peak"]["buyer_balance"], self.main["terms"]["buyer"]
        )
        for stage, critical in enumerate(limits["annual_escalation"], 1):
            account = [x for x in rows("tranches") if int(x["stage"]) == stage]
            self.assertIsNone(critical)

            def projected(rate):
                return fsum(
                    float(x["uses"])
                    + float(x["work_after_deposit"])
                    * ((1 + rate) ** (int(x["q"]) / 4) - 1)
                    for x in account
                )

            self.assertGreater(projected(0), raises.TARGET)
            self.assertIsNone(
                raises.inflation_room(
                    [
                        {k: float(x[k]) for k in ("uses", "work_after_deposit", "q")}
                        for x in account
                    ]
                )
            )
            # Preserve a case with genuine headroom as a positive control.
            self.assertAlmostEqual(
                raises.inflation_room(
                    [dict(uses=1900.0, work_after_deposit=1000.0, q=4)]
                ),
                0.1,
            )
            inflation = next(
                x
                for x in rows("facilities")
                if x["case"] == "build inflation" and int(x["stage"]) == stage
            )
            self.assertAlmostEqual(projected(0.03), float(inflation["total"]), 6)

    def test_funding_note_and_covers_follow_the_cash_schedule(self):
        note = (HERE / "FUNDING.md").read_text()
        current = json.loads((ROOT / "plan.json").read_bytes())
        case = current["first"]
        (f,) = case["facilities"]
        t = case["terms"]
        for name in ("Investor-brief", "Investment-plan"):
            path = HERE / "Iraqi-Railway-Company" / (name + ".pdf")
            text = subprocess.check_output(
                ["pdftotext", "-f", "1", "-l", "1", str(path), "-"], text=True
            )
            for token in (
                f"${f['first_year_cash']:.1f}m",
                f"${t['equity']:,.1f}m",
                f"${t['all_in']:,.1f}m",
                f"{t['irr']:.2%}",
                "$150,000",
            ):
                self.assertIn(token, text)
                self.assertIn(token, note)
        self.assertIn(f"${f['fresh_at_close']:.1f}m", note)
        self.assertIn(f"${f['first_quarter_cash']:.1f}m", note)
        self.assertNotIn("$200m", note)

    def test_identical_investment_pages(self):
        def pages(name):
            pdf = HERE / "Iraqi-Railway-Company" / (name + ".pdf")
            text = subprocess.check_output(
                ["pdftotext", "-layout", "-f", "1", "-l", "30", str(pdf), "-"],
                text=True,
            )
            return [" ".join(page.split()) for page in text.split("\f") if page.strip()]

        chapter = pages("Investor-brief")
        self.assertEqual(len(chapter), 30)
        self.assertEqual(chapter, pages("Investment-plan"))
        for i, expected in {
            1: "Iraqi Railway Company",
            2: "The Baghdad vision",
            3: "What a shareholder pays and receives",
            4: "How the four lines connect",
            6: "Compare a month of travel",
            8: "How much must each passenger pay?",
            13: "Where would the trains spend the night?",
            15: "How much railway should we finance?",
            14: "A local factory",
            16: "Pay skilled workers to stay",
            21: "How much money",
            24: "When do shareholders have to pay?",
            26: "Dividends and a possible exit",
            28: "Baghdad SWOT",
            29: "Central Euphrates on one ticket",
            30: "first 90 days",
        }.items():
            self.assertIn(expected, chapter[i - 1])
        for page, expected in (
            (3, "Iraq Stock Exchange listing"),
            (4, "Imamain Al-Kadhimain Medical City"),
            (4, "From Abu Ghraib"),
            (8, "$1.80"),
            (8, "$87.9m in year 5 dividends"),
            (8, "$71.1m from year 5 with $16.8m"),
            (13, "Road crosses T02"),
            (15, "Two lines Three lines Four lines"),
            (15, "journeys per $1m funded"),
            (24, "How to secure the equity"),
            (26, "Partial exit 0.50% 0.50% $8.52m $18.41m"),
            (26, "Full exit 1.00% 0.00% $17.05m $36.83m"),
            (26, "Buyers pay the selling shareholders"),
            (28, "at least 100 shareholders"),
            (29, "Arbaeen"),
            (30, "fund detailed feasibility"),
        ):
            self.assertIn(
                expected.casefold(), " ".join(chapter[page - 1].split()).casefold()
            )
        for token in ("$200m", "$200.0m", "sponsor 200", "founder’s return"):
            self.assertNotIn(token, " ".join(chapter))
        first = json.loads((ROOT / "plan.json").read_bytes())["first"]
        (f,) = first["facilities"]
        for v in (
            f["equity"],
            f["first_year_cash"],
            f["later_calls"],
            first["annual"][4]["paid_out"],
        ):
            self.assertIn(f"${v/100:,.2f}m", chapter[2])
        for v in first["annual"][:4]:
            self.assertIn(f"${v['equity']:.1f}m", chapter[23])
        self.assertIn(f"${f['fresh_at_close']:.1f}m", chapter[23])


class FounderReview(unittest.TestCase):
    """Reconstruct the published decisions from the underlying service and cash."""

    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((ROOT / "plan.json").read_bytes())
        cls.main = cls.plan["first"]
        cls.q = cls.plan["founding"]
        cls.options = cls.q["alternatives"]
        cls.first, cls.full = cls.plan["orders"]["300"]

    def test_independent_contracts(self):
        from engineering.station_rail.common import identity

        q = self.q
        self.assertEqual(
            q["comparison_id"],
            identity({k: v for k, v in q.items() if k != "comparison_id"}),
        )
        self.assertFalse(q["award_authorised"] or q["financing_committed"])
        self.assertEqual(q["proposal"], "Order1")
        self.assertEqual(q["deferred_ring"], "M15")
        expect = {
            "TwoLines": ("M09 T03", 87, 108, 48, 533050),
            "Ready": ("M09 T03", 87, 108, 42, 533050),
            "ThreeLines": ("M09 M15 T03", 109, 135, 42, 625140),
            "Order1": ("M09 T01 T02 T03", 171, 224, 45, 750958),
        }
        for key, (lines, sites, sets, month, daily) in expect.items():
            r = self.options[key]
            self.assertCountEqual(r["codes"], lines.split())
            self.assertEqual(
                (r["sites"], r["fleet"], r["first_month"], round(r["paid_daily"])),
                (sites, sets, month, daily),
            )
            self.assertFalse(
                r["train_paths_proved"] or r["land_secured"] or r["physical_acceptance"]
            )
            self.assertAlmostEqual(
                r["paid_walking"] + r["paid_feeders"], r["paid_daily"]
            )
            self.assertAlmostEqual(
                r["paid_daily"] / r["funding_m"], r["paid_per_million"]
            )
            self.assertAlmostEqual(r["loan_m"], 0.85 * r["export_m"])
            self.assertAlmostEqual(
                r["funding_m"], r["equity_m"] + r["loan_m"] + r["bank_m"]
            )
            self.assertAlmostEqual(r["equity_m"], fsum(r["calls_m"]))
            rows = (
                self.main["annual"] if key == "Order1" else q["evidence"][key]["cash"]
            )
            self.assertEqual(len(rows), 35)
            self.assertEqual([y["equity"] for y in rows[:4]], r["calls_m"])
            rate = r["equity_irr"]
            self.assertAlmostEqual(
                fsum(
                    (y["paid_out"] - (1 + rate) * y["equity"]) / (1 + rate) ** y["year"]
                    for y in rows
                ),
                0,
            )
            self.assertAlmostEqual(
                rows[4]["receipts"], r["paid_daily"] * 350 * 2 * 0.6 / 1e6
            )
            self.assertAlmostEqual(
                r["coverage"],
                min(y["cfads"] / y["service"] for y in rows if y["service"] > 0),
            )
            self.assertEqual(
                q["overnight"]["bids"][key]["physical"], r["ids"]["physical"]
            )
        slow, fast, three, first = (self.options[k] for k in expect)
        self.assertEqual(fast["ids"]["candidate"], slow["ids"]["candidate"])
        self.assertNotEqual(fast["ids"]["physical"], slow["ids"]["physical"])
        self.assertEqual(fast["bays"], three["bays"])
        self.assertLess(slow["bays"], fast["bays"])
        self.assertEqual(q["defer"]["months_saved"], 6)
        self.assertEqual(round(q["defer"]["paid_lost"]), 92090)
        self.assertAlmostEqual(
            q["defer"]["funding_saved_m"], three["funding_m"] - fast["funding_m"]
        )
        self.assertGreater(fast["paid_per_million"], three["paid_per_million"])
        self.assertGreater(three["paid_per_million"], first["paid_per_million"])
        for key in ("Ready", "ThreeLines", "TwoLines"):
            cash = q["evidence"][key]["opening"]
            self.assertEqual(
                next(row["q"] for row in cash if row["cfads"] > 0),
                1 + self.options[key]["first_month"] // 3,
            )

    def test_year_five_at_equal_volume_and_separate_demand_response(self):
        from .founding import tolerance

        trial = self.q["fare_review"]
        self.assertEqual(trial["year"], 5)
        fixed = trial["fixed"]
        previous = trial["historical"]
        self.assertEqual(
            [round(x["cover"], 3) for x in previous["fares"]],
            [1.512, 1.305, 0.995, 0.478],
        )
        year = self.main["annual"][4]
        costs = year["operating"] + year["provision"]
        count = year["receipts"] / 2
        self.assertAlmostEqual(count, fixed["journeys_m"])
        self.assertAlmostEqual(
            fixed["required_fare"], (costs + 1.3 * year["service"]) / count
        )
        self.assertEqual(fixed["minimum_cent_fare"], 1.80)
        for x in fixed["fares"]:
            self.assertAlmostEqual(
                x["cover"], (count * x["net_usd"] - costs) / year["service"]
            )
            self.assertAlmostEqual(
                x["required_trips_m"] * x["net_usd"] - costs, 1.30 * year["service"]
            )
        self.assertEqual(trial["example"]["monthly_usd"], 88)
        self.assertAlmostEqual(
            trial["settlement"]["cover"],
            (0.85 * year["receipts"] - costs) / year["service"],
        )
        self.assertFalse(trial["settlement"]["meets"])
        response = self.q["response"]
        self.assertFalse(response["calibrated"])
        self.assertFalse(response["trials"][-1]["fits_peak"])
        self.assertEqual(response["trials"][-1]["peak_line"], "M09")
        with self.assertRaises(ValueError):
            tolerance([2, 0], count, costs, 1, year["service"])

    def test_delayed_claims_and_equity(self):
        d = self.q["delayed_draw"]
        self.assertFalse(d["committed"])
        claims = d["quarters"]
        self.assertEqual(len(claims), 17)
        self.assertEqual(max(claims, key=lambda x: x["net_peak_m"])["q"], 16)
        for i, x in enumerate(claims):
            self.assertEqual(x["late_m"], claims[i - 1]["claim_m"] if i else 0)
            self.assertAlmostEqual(
                x["interest_m"], x["opening_debt_m"] * d["annual_rate"] / 4
            )
        self.assertAlmostEqual(d["limit_m"], sum(x["claim_m"] for x in claims[14:16]))
        self.assertAlmostEqual(
            d["cost_m"],
            d["fee_m"] + fsum(x["interest_m"] + x["undrawn_m"] for x in claims),
        )
        self.assertAlmostEqual(
            d["equity_m"], self.main["terms"]["equity"] + d["cost_m"]
        )
        self.assertLess(d["equity_irr"], self.main["terms"]["irr"])

    def test_sale_thresholds_use_only_the_fraction_transferred(self):
        from .founding import share_sale
        from unittest.mock import patch
        from . import founding

        q = self.q["share_sale"]
        self.assertEqual(q, share_sale(self.main))
        self.assertFalse(
            q["admission_confirmed"] or q["sale_in_cashflow"] or q["price_assumed"]
        )
        years = self.main["annual"][: q["year"]]
        self.assertEqual((q["year"], q["initial_stake"], q["hurdle"]), (7, 0.01, 0.12))
        for key in ("partial", "full"):
            x = q[key]
            self.assertAlmostEqual(x["sold"] + x["retained"], q["initial_stake"])
            for price, r in (("recovery_m", 0), ("hurdle_m", q["hurdle"])):
                # Independent present value at close including the end-of-year receipt.
                pv = fsum(
                    (
                        y["paid_out"] / (1 + r) ** y["year"]
                        - y["equity"] / (1 + r) ** (y["year"] - 1)
                    )
                    * x["sold"]
                    for y in years
                )
                self.assertAlmostEqual(pv + x[price] / (1 + r) ** len(years), 0, 9)
        self.assertEqual(q["partial"]["retained"], 0.005)
        self.assertEqual(q["full"]["retained"], 0)
        self.assertEqual(round(q["full"]["recovery_m"], 2), 17.05)
        self.assertEqual(round(q["partial"]["hurdle_m"], 2), 18.41)
        with patch.dict(founding.LISTING, example_year=4), self.assertRaises(
            ValueError
        ):
            share_sale(self.main)
        with patch.dict(founding.LISTING, partial=1.0), self.assertRaises(ValueError):
            share_sale(self.main)
        with patch.dict(founding.LISTING, stake=0.02):
            self.assertAlmostEqual(
                share_sale(self.main)["partial"]["hurdle_m"], q["full"]["hurdle_m"]
            )

    def test_separate_vehicle_price_and_restarting_m15(self):
        from . import factory_comparison

        m = self.q["manufacturing"]
        self.assertFalse(m["quotes_received"] or m["approval"])
        for key, x in m["contracts"].items():
            r = self.options[key]
            self.assertEqual(x["candidate"], r["ids"]["candidate"])
            self.assertEqual(x["evaluation"], r["ids"]["delivery"])
            self.assertAlmostEqual(x["installed_railway_m"], r["installed_m"])
            self.assertAlmostEqual(
                fsum(item["installed_m"] for item in x["items"].values()),
                x["local_total"]["installed_m"],
            )
            self.assertGreater(x["production"]["capacity_sets"], r["fleet"])
            for row in x["per_car"].values():
                self.assertAlmostEqual(
                    row["fixed_setup_usd_car"] * row["sets"] * 6 / 1e6,
                    x["items"]["works"]["installed_m"],
                )
            life = x["life"]
            quote = life["prices"]["local_proof_and_service"]
            handback = 0.03 / (1 + life["real_discount"]) ** life["operating_years"]
            client = (
                r["fleet"]
                * quote["delivered_unit_usd"]
                * life["landed_owner_factor"]
                / 1e6
            )
            self.assertAlmostEqual(
                quote["common_and_retained_pv_m"] + client * (1 + handback),
                life["local_scope_pv_m"],
            )
        self.assertEqual(
            factory_comparison.compare(self.first, factory_comparison.policy())[
                "items"
            ],
            m["contracts"]["Order1"]["items"],
        )
        larger = m["return_m15"]
        smaller = m["upgrade_m15"]
        self.assertEqual(larger["separate_lot"]["sets"], 27)
        self.assertAlmostEqual(
            larger["immediate_difference_m"], self.q["defer"]["installed_saved_m"]
        )
        earlier = larger["cases"]["retain"]
        added = smaller["cases"]["match_larger"]
        self.assertAlmostEqual(earlier["setup_purchase_m"], 0)
        self.assertAlmostEqual(
            added["setup_purchase_m"], m["larger_factory_m"]["works"]
        )
        self.assertAlmostEqual(
            added["with_new_early_stabling_m"] - earlier["with_new_early_stabling_m"],
            added["setup_purchase_m"],
        )

    def test_depot_night_conflicts_without_shortening_the_day(self):
        from . import depot_window
        from copy import deepcopy

        trials = self.q["overnight"]["bids"]
        for key, order in (("Order1", self.first), ("Order2", self.full)):
            self.assertEqual(depot_window.check(order), trials[key])
        for key, flow, short, moved in (
            ("Ready", 66, 35.7, 11),
            ("ThreeLines", 88, 123.7, 33),
            ("Order1", 42, 35.5, 0),
            ("Order2", 108, 198.6, 53),
        ):
            study = trials[key]
            self.assertFalse(
                study["train_path_proved"] or study["additional_stabling_priced"]
            )
            self.assertTrue(
                all(v["departures_each"] == 188 for v in study["passenger"].values())
            )
            c = study["sites"]["C"]
            self.assertEqual(c["groups"]["decreasing"]["moves"], flow)
            self.assertEqual(c["groups"]["increasing"]["moves"], 24)
            self.assertEqual(round(c["spare_before_protection_min"], 1), -short)
            self.assertEqual(c["at_turnout"]["decreasing_limit"], 55)
            self.assertEqual(c["at_turnout"]["outside_each_equal_wave_at_least"], moved)
        bad = deepcopy(self.first)
        bad["programme_bid"]["depot_access"]["empty_km_day"]["M09"] += 0.01
        with self.assertRaisesRegex(ValueError, "empty mileage"):
            depot_window.check(bad)
        bad = deepcopy(self.first)
        bad["delivery"]["supply"]["lines"]["T03"]["circulation_s"] -= 10
        with self.assertRaisesRegex(ValueError, "daily duty"):
            depot_window.check(bad)

    def test_land_and_utility_register(self):
        from . import parallel

        land = self.q["land"]
        self.assertEqual(land, parallel.site_review(self.first))
        self.assertFalse(
            land["granted"] or land["safety_clearance"] or land["boundary_survey"]
        )
        self.assertEqual(sum(map(len, land["road_groups"].values())), 327)
        self.assertEqual(len(land["railway_crossings"]), 3)
        b = land["site_b"]
        self.assertEqual((b["voltage_v"], round(b["nearest_utility_m"])), (400000, 47))
        self.assertAlmostEqual(b["crossing_km"], 69.862638, 5)
