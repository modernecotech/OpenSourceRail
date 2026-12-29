"""Numerical, physical-scope and publication checks for all Iraqi concessions."""

import unittest
from copy import deepcopy
from itertools import combinations, pairwise
import json
from .inputs import NAMES, study, REGION
from .survey import CITIES, PARAM
from .metropolitan import validate_region
from .corridors import route_graph, validate
from .evaluation import folder
from .profile import D, quantities
from .estate import opportunities, C


class Metropolitan(unittest.TestCase):
    def test_equal_service_and_profile(self):
        self.assertEqual(len(NAMES), 19)
        for name in NAMES:
            with self.subTest(name=name):
                d = study(name)
                note = (folder(name) / "README.md").read_text()
                for city in CITIES if name == REGION else [name]:
                    self.assertIn(f"planning/index.html?city={city.lower()})", note)
                g = d["geography"]
                case = g["cases"]["extended"]
                net = case["net"]
                s = d["systems"]
                other = d["raised"]
                self.assertFalse(
                    d["procurement_release"]
                    or d["physical_acceptance"]
                    or d["operating_release"]
                )
                self.assertIsNone(d["comparison"]["eligible_economic_lead"])
                self.assertEqual(net["candidate_id"], s["candidate_id"])
                self.assertEqual(s["service"], other["service"])
                for trial in (s, other):
                    jobs = trial["elevated_orders"]
                    qty = trial["quantities"]
                    n = qty["budget_bays"]
                    self.assertEqual(qty["budget_girders"], 2 * n)
                    self.assertEqual(qty["bearings"], 8 * n)
                    self.assertEqual(
                        qty["support_positions"], n + sum(not z["closed"] for z in jobs)
                    )
                    self.assertEqual(
                        trial["foundation_schedule"]["route_supports"],
                        qty["support_positions"],
                    )
                    self.assertEqual(
                        2 * n,
                        sum(
                            v
                            for k, v in trial["beam_screen"].items()
                            if not k.endswith("_m")
                        ),
                    )
                    self.assertEqual(
                        len(jobs),
                        len(trial["programme"]["road_line_programmes"])
                        + len(trial["programme"]["paired_line_programmes"]),
                    )
                    self.assertFalse(any(x["delivery_release"] for x in jobs))
                self.assertNotEqual(s["evaluation_id"], other["evaluation_id"])
                self.assertEqual(s["service"]["directional_headway_s"], 360)
                self.assertEqual(s["service"]["operating_hours_day"], 18)
                self.assertEqual(case["checks"]["unlinked_stations"], [])
                self.assertEqual(case["checks"]["lines_outside_two_changes"], 0)
                self.assertFalse(case["checks"]["sensitive_area_conflicts"])
                self.assertEqual(
                    set(s["service"]["rolling_stock_lines"]), set(net["lines"])
                )
                validate(net, g["scale"])
                q = s["quantities"]
                self.assertEqual(q["tunnel_km"], 0)
                self.assertTrue(0 < q["ground_m"] <= q["suburban_m"])
                self.assertEqual(q["ramps"] * D, round(q["ramp_m"], 3))
                self.assertAlmostEqual(
                    sum(q[k + "_m"] for k in ("ground", "ramp", "elevated")),
                    q["service_route_km"] * 1000,
                    places=3,
                )
                self.assertAlmostEqual(q["fencing_m"], 2 * q["ground_m"], places=3)
                self.assertGreaterEqual(
                    q["access_packages"], q["mapped_access_packages"]
                )
                self.assertEqual(other["quantities"].get("ground_m", 0), 0)
                for k, amount in quantities(case["profile"]).items():
                    self.assertAlmostEqual(q[k], amount)
                self.assertGreater(d["savings"]["optimised"]["installed_usd_m"], 0)
                for level, delta in d["savings"].items():
                    a, b = (z["cost_cases"][level] for z in (s, other))
                    self.assertAlmostEqual(
                        delta["installed_usd_m"],
                        b["installed_planning_usd_m"] - a["installed_planning_usd_m"],
                    )
                    self.assertAlmostEqual(
                        delta["present_usd_m"],
                        b["whole_life_present_usd_m"] - a["whole_life_present_usd_m"],
                    )
                    self.assertLessEqual(
                        delta["full_common_and_stations_usd_m"],
                        delta["no_station_credit_usd_m"],
                    )
                    self.assertLessEqual(
                        delta["no_station_credit_usd_m"], delta["installed_usd_m"]
                    )
                    self.assertGreater(a["direct_scope_usd_m"]["grade_separation"], 0)
                    self.assertGreater(a["direct_scope_usd_m"]["intrusion_rescue"], 0)
                self.assertEqual(set(d["savings"]), {"optimised"})
                self.assertEqual(set(s["cost_cases"]), {"optimised"})
                self.assertGreater(d["savings"]["optimised"]["present_usd_m"], 0)
                self.assertGreaterEqual(
                    min(d["costs"]["extended"]["radius_m"].values()),
                    PARAM["alignment"]["target_radius_m"],
                )
                self.assertGreater(len(g["context"]), 0)
                if name != REGION:
                    core = g["cases"]["core"]
                    self.assertLess(core["access"]["people"], case["access"]["people"])
                    self.assertFalse(
                        core["net"]["stations"].keys() - net["stations"].keys()
                    )
                for k, line in net["lines"].items():
                    p = case["profile"][k]
                    self.assertEqual(p["runs"][0]["start_m"], 0)
                    for prev, nxt in pairwise(p["runs"]):
                        self.assertAlmostEqual(prev["end_m"], nxt["start_m"])
                    at = [
                        line["station_chainage_km"][x] * 1000
                        for x in line["station_ids"]
                    ]
                    for x in p["runs"]:
                        if x["kind"] == "ground":
                            self.assertGreaterEqual(
                                x["end_m"] - x["start_m"],
                                PARAM["civil"]["min_ground_run_m"] - 0.001,
                            )
                        if x["kind"] == "ramp":
                            self.assertFalse(
                                any(x["start_m"] < a < x["end_m"] for a in at)
                            )
                        self.assertGreater(x["end_m"], x["start_m"])
                    self.assertAlmostEqual(
                        p["runs"][-1]["end_m"], line["one_way_km"] * 1000, places=3
                    )
                    self.assertGreaterEqual(
                        min(b - a for a, b in pairwise(at)), 750 - 1e-3
                    )

    def test_no_commercial_credit_in_exclusions(self):
        for n in NAMES:
            d = study(n)
            e = d["geography"]["cases"]["extended"]
            _, strips = opportunities(n, e, d["systems"]["service"])
            self.assertGreater(len(strips), 0)
            for strip in strips:
                k = strip["line"]
                a, b = strip["start_m"], strip["end_m"]
                p = e["profile"][k]
                self.assertTrue(
                    any(
                        z["kind"] == "elevated"
                        and z["start_m"] <= a < b <= z["end_m"] + 0.001
                        for z in p["runs"]
                    )
                )
                for x, y, tag, _, _ in p["observations"]:
                    space = (
                        C["water_clearance_m"]
                        if tag == "W"
                        else (
                            C["major_clearance_m"]
                            if tag in ("T", "new-track", "arterial")
                            else C["site_clearance_m"]
                        )
                    )
                    self.assertTrue(
                        y + space <= a + 1e-4 or x - space >= b - 1e-4,
                        (n, k, x, y, a, b),
                    )

    def test_baghdad_spokes(self):
        d = study("Baghdad")
        g = d["geography"]
        contour = g["detail"]["contour"]
        for key in (
            "parallel_suburban_corridors",
            "missing_contour_crossings",
            "close_departures",
        ):
            self.assertFalse(contour[key])
        core = g["cases"]["core"]["net"]
        extended = g["cases"]["extended"]["net"]
        self.assertEqual(len(g["detail"]["extends"]), 6)
        self.assertEqual(len(g["targets"]), 9)
        self.assertIn("Airport-00", extended["stations"])
        for r in g["detail"]["extends"]:
            calls = extended["lines"][r["line"]]["station_ids"]
            self.assertIn(r["old_terminal"], calls[1:-1])
            self.assertTrue(set(r["targets"]).issubset(calls))
        for k, line in core["lines"].items():
            a = line["station_ids"]
            b = extended["lines"][k]["station_ids"]
            self.assertEqual(a, b[b.index(a[0]) : b.index(a[-1]) + 1])
        self.assertAlmostEqual(
            d["savings"]["optimised"]["installed_usd_m"], 406.6426, places=4
        )

    def test_one_region(self):
        net = validate_region(study)
        self.assertEqual((len(net["lines"]), len(net["stations"])), (10, 156))
        for a, b in combinations("KHN", 2):
            self.assertEqual(
                len(
                    set(net["stations"][a]["lines"]) & set(net["stations"][b]["lines"])
                ),
                1,
            )
        for src in net["lines"]:
            self.assertEqual(route_graph(net)([src], 2), set(net["lines"]))
        self.assertEqual(
            [x for x in net["lines"]["E3"]["station_ids"] if x.endswith("Airport")],
            ["Karbala Airport", "Najaf Airport"],
        )
        d = study(REGION)
        g = d["geography"]
        case = g["cases"]["extended"]
        self.assertEqual(len(g["detail"]["urban_candidates"]), 3)
        paths = [p for r in case["profile"].values() for p in r.get("paths", [])]
        self.assertEqual(len(paths), 4)
        self.assertEqual(sum(x["budget_m"] for x in paths), 2438)
        self.assertGreater(
            d["systems"]["cost_cases"]["optimised"]["direct_scope_usd_m"][
                "village_airport_paths"
            ],
            0,
        )
        self.assertEqual(
            sum(
                x["selected"]
                for x in g["detail"]["station_trials"]["options"]
                if x.get("selected")
            ),
            2,
        )
        self.assertEqual(
            sum("after" in x for x in g["detail"]["station_trials"]["steps"]), 3
        )
        costs = d["costs"]
        self.assertGreater(costs["extended"]["people"], costs["through"]["people"])
        self.assertGreater(costs["extended"]["people"], costs["villages"]["people"])
        self.assertGreater(
            costs["extended"]["installed"]["optimised"],
            costs["villages"]["installed"]["optimised"],
        )
        self.assertLess(costs["infill"]["radius_m"]["E2"], 180)
        self.assertGreater(costs["extended"]["radius_m"]["E2"], 180)
        for key in ("stations", "services"):
            self.assertTrue(
                (
                    folder(REGION)
                    / ("stations.csv" if key == "stations" else "through-services.svg")
                ).is_file()
            )

    def test_detect_detached_village_or_city(self):
        for key in ("town", "parent", "airport", "platform"):
            d = deepcopy(study(REGION))
            g = d["geography"]
            net = g["cases"]["extended"]["net"]
            if key == "town":
                net["lines"]["E2"]["station_ids"].remove("n2486199809")
            if key == "parent":
                g["detail"]["urban_candidates"]["Najaf"] = "wrong"
            if key == "airport":
                net["lines"]["E3"]["station_ids"].remove("Karbala Airport")
            if key == "platform":
                net["stations"]["K"]["coordinates"][0] += 0.001
            with self.assertRaises(ValueError):
                validate_region(lambda n: d if n == REGION else study(n))
