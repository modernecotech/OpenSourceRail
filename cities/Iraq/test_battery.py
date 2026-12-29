"""Checks on the Iraqi powered-train enquiry and its independent loan alternatives."""

from collections import defaultdict
import csv
import json
import math
import unittest
from unittest.mock import patch

import numpy as np

from . import energy
from .factory import BAT, CASES
from .inputs import HERE, NAMES, study
from .evaluation import folder
from .first_routes import PILOT
from .first_cash import opening_renewals

COMPANY = HERE / "Iraqi-Railway-Company"


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


class BatteryEquipment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.options = json.loads((PILOT / "summary.json").read_bytes())["candidate"]
        cls.pair = cls.options["Together"]

    def test_empty_power_and_weight_margins_rejected(self):
        train = energy.train()
        self.assertFalse(train["battery_qualified"])
        self.assertAlmostEqual(train["working_kwh"], 1142.4)
        self.assertAlmostEqual(train["emergency_aged"], 61.44)
        self.assertAlmostEqual(train["emergency_required"], 50.4)
        self.assertAlmostEqual(train["installed_increment_kg"], 23316.64)
        self.assertGreater(train["rail_brake_kn_each"], 14.6)
        self.assertLess(train["shaft_kw"], train["shaft_allowance_kw"])
        for edit in (
            {"central_kg": 221950},
            {"service_kwh": 64},
            {"maximum_discharge_c": 3},
        ):
            with self.subTest(edit=edit), patch.dict(BAT, edit), self.assertRaises(
                ValueError
            ):
                energy.train()

    def test_repeating_deficit_crosses_the_last_stop(self):
        deficit = energy.maximum_excursion
        # The fourth stop carries 9 kWh into the next circuit.
        self.assertEqual(deficit([8, 7, 2, 9], [0, 25, 1, 0]), 25)
        self.assertIsNone(deficit([8, 7, 2, 9], [0, 24, 1, 0]))
        for pair in [([1, 2], [3]), ([0, 2], [1, 1]), ([1], [-1])]:
            with self.assertRaises(ValueError):
                deficit(*pair)
        # Brute-force all single lost pulses, allowing several cycles to recover.
        load = [5, 8, 4, 5, 6]
        pulses = [0, 15, 0, 19, 0]
        bound = deficit(load, pulses) + max(pulses)
        for lost in (1, 3):
            amount = 0
            for tick in range(60):
                i = tick % len(load)
                amount += load[i]
                self.assertLessEqual(amount, bound)
                if tick != 10 + lost:
                    amount = max(0, amount - pulses[i])

    def test_storage_has_no_free_opening_energy(self):
        dispatch = energy.shift
        net = dispatch(np.array([5.0, 0.0, 10.0]), np.array([0.0, 4.0, 0.0]), 10, 4)
        self.assertAlmostEqual(net["buffer_out_gwh"] * 1e6, 4 * energy.SUN["roundtrip"])
        self.assertAlmostEqual(
            net["peak_hour_grid_mw"] * 1000, max(5, 10 - 4 * energy.SUN["roundtrip"])
        )
        night = dispatch(np.array([7.0, 0.0]), np.array([0.0, 9.0]), 2, 3)
        self.assertEqual(night["solar_used_gwh"], 0)
        self.assertAlmostEqual(night["closing_mwh"], 0.002)
        self.assertGreater(night["spill_gwh"], 0)

    def test_average_day_matches_weather_and_bills(self):
        p = self.pair["power"]
        rows = read(PILOT / "hourly-power.csv")
        self.assertEqual([int(x["hour"]) for x in rows], list(range(24)))
        for row in rows:
            self.assertAlmostEqual(
                float(row["demand_mw"]),
                sum(float(row[k]) for k in ("direct_mw", "stored_solar_mw", "grid_mw")),
            )
        for terms, label in (
            (["demand_mw"], "annual_load_gwh"),
            (["grid_mw"], "annual_grid_gwh"),
            (["direct_mw", "stored_solar_mw"], "solar_used_gwh"),
            (["direct_mw", "unused_mw", "into_store_mw"], "solar_generated_gwh"),
        ):
            self.assertAlmostEqual(
                sum(float(x[k]) for x in rows for k in terms) * 0.365,
                p[label],
                places=6,
            )
        self.assertTrue(0.61 < p["solar_fraction"] < 0.62)
        self.assertTrue(0 < p["low_sun_fraction"] < p["solar_fraction"])
        self.assertEqual(p["traction_years"], 5)
        replacements = self.pair["renewals"]
        self.assertEqual(
            [x["year"] for x in replacements if x["scope"] == "inverters"], [15, 30]
        )
        self.assertFalse(
            any(
                x["year"] >= 30
                for x in opening_renewals(self.pair["components"]["optimised"], 30)
            )
        )
        self.assertEqual(
            [
                x["year"]
                for x in replacements
                if x["scope"].startswith("traction storage")
            ],
            list(range(5, 31, 5)),
        )

    def test_charger_berths_and_dwell(self):
        p = self.pair["power"]
        f = [x for x in read(PILOT / "charging.csv") if x["opening"] == "Together"]
        self.assertEqual(len(set(x["station"] for x in f)), 14)
        self.assertEqual(sum(int(x["faces"]) for x in f), 30)
        self.assertEqual(
            sum(int(x["faces"]) * float(x["kw_each"]) for x in f), p["departure_kw"]
        )
        for k, row in p["lines"].items():
            self.assertLess(row["standard_slow_margin_kwh"], 0)
            self.assertGreater(row["slower_margin_kwh"], 0)
            self.assertLess(row["reduced_missed_bound_kwh"], energy.USABLE)
            self.assertEqual(row["dwell_s"], 35)
            idle = max(
                math.ceil(row["circulation_s"] * rate / 3600) * 3600 / rate
                - row["circulation_s"]
                for rate in p["frequencies"][k]
            )
            self.assertAlmostEqual(idle, row["max_rounding_s"])
            self.assertAlmostEqual(
                row["hot_idle_kwh"] * energy.DRIVE["battery_discharge_efficiency"],
                idle * BAT["hot_auxiliary_kw"] / 3600,
            )
        for n in NAMES:
            s = study(n)["systems"]
            power = s["power"]
            self.assertEqual(power["continuous_contact_supply_m"], 0)
            self.assertEqual(power["pantographs"], 0)
            self.assertFalse(power["measured_safety"])
            self.assertGreater(power["solar_fraction"], 0.5)
            stops = read(folder(n) / "stations.csv")
            self.assertEqual({x["line"] for x in stops}, set(power["lines"]))
            for stop in stops:
                line = power["lines"][stop["line"]]
                self.assertTrue(line["dwell_trials"][-1]["clear"])
                self.assertFalse(any(t["clear"] for t in line["dwell_trials"][:-1]))
                self.assertEqual(
                    int(stop["stop_s"]),
                    (
                        s["service"]["terminal_turnback_s"]
                        if stop["reversal"] == "True"
                        else line["dwell_s"]
                    ),
                )
                self.assertEqual(
                    int(stop["charger_kw_per_face"]),
                    line["kw_per_face"] if stop["id"] in line["stations"] else 0,
                )

    def test_purchases_build_installed_price(self):
        orders = defaultdict(list)
        packages = defaultdict(float)
        for row in read(PILOT / "buy-list.csv"):
            orders[row["opening"], row["rates"]].append(row)
            self.assertEqual(row["supplier_price_verified"], "False")
            self.assertAlmostEqual(
                float(row["quantity"]) * float(row["unit_usd"]) / 1e6,
                float(row["usd_m"]),
            )
        for row in read(PILOT / "export-scope.csv"):
            packages[row["opening"], row["rates"]] += float(row["request_usd_m"])
            self.assertEqual(row["eligibility_confirmed"], "False")
        self.assertEqual(tuple(CASES), ("optimised",))
        self.assertEqual(set(orders), {(k, "optimised") for k in self.options})
        for n, a in self.options.items():
            for level in CASES:
                t = a["terms"]
                self.assertEqual(set(a["components"]), {level})
                rows = orders[n, level]
                self.assertEqual(set(r["assembly"] for r in rows), {a["assembly_id"]})
                self.assertAlmostEqual(
                    sum(float(x["usd_m"]) for x in rows), t["installed"]
                )
                self.assertAlmostEqual(packages[n, level], t["contract"])
        units = {
            x["item"]: float(x["quantity"]) for x in orders["Together", "optimised"]
        }
        trains = self.pair["service"]["fleet_trainsets"]
        self.assertEqual(trains, 56)
        self.assertEqual(units["wheelset"], trains * 24)
        self.assertEqual(units["traction_pack"], trains * 2400)
        self.assertEqual(units["door_controller"], trains * 48)
        self.assertEqual(units["door"], units["door_controller"])
        self.assertEqual(units["platform_doors"], 21 * 48)
        self.assertEqual(units["lift"], 40)
        f = self.pair["factory"]
        self.assertEqual(f["cars"], trains * 6)
        self.assertEqual(sum(x["cars"] for x in f["frame_orders"]), trains * 6)
        self.assertAlmostEqual(units["steel"] / (trains * 6), 5905.82958611)
        self.assertGreater(units["steel"], f["gross_car_kg"] * trains * 6)
        self.assertEqual(f["direct_hours"], trains * 6000)
        self.assertLess(f["frame_hours"], f["direct_hours"])

    def test_network_price_conditions_apply_to_every_order(self):
        bids = json.loads((COMPANY / "accounts.json").read_bytes())["independent"]
        groups = defaultdict(dict)
        for row in read(COMPANY / "equipment.csv"):
            name = row["network"]
            a = bids[name]
            self.assertEqual(a["cost_basis"], "optimised")
            self.assertEqual(row["supplier_price_verified"], "False")
            self.assertEqual(int(row["trains"]), a["fleet"])
            self.assertEqual(row["study"], study(name)["study_id"])
            self.assertFalse({"low_usd", "base_usd", "high_usd"} & set(row))
            self.assertGreater(float(row["bid_unit_usd"]), 0)
            self.assertAlmostEqual(
                float(row["bid_unit_usd"]) * float(row["quantity"]) / 1e6,
                float(row["bid_total_usd_m"]),
            )
            ident = (row["scope"], row["item"])
            self.assertNotIn(ident, groups[name])
            groups[name][ident] = float(row["quantity"])
        self.assertEqual(set(groups), set(NAMES))
        for n, quantities in groups.items():
            fleet = bids[n]["fleet"]
            self.assertEqual(quantities["vehicles", "tcms_node"], fleet * 6)
            self.assertEqual(quantities["vehicles", "traction_pack"], fleet * 2400)
            self.assertEqual(quantities["vehicles", "motor_gear"], fleet * 24)

    def test_funding_note_uses_the_matched_sales_cases_and_binding_loan_limit(self):
        cases = {(r["network"], r["case"]): r for r in read(COMPANY / "financing.csv")}
        note = (HERE / "FUNDING.md").read_text()
        weak = cases["Together", "sponsor 200 three quarters"]
        self.assertIn(
            f"cover drops to {float(weak['cover']):.2f}× and its nominal pre-tax equity IRR "
            f"falls to {float(weak['irr']):.1%}.",
            note,
        )
        for name in ("First", "Together"):
            for load in (100, 90, 75):
                trial = cases[name, f"minimum cash {load}%"]
                extra = 0.95 * float(trial["installed"]) - float(trial["eligible_loan"])
                self.assertLess(extra, float(trial["outside"]))
                self.assertAlmostEqual(float(trial["bank"]), extra, delta=0.002)
                self.assertGreater(float(trial["cover"]), 1.30)
        self.assertIn("95% ceiling on total works debt", note)
        self.assertIn(f"${float(trial['through_opening']):.3f}m through opening", note)

    def test_funding_does_not_extend_the_export_contract_to_all_works(self):
        cases = {(r["network"], r["case"]): r for r in read(COMPANY / "financing.csv")}
        for n, cash, threshold in (
            ("First", 167.6999, 48878),
            ("Together", 200, 139485),
        ):
            limit = 200
            r = cases[n, f"sponsor {limit} average ticket"]
            self.assertEqual(r["screen"], "True")
            self.assertAlmostEqual(float(r["through_opening"]), cash, places=4)
            self.assertEqual(float(r["minimum"]), threshold)
            self.assertAlmostEqual(float(r["equity_down"]), 0.15 * float(r["export"]))
            self.assertLess(float(r["eligible_loan"]), 0.3 * float(r["installed"]))
            self.assertLess(float(r["burden_10"]), float(r["burden_3"]))
            s = cases[n, "five per cent at 2.00"]
            self.assertEqual(s["screen"], "True")
            self.assertAlmostEqual(
                float(s["equity_works"]), 0.05 * float(s["installed"])
            )
            self.assertAlmostEqual(float(s["iraqi_down"]), 0.10 * float(s["export"]))
            self.assertGreater(float(s["through_opening"]), float(s["equity_works"]))
            needed = [
                float(cases[n, f"minimum cash {v}%"]["through_opening"])
                for v in (100, 90, 75)
            ]
            self.assertEqual(needed, sorted(needed))
            self.assertLess(needed[-1], limit)
            self.assertTrue(
                all(
                    x["installed"] == r["installed"]
                    for (network, label), x in cases.items()
                    if network == n
                    and label.startswith(
                        (
                            "sponsor",
                            "threshold",
                            "minimum cash",
                            "five per cent",
                            "fifteen per cent",
                        )
                    )
                )
            )
            self.assertGreaterEqual(float(r["capacity"]), threshold)
        alternate = cases["Together", "sponsor 500 average ticket"]
        self.assertAlmostEqual(float(alternate["through_opening"]), 320.011, places=3)
        self.assertEqual(float(alternate["bank"]), 0)
        self.assertEqual(
            cases["Together", "sponsor 200 three quarters"]["screen"], "True"
        )
        leveraged = cases["Together", "five per cent at 2.00"]
        quiet = cases["Together", "five per cent at 2.00 75%"]
        self.assertEqual(quiet["screen"], "True")
        self.assertAlmostEqual(float(leveraged["equity_works"]), 19.892, places=3)
        self.assertAlmostEqual(float(leveraged["through_opening"]), 114.883, places=3)
        self.assertAlmostEqual(float(quiet["cover"]), 1.65, places=2)
        self.assertEqual(leveraged["bank"], quiet["bank"])
        self.assertLess(float(quiet["irr"]), float(leveraged["irr"]))
        self.assertLess(float(leveraged["minimum"]), float(leveraged["capacity"]))
