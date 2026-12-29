"""Verify the design trade-offs and the single Iraqi bill shown to readers."""

from copy import deepcopy
import csv
from itertools import pairwise
import json
from math import fsum, pi, sqrt, tan
import tomllib
import unittest

from . import affordability as cost
from .construction import construction_identity
from .finance import lender_charges
from .inputs import HERE, study

COMPANY = HERE / "Iraqi-Railway-Company"


class Affordability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = json.loads((HERE / "First-lines/summary.json").read_bytes())
        cls.pair = cls.first["candidate"]["Together"]
        stages = json.loads((HERE / "Baghdad-stages/plan.json").read_bytes())
        interval = stages["guidance"]["network"]["interval_s"]
        cls.stages = dict(stages, order=stages["orders"][str(interval)])
        cls.spec = tomllib.loads(cost.SPEC.read_text())
        cls.published = json.loads((COMPANY / "cost-basis.json").read_bytes())

    def test_same_endpoints_motion_and_girders(self):
        example = cost.corner(self.spec["corner"], 72)
        self.assertEqual(example, self.published["corner"])
        self.assertIsNone(example["civil_saving_usd_m"])
        self.assertAlmostEqual(example["delay_s"], 7.1, places=1)
        self.assertAlmostEqual(example["land_difference_m"], 20.6, places=1)
        for name, radius, pieces in [("fast", 500, 40), ("slow", 250, 20)]:
            leg = example[name]
            v = sqrt(0.8 * radius)
            reach = leg["straight_m_each_end"] + (radius + 2.25) * tan(pi / 8)
            self.assertEqual(leg["beam_screen"]["inside_radius_m"], radius)
            self.assertAlmostEqual(
                leg["outer_distance_m"] - leg["distance_m"], 4.5 * pi / 4
            )
            self.assertAlmostEqual(
                leg["outer_motion_s"] - leg["motion_s"], 4.5 * pi / 4 / v
            )
            self.assertAlmostEqual(reach, 400)
            self.assertAlmostEqual(leg["arc_m"], radius * pi / 4)
            self.assertAlmostEqual(leg["attained_kmh"], v * 3.6)
            cruise = leg["distance_m"] - v**2 / 0.6
            self.assertGreater(cruise, 0)
            self.assertAlmostEqual(leg["motion_s"], 2 * v / 0.6 + cruise / v)
            beam = leg["beam_screen"]
            self.assertEqual(beam["bays"], 40)
            self.assertEqual(beam["curved_girders"], pieces)
            self.assertEqual(
                beam["straight_girders"] + beam["closure_girders"], 80 - pieces
            )
            self.assertEqual(beam["curved_increment_usd"], pieces * 5000)
            self.assertEqual(beam["closure_increment_usd"], 6000)
        fast, slow = (example[k]["beam_screen"] for k in ("fast", "slow"))
        for leg in [fast, slow]:
            self.assertAlmostEqual(
                leg["direct_section_usd_m"], fsum(leg["section_items_usd_m"].values())
            )
            self.assertEqual((leg["supports"], leg["bearings"]), (41, 320))
        self.assertAlmostEqual(example["section_difference_usd_m"], 0.073895, 6)
        self.assertAlmostEqual(example["section_fraction"], 0.019, 3)
        self.assertAlmostEqual(
            fast["direct_section_usd_m"] + example["avoidable_work_to_halve_usd_m"],
            2 * slow["direct_section_usd_m"],
        )
        self.assertFalse(example["financing_input"])
        for bad in [
            dict(turn_degrees=0),
            dict(radius_ratio=1),
            dict(stop_to_intersection_m=205),
            dict(radius_ratio=0.01),
        ]:
            with self.assertRaises(ValueError):
                cost.corner(dict(self.spec["corner"], **bad), 72)

    def test_no_credit_for_an_unsurveyed_crossing(self):
        route = cost.load_survey()["cases"]["Together"]
        result = cost.bridge_threshold(self.pair, route["profile"])
        self.assertEqual(result, self.published["crossing"])
        self.assertEqual(
            (result["line"], result["supports"], result["threshold_m"]),
            ("T03", 11, 180),
        )
        self.assertFalse(
            result["financing_input"] or result["feasible_alignment_known"]
        )
        self.assertAlmostEqual(result["conditional_reduction_usd"], 53270)
        self.assertAlmostEqual(result["allowance_usd"], 893270)
        qty = dict(self.pair["quantities"], bridge_supports=10)
        with self.assertRaises(ValueError):
            cost.bridge_threshold(dict(self.pair, quantities=qty), route["profile"])

    def test_turns_use_the_priced_alignment(self):
        from . import curves

        service = self.pair["service"]
        with (COMPANY / "turn-limits.csv").open() as fh:
            register = list(csv.DictReader(fh))
        lines = service["rolling_stock_lines"]
        with (COMPANY / "deck-orders.csv").open() as fh:
            orders = list(csv.DictReader(fh))
        ids = {
            (r["line"], r["alignment_id"])
            for r in orders
            if r["scope"] == "opening Together"
        }
        self.assertEqual(
            ids, {(k, v["speed_screen"]["alignment_id"]) for k, v in lines.items()}
        )
        opening = [r for r in register if r["scope"] == "opening Together"]
        self.assertEqual(len(opening), 166)
        for row in register:
            self.assertEqual(row["physical_acceptance"], "False")
            radius = float(row["candidate_inside_radius_m"])
            speed = float(row["peak_kmh"]) / 3.6
            self.assertAlmostEqual(
                float(row["candidate_outside_radius_m"]) - radius, 4.5
            )
            self.assertAlmostEqual(speed**2 / radius, float(row["lateral_m_s2"]))
            self.assertLessEqual(speed**2 / radius, 0.8 + 1e-10)
            if row["scope"] == "opening Together":
                self.assertIn((row["line"], row["alignment_id"]), ids)
                self.assertEqual(row["candidate"], self.pair["cost"]["candidate"])
            else:
                self.assertLess(radius, 120)
                self.assertEqual(row["minimum_radius_hold"], "True")
                self.assertEqual(row["status"], "held")
        summary = self.published["curves"]
        self.assertEqual(len(register) - len(opening), summary["unfit"])
        self.assertEqual((summary["metro_turns"], summary["unfit"]), (14822, 9))
        # This T03 mapped corner suggested a radius above 1 km. The actual
        # inside of the proposed 400 m double-track bend governs both trains.
        row = next(r for r in opening if r["line"] == "T03" and int(r["vertex"]) == 158)
        self.assertAlmostEqual(float(row["vertex_chainage_m"]), 8407.753, 3)
        self.assertEqual(float(row["candidate_inside_radius_m"]), 397.75)
        self.assertAlmostEqual(float(row["peak_kmh"]), 3.6 * sqrt(0.8 * 397.75))
        self.assertGreater((72 / 3.6) ** 2 / 397.75, 0.8)
        for code, expected in [("M09", 609.61), ("T03", 322.37)]:
            s = lines[code]["speed_screen"]
            self.assertEqual(s["arc_limits_m"], expected)
            for peak, work in zip(
                s["leg_peak_kmh"], s["kinetic_j_per_kg"], strict=True
            ):
                self.assertAlmostEqual(work, (peak / 3.6) ** 2 / 2, places=5)

        case = cost.load_survey()["cases"]["Together"]
        line = case["net"]["lines"]["T03"]
        plan = curves.curve_plan(
            line, case["scale"], lines["T03"]["speed_screen"]["turn_review"]
        )
        self.assertEqual(plan["alignment_id"], row["alignment_id"])
        plan["turns"][0]["candidate_inside_radius_m"] += 1
        with self.assertRaisesRegex(ValueError, "Different motion and civil"):
            curves.running(line, case["scale"], None, plan)

    def test_offline_diagram_uses_the_published_trials(self):
        from . import speed_view

        study = self.published
        control = study["speed_test"]["control"]
        with (COMPANY / "speed-tests.csv").open() as fh:
            trials = [
                {
                    k: (
                        v == "True" if type(control[k]) is bool else type(control[k])(v)
                    )
                    for k, v in row.items()
                }
                for row in csv.DictReader(fh)
            ]
        actual = (COMPANY / speed_view.NAME).read_text()
        values = json.loads(actual.split('id="study">')[1].split("</script>")[0])
        self.assertEqual(values, speed_view.subset(study, trials))
        self.assertNotIn("legacy_imported", values)
        self.assertNotIn("installed_usd_m", values["trial"][0])
        self.assertEqual([r["cap_kmh"] for r in values["trial"]], list(range(45, 73)))
        self.assertEqual(values["trial"][-1]["fleet"], 56)
        self.assertNotIn("{{SPEED_STUDY}}", actual)
        workbench = (COMPANY / speed_view.WEB).read_text()
        self.assertEqual(
            values, json.loads(workbench.split('id="study">')[1].split("</script>")[0])
        )
        self.assertIn(speed_view.STYLE.read_text(), actual)
        self.assertIn(speed_view.SCRIPT.read_text(), actual)
        self.assertIn('src="../speed-view.js"', workbench)
        self.assertIn('href="../speed-view.css"', workbench)
        self.assertNotIn("<style>", workbench)
        self.assertNotIn(" style=", workbench)
        with self.assertRaises(ValueError):
            speed_view.subset(study, trials[1:])
        for key in ("construction", "peak_s", "traction_policy", "m09_alignment_id"):
            edited = deepcopy(trials)
            edited[5][key] = "other"
            with self.assertRaises(ValueError):
                speed_view.subset(study, edited)

    def test_bend_order_and_balanced_timetable_experiment(self):
        g = self.published
        arc = g["curves"]["limiting_example"]
        check = cost.curve_order(arc, 72, 0.8)
        self.assertEqual(check, g["curve_order"])
        self.assertIsNone(check["whole_section_difference_usd"])
        for name, radius, bays in [
            ("proposed", 397.75, 1),
            ("at_design_speed", 500, 2),
        ]:
            result = check[name]
            self.assertAlmostEqual(
                result["outside_arc_m"],
                (radius + 4.5) * abs(arc["signed_sweep_deg"]) * pi / 180,
            )
            self.assertEqual(result["premium_usd"], 10000 * bays)
            self.assertEqual(result["girders"], 2 * bays)
        trial = cost.recovery_trial(self.pair, g["speed_test"]["control"])
        self.assertEqual(trial, g["recovery_trial"])
        for code, visits, charges in [("M09", 16, 10), ("T03", 18, 12)]:
            run = trial[code]
            q = self.pair["power"]["lines"][code]
            self.assertEqual(run["extra_stop_s"], 6)
            self.assertEqual(run["dwell_s"], 41)
            self.assertAlmostEqual(
                q["circulation_s"] + visits * 6 + 2 * run["per_end_recovery_s"],
                24 * 120,
            )
            self.assertAlmostEqual(
                run["free_berth_s"] + 180 + run["per_end_recovery_s"], 240
            )
            self.assertGreater(
                run["free_berth_s"],
                g["speed_test"]["control"]["stub_clear_lower_bound_s"],
            )
            self.assertLess(run["original_margin_kwh"], 1)
            self.assertAlmostEqual(
                run["available_kwh"], (charges * 25 + 2 * 134) * 0.7 * 6720 / 3600
            )
            self.assertAlmostEqual(
                run["margin_kwh"],
                q["slower_margin_kwh"] + charges * 6 * 0.7 * 6720 / 3600,
            )
            self.assertLess(run["margin_kwh"], run["lost_one_pulse_kwh"])
            self.assertFalse(run["physical_acceptance"] or run["financing_input"])

    def test_single_acceleration_selects_a_reachable_speed(self):
        import numpy as np
        from .curves import _run_profile

        # A short limit at the stop does not yet bind. A restriction at
        # cruising speed constrains the entire leg under the chosen policy.
        length = np.array([10.0, 590.0, 200.0, 600.0])
        stops = np.array([0, 4])
        for cap in [13.0, 20.0]:
            bounds = np.array([5.0, 20.0, cap, 20.0])
            top, time, work, distance, peak = _run_profile(
                length, bounds, stops, 0.6, "single_peak"
            )
            self.assertAlmostEqual(peak[0], cap)
            self.assertLessEqual(top[0], 5)
            self.assertAlmostEqual(distance[0], 1400)
            self.assertAlmostEqual(time[0], 1400 / cap + cap / 0.6)
            self.assertAlmostEqual(work[0], cap**2 / 2)
            _, other, draw, _, _ = _run_profile(
                length, bounds, stops, 0.6, "reaccelerate"
            )
            if cap == 13:
                self.assertLess(other[0], time[0])
                self.assertGreater(draw[0], work[0])
            else:
                self.assertAlmostEqual(time[0], other[0])
        sw = self.published["speed_test"]
        one, more = sw["control"], sw["reacceleration"]
        for k in (
            "candidate",
            "construction",
            "cap_kmh",
            "m09_alignment_id",
            "t03_alignment_id",
            "peak_s",
        ):
            self.assertEqual(one[k], more[k])
        self.assertNotEqual(one["evaluation"], more["evaluation"])
        self.assertEqual((one["m09_dwell_s"], more["m09_dwell_s"]), (35, 38))
        self.assertLess(one["grid_gwh"], more["grid_gwh"])
        self.assertLess(one["installed_usd_m"], more["installed_usd_m"])
        self.assertEqual(one["fleet"], more["fleet"] + 1)

    def test_reprice_at_matched_service(self):
        with (COMPANY / "speed-tests.csv").open() as fp:
            rows = list(csv.DictReader(fp))
        self.assertEqual([int(r["cap_kmh"]) for r in rows], list(range(72, 44, -1)))
        self.assertEqual({r["peak_s"] for r in rows}, {"120"})
        self.assertEqual(
            {r["candidate"] for r in rows}, {self.pair["cost"]["candidate"]}
        )
        self.assertEqual(len({r["construction"] for r in rows}), 1)
        self.assertEqual(len({r["evaluation"] for r in rows}), len(rows))
        self.assertEqual(rows[0]["evaluation"], self.pair["cost"]["evaluation"])
        for r in rows:
            self.assertEqual(r["physical_acceptance"], "False")
            self.assertGreaterEqual(float(r["min_cycle_margin_s"]), 0)
            self.assertEqual(
                float(r["min_cycle_margin_s"]),
                min(
                    float(r["min_" + b + "_margin_s"])
                    for b in ("peak", "shoulder", "quiet")
                ),
            )
            self.assertAlmostEqual(
                float(r["present_total_usd_m"]),
                fsum(
                    float(r[k])
                    for k in (
                        "installed_usd_m",
                        "present_operations_usd_m",
                        "present_renewals_usd_m",
                    )
                ),
            )
        self.assertAlmostEqual(float(rows[0]["min_cycle_margin_s"]), 116.613228)
        self.assertAlmostEqual(float(rows[0]["two_berth_free_s"]), 1.445075)
        self.assertEqual(rows[0]["two_berth_time_screen"], "False")
        self.assertAlmostEqual(
            float(rows[0]["m09_distributed_peak_s_per_call"]) * 16, 116.613228
        )
        self.assertAlmostEqual(
            float(rows[0]["t03_distributed_peak_s_per_call"]) * 18, 117.10985
        )
        self.assertAlmostEqual(float(rows[0]["after_distribution_free_s"]), 60)
        self.assertEqual(rows[0]["after_distribution_time_screen"], "True")
        self.assertEqual(rows[72 - 49]["needs_rotation"], "True")
        self.assertEqual(
            min(rows, key=lambda r: float(r["present_total_usd_m"]))["cap_kmh"], "57"
        )
        for fast, slow in pairwise(rows):
            for key in ("m09_seconds", "t03_seconds", "fleet"):
                self.assertGreaterEqual(float(slow[key]), float(fast[key]))
        ok = [r for r in rows if r["charging_screen"] == "True"]
        for field, metric in [
            ("least_capital", "installed_usd_m"),
            ("least_present_cost", "present_total_usd_m"),
        ]:
            chosen = min(ok, key=lambda r: float(r[metric]))
            self.assertEqual(
                self.published["speed_test"][field]["evaluation"], chosen["evaluation"]
            )
        self.assertEqual(
            [int(rows[72 - i]["fleet"]) for i in (72, 69, 60, 47)], [56, 56, 56, 60]
        )

    def test_ledger_counts_both_tracks_at_every_interface(self):
        with (COMPANY / "deck-orders.csv").open() as fp:
            records = list(csv.DictReader(fp))
        self.assertEqual(
            {row["scope"] for row in records},
            set(cost.NAMES) | {"opening " + k for k in self.first["candidate"]},
        )
        for r in records:
            n = int(r["budget_bays"])
            self.assertEqual(int(r["budget_girders"]), 2 * n)
            self.assertEqual(
                int(r["support_positions"]), n + int(r["closed"] == "False")
            )
            self.assertEqual(int(r["bearings"]), 8 * n)
            self.assertEqual(
                sum(
                    int(r[k])
                    for k in ("straight_bays", "special_bays", "reserved_bays")
                ),
                n,
            )
            self.assertEqual(r["held_bays"], r["holds_on_road"])
            self.assertEqual(r["physical_acceptance"], "False")
            self.assertEqual(r["delivery_release"], "False")
            self.assertLessEqual(2 * int(r["held_bays"]), int(r["loaded_beam_trips"]))
            self.assertGreaterEqual(int(r["haul_vehicles_per_front"]), 2)
            self.assertEqual(
                int(r["haul_drivers_per_shift"]), int(r["haul_vehicles_per_front"])
            )
            self.assertGreaterEqual(
                int(r["road_shift_bookings"]) * 8 * int(r["haul_drivers_per_shift"]),
                float(r["driver_hours_per_trip"]) * int(r["loaded_beam_trips"]),
            )
            costed = sum(
                int(r[k + "_girders"]) * v[cost.deck.INDEX]
                for k, v in cost.beams.RATES.items()
            )
            self.assertAlmostEqual(costed, float(r["special_increment_usd"]))
            if r["selected_planning_method"] == "rail_24h":
                self.assertGreater(
                    float(r["mean_axle_t"]), float(r["operating_max_axle_t"])
                )
                self.assertGreater(
                    float(r["girder_width_m"]), float(r["clear_channel_m"])
                )
                self.assertEqual(r["raised_cradle_review"], "True")
            else:
                self.assertEqual(n * 2, int(r["loaded_beam_trips"]))
            self.assertLessEqual(float(r["material_adjustment_usd"]), 1e-6)
        pair = [x for x in records if x["scope"] == "opening Together"]
        self.assertEqual([int(r["budget_bays"]) for r in pair], [744, 584])
        self.assertEqual([int(r["reserved_bays"]) for r in pair], [54, 78])
        self.assertEqual(self.published["opening"]["deck"]["budget_girders"], 2656)
        first = self.first["candidate"]["Together"]
        self.assertEqual(
            {r["bay_schedule_id"] for r in pair},
            {r["bay_schedule_id"] for r in first["orders"]},
        )

    def test_bay_quantity_controls(self):
        from . import construction as c

        scale = c.beams.holistic_network.LOCAL_METRES
        line = dict(
            geometry=[[0, 0], [220 / scale[0], 0]],
            station_ids=[],
            loop=False,
            one_way_km=0.22,
        )
        net = dict(lines=dict(X=line))

        def run(a, b, spans=()):
            profile = dict(
                X=dict(wet_m=[[a, b]], bridges_m=spans, runs=[], flyovers=[])
            )
            return next(c.orders(net, profile, scale))

        plain = run(90, 130)
        self.assertEqual(
            (plain["reserved_bays"], plain["budget_girders"], plain["special_bays"]),
            (3, 22, 0),
        )
        self.assertAlmostEqual(plain["held_m"], 60)
        wider = run(90, 130, [(70, 150)])
        self.assertEqual(wider["reserved_bays"], 4)
        self.assertAlmostEqual(wider["held_m"], 80)
        self.assertEqual(run(90, 130.01)["reserved_bays"], 4)
        for r in plain["crew_shifts"]:
            self.assertLessEqual(
                r["paid_hours"], r["staffed_front_shifts"] * 8 * r["posts_per_front"]
            )
        bays = [cost.deck.Bay(i, i + 20, "straight_20m", 40) for i in range(0, 220, 20)]
        ring = cost.deck.delivery(bays, 0.22, "road_day", closed=True)
        self.assertEqual(ring["support_positions"], 11)
        self.assertLess(ring["measured_adjustment_usd"]["seam"], 0)
        self.assertAlmostEqual(ring["measured_adjustment_usd"]["measured_stock"], 0)
        with self.assertRaises(ValueError):
            list(cost.deck.takeoff([], 0, 200))

    def test_scope_and_comparator_are_separate(self):
        case = cost.ledger(self.first, self.stages, self.spec)
        self.assertEqual(case, {k: self.published[k] for k in case})
        self.assertFalse(
            case["physical_acceptance"] or case["supplier_prices_confirmed"]
        )
        for name in ("opening", "stage"):
            row = case[name]
            self.assertAlmostEqual(
                fsum(row["works_usd_m"].values()), row["installed_usd_m"]
            )
            self.assertAlmostEqual(
                row["usd_m_per_km"] * row["km"], row["installed_usd_m"]
            )
        updated = deepcopy(self.spec)
        ref = updated["legacy_imported"]
        ref["equipment_usd"] += 1000000
        ref["total_usd"] += 1000000
        new = cost.ledger(self.first, self.stages, updated)
        self.assertNotEqual(new.pop("legacy_imported"), case.pop("legacy_imported"))
        self.assertEqual(new, case)
        ref["total_usd"] += 10
        with self.assertRaises(ValueError):
            cost.imported(ref, case["opening"])
        order = deepcopy(self.stages["order"][0])
        order["rates"][cost.BASIS]["build"]["unassigned"] = 0
        with self.assertRaises(ValueError):
            cost.stage_bill(order)

    def test_annual_reconciliation(self):
        stage = self.stages["first"]
        total = fsum(self.published["stage"]["concession_usd_m"].values())
        pay = [
            "works",
            "formation",
            "fees",
            "premium",
            "undrawn_fee",
            "build_interest",
            "bridge_interest",
            "operating",
            "renewal_bill",
            "buyer_interest",
            "bank_interest",
        ]
        self.assertAlmostEqual(
            fsum(row[key] for row in stage["annual"] for key in pay), total
        )
        self.assertAlmostEqual(total, 5664.7, places=1)
        missing = dict(stage, annual=stage["annual"][:-1])
        with self.assertRaises(ValueError):
            cost.life_cost(dict(first=missing))
        altered = deepcopy(stage)
        altered["annual"][2]["bank_principal"] += 1
        with self.assertRaises(ValueError):
            cost.life_cost(dict(first=altered))

    def test_ground_sections_pay_for_replacement_works(self):
        for name, expected in [("Baghdad", 406.64), ("Mid-Euphrates", 609.94)]:
            result = self.published["ground_works"][name]
            record = study(name)
            self.assertEqual(cost.ground_works(record), result)
            self.assertAlmostEqual(
                result["installed_difference_usd_m"], expected, places=2
            )
            self.assertLess(
                result["ground_works_usd_m"], result["deck_work_displaced_usd_m"] / 2
            )
            self.assertGreater(result["ground_works_usd_m"], 0)
            self.assertLess(result["whole_network_change_fraction"], 0.2)
            self.assertFalse(result["financing_input"])
            different = dict(
                record["raised"],
                service=dict(record["raised"]["service"], fleet_trainsets=1),
            )
            with self.assertRaises(ValueError):
                cost.ground_works(dict(record, raised=different))

    def test_prices_cannot_identify_a_physical_change(self):
        city = study("Baghdad")
        system = city["systems"]
        profile = city["geography"]["cases"]["extended"]["profile"]

        def digest(row):
            return construction_identity(system["candidate_id"], profile, row)

        value = digest(system)
        self.assertEqual(value, system["construction_id"])
        orders = deepcopy(system["elevated_orders"])
        orders[0]["civil_scope_usd"][cost.BASIS] += 1
        self.assertEqual(digest(dict(system, elevated_orders=orders)), value)
        orders[0]["bearings"] += 1
        self.assertNotEqual(digest(dict(system, elevated_orders=orders)), value)
        foundations = dict(system["foundation_schedule"], bored_length_m=24)
        self.assertNotEqual(
            digest(dict(system, foundation_schedule=foundations)), value
        )

    def test_both_loans_charge_only_on_undrawn_balances(self):
        charges = lender_charges(buyer=85, bank=15, years=2, bank_advance=10)
        self.assertEqual(charges["arrangement"], 2)
        self.assertEqual(charges["premium"], 4.25)
        self.assertEqual(charges["standby"], [0.45, 0.225])
        self.assertAlmostEqual(charges["total"], 6.925)
        with self.assertRaises(ValueError):
            lender_charges(85, 15, 2, 16)
