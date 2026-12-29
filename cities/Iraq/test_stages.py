"""The Baghdad investment decision as seen by a reader of the public files."""

from collections import Counter, defaultdict
import csv
import json
from math import fsum
import subprocess
import unittest

from .inputs import HERE
from . import raises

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
        self.assertEqual(Counter(x["open_stage"] for x in sites), {1: 109, 2: 93})
        self.assertEqual(set(lines), {"M09", "M15", "T03", "M16", "T01", "U01"})
        a, b = self.orders[:2]
        self.assertIn("T01", b["codes"])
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
        self.assertEqual(self.terms["longer interval"]["capacity"], "False")
        self.assertLess(
            self.data["boundary"]["required_extra"],
            self.main["facilities"][1]["additional_paid"],
        )
        self.assertAlmostEqual(
            self.data["boundary"]["alternative_npv"],
            self.data["first"]["terms"]["npv"],
            4,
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
        self.assertTrue(both["terms"]["screen"])
        self.assertFalse(above["terms"]["screen"])
        self.assertFalse(above["facilities"][0]["stress_ok"])
        self.assertFalse(above["facilities"][1]["leverage_ok"])
        later = raises.programme("delayed", delay=8, locked=loans)
        test = raises.price_second_issue(later, first, self.data["issue"]["midpoint"])
        self.assertAlmostEqual(
            test["midpoint"], (test["minimum"] + test["maximum"]) / 2
        )
        self.assertGreater(test["minimum"], test["proposed_price"])
        self.assertFalse(test["groups"][-1]["feasible"])

    def test_first_order_survives_a_failed_raise(self):
        first = self.data["first"]
        self.assertEqual(first["facilities"], self.main["facilities"][:1])
        a, b = self.main["facilities"]
        self.assertEqual([x["first_unfunded"] for x in (a, b)], [5, 10])
        self.assertEqual(first["investors"]["start_investor"]["paid"], 200)
        self.assertGreater(first["terms"]["lead_irr"], self.main["terms"]["lead_irr"])
        for x in (a, b):
            self.assertLessEqual(x["total"], 2000)
            self.assertGreater(x["partner"], 500)
            self.assertAlmostEqual(x["contract"] * 0.15, x["deposit"])
            self.assertAlmostEqual(x["contract"] * 0.85, x["buyer"])
            self.assertAlmostEqual(x["contract"] * 0.20, x["uk"])
            self.assertLessEqual(x["buyer"] + x["bank"], 0.8 * x["installed"] + 1e-7)
        self.assertLess(b["incremental_cover"], 1.3)
        self.assertAlmostEqual(float(self.terms["90% traffic"]["coverage"]), 1.30)
        for label in (
            "90% traffic",
            "first only",
            "two closes",
            "second delayed",
        ):
            self.assertEqual(self.terms[label]["screen"], "True", label)
        for label in (
            "advance invoices",
            "higher receipt",
            "higher rate",
            "no buyer loan",
            "expansion slow",
            "build inflation",
            "all local debt",
            "80% debt",
            "longer interval",
            "75% traffic",
        ):
            self.assertEqual(self.terms[label]["screen"], "False", label)
        self.assertLess(float(self.terms["all local debt"]["coverage"]), 1.3)
        self.assertGreater(float(self.terms["all local debt"]["additional"]), 700)
        self.assertLess(float(self.terms["expansion slow"]["increment_npv"]), 0)
        self.assertGreater(float(self.terms["expansion slow"]["npv"]), 0)
        self.assertEqual(self.terms["higher rate"]["within_envelopes"], "False")
        self.assertGreater(
            float(self.terms["add M16 U01"]["increment_npv"]),
            self.main["terms"]["increment_npv"],
        )
        self.assertGreater(
            self.main["terms"]["increment_npv"],
            max(
                float(c["increment_npv"])
                for k, c in self.terms.items()
                if k.startswith("add ") and k != "add M16 U01"
            ),
        )

    def test_supplier_settlement_and_renewals(self):
        normal = self.cash["two closes"]
        early = self.cash["advance invoices"]
        self.assertEqual(
            max(normal, key=lambda x: float(x["before_reimbursement"]))["q"], "20"
        )
        self.assertAlmostEqual(
            max(float(x["before_reimbursement"]) for x in normal), 181.049, 3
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
        self.assertAlmostEqual(self.main["annual"][-1]["renewal_bill"], 307.535, 3)

    def test_second_round_preserves_value_only_at_agreed_terms(self):
        groups = defaultdict(list)
        for x in rows("issues"):
            groups[x["case"], float(x["second_price"])].append(x)
        self.assertEqual(len(groups), 10)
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
            if case == "two closes":
                founder = group[0]
                if price == 1:
                    self.assertLess(float(founder["gain"]), -50)
                else:
                    self.assertLess(float(founder["floor"]), price)
                    self.assertGreater(float(founder["ceiling"]), price)
                    self.assertTrue(all(float(x["gain"]) >= 0 for x in group))
            if case == "90% traffic":
                self.assertGreater(float(group[0]["floor"]), float(group[0]["ceiling"]))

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
            self.assertLess(critical, 0.03)

            def projected(rate):
                return fsum(
                    float(x["uses"])
                    + float(x["work_after_deposit"])
                    * ((1 + rate) ** (int(x["q"]) / 4) - 1)
                    for x in account
                )

            self.assertAlmostEqual(projected(critical), 2000, 6)
            self.assertGreater(projected(critical + 0.0001), 2000)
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
            2: "What would each investor own?",
            4: "Three connected lines",
            13: "Where would the trains spend the night?",
            14: "A local factory",
            16: "Pay skilled workers to stay",
            21: "How much money",
            24: "When do shareholders have to pay?",
            26: "Shareholder cash over time",
            28: "Baghdad SWOT",
            29: "How to secure the equity",
            30: "first 90 days",
        }.items():
            self.assertIn(expected, chapter[i - 1])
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
            self.assertIn(f"${v/100:,.2f}m", chapter[1])
        for v in first["annual"][:4]:
            self.assertIn(f"${v['equity']:.1f}m", chapter[23])
        self.assertIn(f"${f['fresh_at_close']:.1f}m", chapter[23])
