"""Cross-check the commercial battery railway against its paid physical quantities."""

from collections import defaultdict
from copy import deepcopy
import csv
import json
from math import ceil, fsum
from pathlib import Path
import unittest

from . import factory, industrial, installation, parallel, reserve_system

ROOT = Path(__file__).resolve().parent
STAGE = ROOT / "Baghdad-stages"
RESERVE = ROOT / "Reserves"


def read_csv(name, folder=RESERVE):
    with (folder / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


class CommercialProgramme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((STAGE / "plan.json").read_bytes())
        cls.first, cls.both = cls.model["orders"]["300"]
        cls.records = json.loads((RESERVE / "basis.json").read_bytes())

    def test_worker_receipts_and_net_new_cash(self):
        wages = {x["trade"]: x for x in installation.wage_terms()}
        skilled = wages["skilled"]
        self.assertEqual(skilled["basic_iqd"], 150000)
        self.assertEqual(skilled["worker_iqd"], 174375)
        self.assertAlmostEqual(skilled["price_usd"], 174375 * 1.35 / factory.FX)
        for o in (self.first, self.both):
            field = o["delivery"]["installation"]
            costs = o["rates"][factory.BASIS]
            rows = field["jobs"]
            self.assertEqual(len({v["job"] for v in rows}), 26)
            for v in rows:
                self.assertAlmostEqual(
                    v["loaded_m"],
                    v["raw_wages_m"] * 2 * (1 + 0.10 + 0.25 * 0.25) * 1.35,
                )
                self.assertAlmostEqual(
                    v["loaded_m"] + v["local_operated_plant_m"],
                    v["inside_rate_m"] + v["extra_m"],
                )
            self.assertAlmostEqual(
                fsum(v["extra_m"] for v in rows), costs["build"][installation.BILL]
            )
            self.assertAlmostEqual(fsum(costs["build"].values()), costs["installed"])
            self.assertGreater(field["transport_m"], 0)
            self.assertFalse(field["supplier_accepted"])

    def test_credit_night_premium_and_charge_split_casting_once(self):
        prior = 0
        for stage, order, extra in ((1, self.first, 0), (2, self.both, 152)):
            flow = order["delivery"]["workforce"]
            self.assertEqual(flow["split_casting_hours"], extra)
            jobs = order["programme_bid"]["fronts_detail"]
            self.assertAlmostEqual(
                fsum(v["method_hours"] for v in jobs),
                flow["paid_deck_and_casting_hours"] - prior,
            )
            prior = flow["paid_deck_and_casting_hours"]
            hours, credit = installation.launcher_credit(flow)
            self.assertAlmostEqual(credit, hours * 8 * 1.1)
            (launcher,) = [
                v
                for v in order["delivery"]["installation"]["jobs"]
                if v["job"] == "launcher"
            ]
            self.assertAlmostEqual(launcher["inside_rate_m"] * 1e6, credit)
            with self.assertRaises(ValueError):
                installation.launcher_credit(
                    dict(flow, paid_rail_fed_erection_hours=hours + 1)
                )
        with self.assertRaises(ValueError):
            parallel.install([deepcopy(self.first)])

    def test_production_after_resource_loss(self):
        for order in (self.first, self.both):
            shop = order["delivery"]["vehicle"]["works"]
            site, plan = shop["site"], shop["plan"]
            self.assertEqual(plan["capacity_sets"], ceil(order["fleet"] * 1.25))
            self.assertTrue(plan["passes_queue"])
            self.assertEqual(len(plan["set_days"]), plan["capacity_sets"])
            self.assertLessEqual(
                plan["final_day"] + industrial.T["days_handover"], plan["days"]
            )
            self.assertEqual(sum(site["areas"].values()), site["floor_m2"])
            self.assertGreaterEqual(
                site["remaining_kw"], 1.1 * site["estimated_peak_kw"]
            )
            self.assertGreaterEqual(
                site["land_m2"], site["track_strip_m2"] + site["plot_m2"]
            )
            self.assertGreaterEqual(
                site["areas"]["free_bays"], site["extra_storage_m2"]
            )
            self.assertGreaterEqual(
                site["shutdown_kw"], site["estimated_peak_kw"] * 0.25
            )
            self.assertAlmostEqual(
                fsum(x["addition_usd"] for x in shop["bill"]["items"]) / 1e6,
                shop["bill"]["add_m"],
            )
            self.assertAlmostEqual(
                fsum(x["additional_hire_usd"] for x in plan["lanes"]),
                plan["hire_reserve_usd"],
            )
            for lane in plan["lanes"]:
                self.assertLessEqual(lane["utilisation"], lane["max_share"] + 1e-8)
                self.assertGreaterEqual(
                    lane["extra_setup_h"] + lane["funded_setup_h"],
                    lane["setup_h"] * lane["ordered"],
                )
                if lane["resource"] not in (industrial.ROAD, industrial.CRANE):
                    self.assertEqual(lane["standby_shifts"], 0)

    def test_separate_test_strip_and_storage_before_full_depot(self):
        previous = 0
        for order in (self.first, self.both):
            bid = order["programme_bid"]
            self.assertGreaterEqual(bid["series_start"], previous)
            previous = bid["series_finish"]
            teams = defaultdict(float)
            end = 0
            for booking in bid["strip_bookings"]:
                k = booking["team"]
                self.assertGreaterEqual(
                    booking["inspection_start"],
                    max(teams[k], booking["factory_exit_month"]),
                )
                self.assertGreaterEqual(
                    booking["strip_start"], max(end, booking["inspection_start"])
                )
                end = teams[k] = booking["strip_end"]
                self.assertGreaterEqual(
                    booking["individual_test_month"], max(bid["stabling_ready"], end)
                )
            demand = max(
                sum(
                    t <= day < u
                    for t, u in zip(bid["deliveries"], bid["passes"], strict=True)
                )
                for day in bid["deliveries"]
            )
            self.assertEqual(demand, bid["max_dispatch"])
            self.assertLessEqual(
                demand, order["delivery"]["vehicle"]["works"]["site"]["storage_sets"]
            )
            with self.assertRaises(ValueError):
                parallel.acceptance(
                    bid["deliveries"],
                    {"storage_sets": demand - 1},
                    bid["series_start"],
                    1,
                )
        self.assertGreater(self.first["programme_bid"]["stabled_before_workshop"], 0)

    def test_use_complete_bays_and_thermal_cycle_allowance(self):
        for order in (self.first, self.both):
            p = order["programme_bid"]
            for r in p["routes"]:
                lots = [v for v in p["lots"] if v["line"] == r["line"]]
                self.assertAlmostEqual(
                    fsum(v["track_m"] for v in lots), r["km"] * 2000, places=2
                )
                for lot in lots:
                    self.assertGreaterEqual(
                        lot["available_track_m"] + 0.002, lot["installed_to_m"]
                    )
                    self.assertLessEqual(lot["release"], lot["start"])
                if r["line"] == "U01":
                    self.assertGreaterEqual(lots[0]["start"], r["deck"])
                self.assertGreaterEqual(
                    lots[0]["release"], p["start"] + 6 + 28 / parallel.d.MONTH
                )
                self.assertGreaterEqual(
                    r["integrated_start"],
                    max(
                        r[k]
                        for k in (
                            "rail",
                            "stock",
                            "power",
                            "platforms",
                            "depot",
                            "type_proof",
                        )
                    )
                    + 2,
                )
                self.assertEqual(r["earn_month"] - r["integrated_start"], 6)
                self.assertFalse(r["authorisation"])
        case = self.first["programme_bid"]["battery_rotation"][0]
        self.assertEqual(
            (case["line"], case["first_month"], case["first_renewal_month"]),
            ("M09", 39, 84),
        )
        self.assertGreater(case["fixed_cycles"], case["cycle_limit"])
        self.assertEqual(case["required_in_rotation"], 44)
        self.assertLess(case["rotated_cycles"], case["cycle_limit"])

    def test_sources_repayment_and_actual_first_sale(self):
        for label in ("first", "primary"):
            for cap, o in zip(self.model[label]["facilities"], (self.first, self.both)):
                self.assertEqual(cap["order"], o["reserve_id"])
                self.assertEqual(cap["parent_assembly"], o["assembly"])
                self.assertEqual(cap["reserve_evaluation"], o["reserve_evaluation"])
                self.assertNotEqual(cap["finance_evaluation"], cap["order"])
                self.assertAlmostEqual(cap["buyer"], 0.85 * cap["contract"])
                self.assertAlmostEqual(
                    cap["total"], cap["equity"] + cap["buyer"] + cap["bank"]
                )
                self.assertAlmostEqual(cap["equity"], cap["partner"] + cap["anchor"])
                self.assertGreater(cap["total"], 2000)
        q = [x for x in read_csv("quarterly", STAGE) if x["case"] == "first only"]
        self.assertEqual(len(q), 35 * 4)
        self.assertEqual(next(int(x["q"]) for x in q if float(x["receipts"]) > 0), 14)
        self.assertLess(max(abs(float(x["residual"])) for x in q), 0.000001)
        self.assertAlmostEqual(sum(float(x["equity"]) for x in q[:4]), 290.2, places=1)
        tests = {
            (x["structure"], x["test"], x["network"]): x
            for x in read_csv("finance-tests")
        }
        stress = tests["proposed", "crew delay", "Order1"]
        self.assertGreater(int(stress["opening_quarter"]), 16)
        self.assertEqual(float(stress["early_gross_m"]), 0)
        self.assertLess(
            float(tests["proposed", "central", "Order2"]["incremental_cover"]), 1
        )
        safe = tests["incremental cover", "both", "Order2"]
        self.assertGreaterEqual(float(safe["incremental_cover"]), 1.30)
        self.assertGreater(float(safe["equity_m"]), 1200)
        self.assertFalse(
            self.model["financial_close"] or self.model["construction_release"]
        )

    def test_hourly_balance_and_same_candidate(self):
        groups = self.records["cases"]
        self.assertEqual(len(groups), 23)
        for alternatives in groups.values():
            self.assertEqual(set(alternatives), {"minimum", "resilient", "expansion"})
            self.assertEqual(len({v["candidate"] for v in alternatives.values()}), 1)
            for v in alternatives.values():
                self.assertFalse(v["physical_acceptance"])
                self.assertEqual(v["fleet"], v["active"] + v["spare"])
        case = groups["Order1"][reserve_system.PREFERRED]
        self.assertEqual(case["physical_order"], self.first["reserve_id"])
        h = read_csv("hourly")
        self.assertEqual(len(h), 8760)
        for x in h:
            self.assertAlmostEqual(
                float(x["pv_kwh"]) * 0.75, float(x["degraded_pv_kwh"]), places=4
            )
            self.assertAlmostEqual(
                float(x["load_kwh"]),
                fsum(
                    float(x[k])
                    for k in ("railway_direct_kwh", "discharge_kwh", "grid_kwh")
                ),
                places=4,
            )
        for group, name in (
            ("grid_kwh", "normal_share"),
            ("degraded_grid_kwh", "degraded_share"),
        ):
            self.assertAlmostEqual(
                1
                - fsum(float(v[group]) for v in h)
                / fsum(float(v["load_kwh"]) for v in h),
                case[name],
                places=6,
            )
        self.assertLess(case["degraded_share"], case["normal_share"])
        self.assertFalse(case["land_covers_ultimate"])
        self.assertGreater(case["worst_shortfall_mwh"], 0)
