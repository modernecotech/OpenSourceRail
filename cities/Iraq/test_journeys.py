"""Regression tests for the concession walk, transfer and peak time evidence."""

from copy import deepcopy
import gzip
import json
from math import fsum
from pathlib import Path
import unittest

from . import journeys as j

HERE = Path(__file__).resolve().parent
BASE = HERE / "Baghdad-stages"


class Journeys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = json.loads(
            gzip.decompress(
                (HERE.parent / "Baghdad/concession/study.json.gz").read_bytes()
            )
        )
        plan = json.loads((BASE / "plan.json").read_bytes())
        cls.orders = plan["orders"]["300"]
        cls.report = plan["founding"]["journeys"]
        cls.snap = j.load()
        packet = json.loads((BASE / "walks.json").read_bytes())
        if packet.pop("survey_id") != j._id(packet):
            raise ValueError("Walk manifest")
        by_route = {tuple(r["codes"]): r for r in packet["stages"]}
        cls.reviews = {j.NETWORKS[k]: by_route[v] for k, v in j.CASES.items()}
        cls.out = j.assess(cls.study, cls.orders, cls.snap, reviews=cls.reviews)
        cls.net = cls.study["geography"]["cases"]["extended"]["net"]
        cls.clocks = j._timings(cls.study, cls.orders, cls.net)

    def test_publication_uses_the_same_station_paths(self):
        self.assertEqual(
            self.out["evaluation_id"], self.report["peak"]["evaluation_id"]
        )
        self.assertFalse(self.report["road_observed"])
        self.assertEqual(
            self.out["examples"]["medical_city"],
            self.report["peak"]["examples"]["medical_city"],
        )
        self.assertGreater(
            self.report["slower"]["trips_min"]["medical_city"],
            self.out["examples"]["medical_city"]["minutes"],
        )

    def test_route_scopes_and_walk_union(self):
        for key, km, sites, shared, places in (
            ("two", 125.195005, 87, 2, 1585),
            ("three", 152.898017, 109, 4, 2427),
            ("phase1", 261.987272, 171, 5, 2649),
            ("full", 455.930921, 291, 22, 4554),
        ):
            case = self.out["cases"][key]
            self.assertAlmostEqual(case["km"], km, places=6)
            self.assertEqual(
                (case["sites"], case["transfers"], case["places"]),
                (sites, shared, places),
            )
            self.assertEqual(case["by_use"], self.reviews[case["network"]]["by_use"])
        self.assertEqual(
            self.out["cases"]["three"]["to_phase1"],
            dict(both=1903, case_only=524, phase1_only=746, net_to_phase1=222),
        )
        self.assertEqual(len(self.snap["destinations"]), 7860)
        self.assertEqual(
            sum(len(paths) for _, paths in self.snap["destinations"].values()), 6779
        )

    def test_hospital_interchange(self):
        r = self.out["examples"]["medical_city"]
        self.assertEqual(r["transfers"], ["X-T03-M09-f395a6bf0c"])
        a, b = r["legs"]
        self.assertEqual(
            (a["board"], a["toward"], a["intermediate_stops"]),
            ("n4381386254", "n288766864", 9),
        )
        self.assertEqual(b["stops"], [a["alight"], "M09-R14", "M09-A19500"])
        self.assertEqual((a["direction"], b["direction"]), ("increasing", "clockwise"))
        self.assertEqual(r["destination"]["id"], "n997416381")
        self.assertEqual(r["origin"]["street_m"], 0.0)
        self.assertAlmostEqual(a["running_s"], 1209.138944)
        self.assertAlmostEqual(b["running_s"], 234.992469)
        # No dwell at boarding, the interchange or arrival. No second penalty for changing.
        self.assertEqual((a["dwell_s"], b["dwell_s"]), (9 * 42, 40))
        self.assertEqual(r["seconds"]["waiting_s"], 2 * 150)
        self.assertEqual(r["seconds"]["transfer_walk_s"], 120)
        expected = (
            (22.27617672258 + 138.54543230808) / 1.2
            + 60
            + 150
            + 1209.138944
            + 378
            + 120
            + 150
            + 234.992469
            + 40
            + 60
        )
        self.assertAlmostEqual(r["total_s"], expected)
        self.assertEqual(set(r["rail_seconds_by_case"].values()), {r["total_s"]})
        self.assertAlmostEqual(
            self.out["examples"]["medicine"]["minutes"], 42.67923794091884
        )

    def test_airport_terminal_and_new_T02_access(self):
        airport = self.out["examples"]["airport"]
        theatre = self.out["examples"]["theatre"]
        self.assertEqual(airport["transfers"], ["X-T01-M09-6ac223e357"])
        self.assertEqual(airport["legs"][-1]["direction"], "decreasing")
        self.assertEqual(airport["legs"][-1]["dwell_s"], 5 * 40)
        self.assertEqual(airport["destination"]["station"], "Airport-00")
        self.assertEqual(airport["destination"]["id"], "w28647537")
        self.assertAlmostEqual(airport["destination"]["total_m"], 169.3248233723)
        self.assertAlmostEqual(airport["minutes"], 51.6612272862)
        self.assertEqual(theatre["transfers"], [])
        self.assertEqual(theatre["seconds"]["waiting_s"], 150)
        self.assertEqual(theatre["seconds"]["transfer_walk_s"], 0)
        self.assertEqual(theatre["destination"]["station"], "T02-A11250")
        self.assertAlmostEqual(theatre["minutes"], 33.53567152085683)
        for obj in (airport, theatre):
            self.assertEqual(
                [obj["rail_seconds_by_case"][k] for k in ("two", "three")], [None, None]
            )
            self.assertAlmostEqual(fsum(obj["seconds"].values()), obj["total_s"])

    def test_ring_seam_reverse_and_terminal(self):
        ring = self.net["lines"]["M09"]
        runs, dwell = self.clocks["M09"]
        first, last = ring["station_ids"][0], ring["station_ids"][-1]
        direct = next(
            r
            for r in j._rides("M09", ring, self.clocks["M09"], first)
            if r["stops"] == [first, last]
        )
        self.assertEqual(direct["running_s"], runs[-1])
        self.assertEqual(direct["dwell_s"], 0)
        self.assertAlmostEqual(
            direct["km"], ring["one_way_km"] - ring["station_chainage_km"][last]
        )
        via = next(
            r
            for r in j._rides("M09", ring, self.clocks["M09"], last)
            if r["stops"] == [last, first, ring["station_ids"][1]]
        )
        self.assertEqual(via["running_s"], runs[-1] + runs[0])
        self.assertEqual(via["dwell_s"], dwell)
        trunk = self.net["lines"]["T03"]
        legs = list(
            j._rides("T03", trunk, self.clocks["T03"], trunk["station_ids"][-1])
        )
        self.assertEqual(len(legs), 42)
        self.assertEqual(legs[0]["running_s"], self.clocks["T03"][0][-1])
        self.assertEqual(legs[-1]["dwell_s"], 41 * 42)
        self.assertNotIn(legs[0]["board"], {q["alight"] for q in legs})
        self.assertEqual(self.clocks["M15"][1], 40)
        self.assertEqual(
            self.study["systems"]["service"]["rolling_stock_lines"]["M15"]["dwell_s"],
            42,
        )

    def test_time_unions_and_non_nested_choices(self):
        expected = {
            "two": ((7, 166, 499), (121, 733, 1466), (135, 492, 1179)),
            "three": ((7, 166, 646), (121, 752, 1971), (135, 492, 1413)),
            "phase1": ((7, 166, 553), (121, 850, 2077), (140, 719, 1693)),
            "full": ((7, 212, 866), (121, 959, 3064), (140, 820, 2988)),
        }
        for name, triples in expected.items():
            for who, ids in zip(
                ("abu_ghraib", "al_adil", "al_kadhimiya"), triples, strict=True
            ):
                row = self.out["cases"][name]["origins"][who]
                for cut, count in zip(("30", "45", "60"), ids, strict=True):
                    self.assertEqual(row["within"][cut], count)
                    self.assertEqual(sum(row["by_use"][cut].values()), count)
                    self.assertEqual(
                        row["walk_within"][cut] + row["additional_with_rail"][cut],
                        count,
                    )
                    self.assertLessEqual(row["rail_within"][cut], count)
        abu = self.out["cases"]["three"]["origins"]["abu_ghraib"]
        self.assertEqual(
            abu["to_phase1"]["60"],
            dict(both=509, case_only=137, phase1_only=44, net_to_phase1=-93),
        )

    def test_use_best_time_not_nearest_platform(self):
        # Different feature types retain distinct identities even for the same number.
        data = dict(
            destinations={
                "w5": ["health", {"far": 400, "near": 10}],
                "n5": ["health", {"far": 400}],
            }
        )
        trips = j._trips(
            data,
            {"near": (1200, ("late",)), "far": (200, ("early",))},
            {"station_access_s": 60, "walk_m_s": 1.0},
        )
        self.assertEqual(trips, {"w5": (660, ("early",)), "n5": (660, ("early",))})

    def test_reject_mixing_sources(self):
        with self.assertRaisesRegex(ValueError, "snapshot identity"):
            j._binding(self.study, dict(self.snap, vertices=-1))
        with self.assertRaisesRegex(ValueError, "Unverified Baghdad study"):
            j._binding(dict(self.study, study_id="stale"), self.snap)
        with self.assertRaisesRegex(ValueError, "order or headway"):
            j._timings(self.study, list(reversed(self.orders)), self.net)
        bad = deepcopy(self.orders)
        bad[0]["delivery"]["supply"]["lines"]["T03"]["dwell_s"] += 1
        with self.assertRaisesRegex(ValueError, "running and dwell"):
            j._timings(self.study, bad, self.net)
        wrong = dict(self.reviews, TwoLines=dict(self.reviews["TwoLines"], places=1586))
        with self.assertRaisesRegex(ValueError, "Street review differs"):
            j.assess(self.study, self.orders, self.snap, reviews=wrong)

    def test_reject_corrupted_distance_and_false_transfer(self):
        bad = deepcopy(self.snap)
        bad["destinations"]["n997416381"][1]["M09-A19500"] = -1
        bad["snapshot_id"] = j._id(j._without(bad, "snapshot_id"))
        with self.assertRaisesRegex(ValueError, "Invalid station walk"):
            j._binding(self.study, bad)
        # A forged descriptor with two different station IDs cannot create a change.
        fake = deepcopy(self.study)
        record = fake["geography"]["cases"]["extended"]["net"]["transfers"][0]
        record["station_ids"].append("Airport-00")
        fake["study_id"] = j._id(j._without(fake, "study_id"))
        snap = dict(
            self.snap, basis=dict(self.snap["basis"], study_id=fake["study_id"])
        )
        snap["snapshot_id"] = j._id(j._without(snap, "snapshot_id"))
        with self.assertRaisesRegex(ValueError, "shared physical stations"):
            j._binding(fake, snap)

    def test_change_trial_applies_once(self):
        later = j.assess(
            self.study,
            self.orders,
            self.snap,
            reviews=self.reviews,
            transfer_walk_s=360,
        )
        for k, r in self.out["examples"].items():
            self.assertAlmostEqual(
                later["examples"][k]["total_s"] - r["total_s"],
                240 * len(r["transfers"]),
            )
        self.assertNotEqual(later["evaluation_id"], self.out["evaluation_id"])
        with self.assertRaisesRegex(ValueError, "outside snapshot"):
            j.assess(
                self.study, self.orders, self.snap, reviews=self.reviews, walk_m_s=2.01
            )
        with self.assertRaisesRegex(ValueError, "outside snapshot"):
            j.assess(
                self.study,
                self.orders,
                self.snap,
                reviews=self.reviews,
                transfer_walk_s=float("nan"),
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
