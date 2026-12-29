"""Separate minibus legs, linked paid rail journeys and actual two-way runs."""

from collections import Counter, defaultdict
from dataclasses import replace
import csv
import json
from math import fsum
from pathlib import Path
import unittest

from engineering.feeder_service import connections, cycle_seconds
from .feeders import BUS, MARKET, unit
from .feeder_inputs import station_budget

HERE = Path(__file__).resolve().parent
FOLDER = HERE / "Feeders"


def rows(name):
    with (FOLDER / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


class Mobility(unittest.TestCase):
    def test_one_duty_includes_return_and_peak_constraint(self):
        v = unit()
        self.assertEqual((v["cycles"], v["seat_legs"], v["peak_slots"]), (24, 672, 28))
        self.assertAlmostEqual(v["paid"], 250 * 0.85 * 0.95 / 1.1)
        self.assertAlmostEqual(v["mature_usd"], v["paid"] * 2 * 350 - 36500)
        self.assertEqual((v["minimum"], v["minimum_opening"]), (53, 87))
        self.assertLess(replace(BUS, cycle_min=31).cap, BUS.cap)
        with self.assertRaises(ValueError):
            replace(BUS, cycle_min=0)
        with self.assertRaises(ValueError):
            cycle_seconds(500, 3, 0, 15, 120)
        ideal = connections(BUS, 4, 1)
        lost = connections(
            BUS,
            4,
            1,
            miss_probability=0.2,
            separate_payment_loss=0.1,
            retention_loss_per_min=0.03,
        )
        self.assertLess(lost["retention"], ideal["retention"])
        self.assertLess(MARKET.paid(BUS.cap), BUS.cap)

    def test_catchments_and_budget_for_each_independent_network(self):
        basis = json.loads((FOLDER / "basis.json").read_bytes())
        self.assertEqual(basis["counts"]["Initial"], dict(full=2966, all=3945))
        self.assertEqual(basis["counts"]["Return"], dict(full=2725, all=3629))
        self.assertFalse(basis["observed_demand"] or basis["operating_approval"])
        service = rows("supply")
        self.assertEqual(len(service), 186)
        self.assertEqual(
            len({(r["network"], r["roads"], r["plan"]) for r in service}), 186
        )
        options = {
            r["network"]: r
            for r in service
            if r["roads"] == "Return" and r["plan"] == "Single"
        }
        self.assertEqual(len(options), 23)
        for x in options.values():
            self.assertEqual(int(x["flagged_duties"]), 0)
            self.assertLessEqual(int(x["duties"]), int(x["sites"]))
            self.assertAlmostEqual(
                float(x["bus_cost_m"]), station_budget(int(x["sites"]))
            )
            self.assertAlmostEqual(
                float(x["contribution_m"]),
                float(x["annual_fares_m"]) - float(x["bus_cost_m"]),
            )
        self.assertEqual(int(options["Together"]["duties"]), 19)
        self.assertEqual(int(options["Baghdad"]["duties"]), 256)
        self.assertEqual(int(options["Order1"]["duties"]), 100)
        with (HERE / "Iraqi-Railway-Company/independent.csv").open() as stream:
            bids = list(csv.DictReader(stream))
        self.assertEqual(len(bids), 19)
        for bid in bids:
            self.assertAlmostEqual(
                float(bid["annual_minibus_usd_m"]),
                float(options[bid["network"]]["bus_cost_m"]),
            )

    def test_outer_priority_and_paid_journeys_not_added_twice(self):
        baghdad = json.loads((FOLDER / "basis.json").read_bytes())["baghdad"]
        cases = {
            x["plan"]: x
            for x in rows("networks")
            if x["network"] == "Baghdad"
            and x["roads"] == "Return"
            and x["scenario"] == x["plan"]
        }
        outer = cases["Outer"]
        self.assertGreater(
            int(outer["priority_active"]), int(cases["Pool"]["priority_active"])
        )
        self.assertGreater(float(outer["new_paid"]), float(cases["Single"]["new_paid"]))
        self.assertGreater(float(cases["Partner"]["outside_m"]), 0)
        self.assertEqual(outer["bus_cost_m"], cases["Single"]["bus_cost_m"])
        self.assertAlmostEqual(
            float(outer["paid_total"]) + baghdad["gap_paid"], 2500000, places=4
        )
        self.assertAlmostEqual(
            baghdad["orbital"] + baghdad["through"] + baghdad["urban"], 2500000
        )
        self.assertAlmostEqual(baghdad["boardings"], 2500000 * 1.25 / 0.95)
        self.assertAlmostEqual(baghdad["commercial"]["minibus"], 10.6215)

    def test_vehicle_rotation_covers_both_directions(self):
        services = rows("baghdad-runs")
        self.assertEqual(len(services), 3240)
        fleet = defaultdict(list)
        by_line = defaultdict(Counter)
        for leg in services:
            fleet[leg["train"]].append(leg)
            by_line[leg["line"]][leg["direction"]] += 1
            self.assertGreater(float(leg["end_s"]), float(leg["start_s"]))
        self.assertEqual(len(fleet), 300)
        self.assertEqual(len(by_line), 8)
        for counter in by_line.values():
            self.assertEqual(len(counter), 2)
            self.assertEqual(len(set(counter.values())), 1)
        for turns in fleet.values():
            turns.sort(key=lambda x: float(x["start_s"]))
            for first, second in zip(turns, turns[1:]):
                self.assertEqual(first["destination"], second["origin"])
                self.assertLessEqual(
                    float(first["next_ready_s"]), float(second["start_s"]) + 1e-6
                )
        (trial,) = [x for x in rows("baghdad-fleet") if float(x["target"]) == 0.2]
        self.assertEqual(int(trial["fleet"]), len(fleet) + 60)
        self.assertAlmostEqual(
            fsum(float(x["km"]) for x in services) * 365,
            float(trial["annual_train_km"]),
            places=3,
        )
