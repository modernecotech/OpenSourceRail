"""Read the public package as a bidder would and exercise invalid programmes."""

from collections import defaultdict
from copy import deepcopy
import csv
import json
from math import ceil, fsum
import subprocess
import unittest

from engineering.station_rail.common import identity
from . import delivery as d, raises, quote_check, stage_resources as sr
from .inputs import HERE

ROOT = HERE / "Baghdad-stages"


def read(name):
    with (ROOT / (name + ".csv")).open() as src:
        return list(csv.DictReader(src))


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = json.loads((ROOT / "delivery.json").read_text())
        cls.pack = cls.bundle["packages"]
        cls.plan = json.loads((ROOT / "reference/plan.json").read_text())
        cls.orders = cls.plan["orders"][str(raises.PEAK)][:2]
        cls.main = cls.plan["primary"]
        cls.dates = cls.bundle["calendars"]
        cls.cash = cls.bundle["cash"]

    def test_sources_and_two_disjoint_orders(self):
        signed = self.bundle.copy()
        self.assertEqual(signed.pop("review_id"), identity(signed))
        self.assertEqual(signed["guidance"], d.CONFIG)
        self.assertFalse(
            signed["accepted"]
            or signed["physical_release"]
            or signed["contractor_bids"]
        )
        self.assertEqual(signed["source_orders"], [o["assembly"] for o in self.orders])
        first, extra = self.pack
        self.assertEqual(
            (first["site_count"], first["stations"]["platforms"]), (109, 113)
        )
        self.assertEqual(
            (
                extra["site_count"],
                extra["existing_sites"],
                extra["stations"]["platforms"],
            ),
            (93, 6, 101),
        )
        self.assertEqual([p["fleet"] for p in self.pack], [129, 120])
        self.assertEqual(sum(p["cars"] for p in self.pack), self.orders[1]["cars"])
        self.assertEqual(sum(p["depots"] for p in self.pack), self.orders[1]["depots"])
        self.assertAlmostEqual(
            fsum(p["installed_m"] for p in self.pack), self.main["terms"]["installed"]
        )
        for n in ("assembly", "candidate", "evaluation"):
            incorrect = deepcopy(self.orders[0])
            incorrect["delivery"][n] = "another edition"
            with self.assertRaises(ValueError):
                d.priced_packages(incorrect, None, self.main["facilities"][0])
        incorrect = deepcopy(self.orders[0])
        incorrect["delivery"]["station_usd"]["access"] += 5000
        with self.assertRaises(ValueError):
            d.priced_packages(incorrect, None, self.main["facilities"][0])

    def test_costs_to_the_penny(self):
        detail = read("package-costs")
        for p in self.pack:
            rows = [r for r in detail if int(r["stage"]) == p["stage"]]
            self.assertEqual({r["order"] for r in rows}, {p["assembly"]})
            main = {
                r["item"]: float(r["amount_usd"]) for r in rows if r["depth"] == "0"
            }
            self.assertAlmostEqual(
                fsum(main.values()), p["financed_m"] * 1e6, delta=0.01
            )
            for name in (
                "stations_access",
                "vehicles",
                "tooling_recovery",
                "depots_control",
                "elevated_civil",
                "track_walkways",
            ):
                traced = fsum(
                    float(r["amount_usd"])
                    for r in rows
                    if r["depth"] == "1" and r["package"] == name
                )
                self.assertAlmostEqual(traced, main[name], delta=0.01)
                quoted = fsum(
                    r["allowance"] for r in quote_check.items(p) if r["scope"] == name
                )
                self.assertAlmostEqual(quoted * 1e6, main[name], delta=0.01)
            for name in {r["package"] for r in rows if r["depth"] == "2"}:
                traced = fsum(
                    float(r["amount_usd"]) for r in rows if r["package"] == name
                )
                (matched,) = [
                    r
                    for r in rows
                    if r["depth"] == "1" and r["package"] + "." + r["item"] == name
                ]
                self.assertAlmostEqual(traced, float(matched["amount_usd"]), delta=0.01)
            self.assertAlmostEqual(
                p["control_m"] + p["depot_m"], main["depots_control"] / 1e6
            )
            self.assertAlmostEqual(
                p["factory_m"] + p["recovery_m"], main["tooling_recovery"] / 1e6
            )
            self.assertGreater(p["contingency_m"], 0)
            self.assertLess(p["price_room_m"], p["full_draw_quarter_m"])
        self.assertAlmostEqual(self.pack[0]["direct_m"], 384.09465, places=4)

    def test_matched_unit_pricing(self):
        self.assertTrue(d.SOURCES["market"].endswith("#page=4"))
        for p in self.pack:
            items = quote_check.items(p)
            row = {r["id"]: r for r in items}
            self.assertEqual(len(row), len(items))
            self.assertEqual(sum(r["unit"] is not None for r in items), 29)
            self.assertEqual(
                row["crane"]["quantity"], p["quantities"]["loaded_beam_trips"]
            )
            self.assertEqual(row["crane"]["quantity"], row["haul"]["quantity"])
            self.assertEqual(row["pay"]["quantity"], p["cars"] * 1040)
            self.assertAlmostEqual(
                row["hire"]["allowance"] * 1e6 / row["hire"]["quantity"], 2950
            )
            wages = fsum(
                row[k]["allowance"] for k in ["pay", "crew", "trackPay", "depotPay"]
            )
            self.assertAlmostEqual(wages, p["resources"]["explicit_payroll_m"])
            self.assertAlmostEqual(row["trackPay"]["quantity"], p["route_km"] * 2000)
            self.assertEqual(row["recovery"]["quantity"], p["depots"])
            self.assertAlmostEqual(
                row["hire"]["allowance"] + row["launch"]["allowance"],
                p["resources"]["launcher_and_flatbed_m"],
            )

    def test_plant_hours_and_handling_holds(self):
        p = self.pack[0]
        r = p["resources"]
        self.assertEqual(r["haul_units"], 8)
        self.assertEqual(self.pack[1]["resources"]["haul_units"], 18)
        self.assertAlmostEqual(r["decks_usd"]["haul"], 4752330)
        self.assertAlmostEqual(r["decks_usd"]["erection"], 62730756)
        self.assertEqual(r["launcher_machine_days"], 1023)
        self.assertEqual(r["hours"]["frame"] + r["hours"]["finishing"], 774000)
        self.assertEqual(r["hours"]["final_test"], 30960)
        self.assertAlmostEqual(r["identified_hours"], 1932402.85891, places=4)
        self.assertAlmostEqual(
            r["including_track_factory_hours"], 2794564.4592, places=3
        )
        self.assertIsNone(r["all_in_labour_m"])
        self.assertIsNone(r["support_vehicle_m"])
        payroll = r["operating"]
        self.assertEqual(sum(v for k, v in payroll.items() if k.endswith("_fte")), 452)
        self.assertEqual(payroll["driver_posts"], 0)
        self.assertAlmostEqual(payroll["identifiable_pay_m"], 10.384682, places=5)
        self.assertAlmostEqual(payroll["annual_m"], fsum(p["annual_m"].values()))
        for order, package in zip(self.orders, self.pack, strict=True):
            self.assertTrue(all(not j["delivery_release"] for j in order["programme"]))
            self.assertFalse(package["geometry"]["accepted"])
            self.assertIsNone(package["geometry"]["installed_price"])
            self.assertGreater(
                package["geometry"]["template_m"], package["geometry"]["reservation_m"]
            )
        self.assertAlmostEqual(p["geometry"]["extra_materials_m"], 0.951303, places=6)
        (feed,) = self.orders[0]["delivery"]["feed"]
        self.assertTrue(feed["raised_cradle_review"] and feed["axle_group_review"])
        self.assertFalse(feed["release"])
        (job,) = [
            j for j in self.orders[0]["delivery"]["sections"] if j["section"] == "T03.2"
        ]
        self.assertEqual(
            (job["loaded_beam_trips"], job["added_road_trips"]), (538, 356)
        )
        self.assertEqual(job["budget_girders"] - job["loaded_beam_trips"], 2838)
        self.assertAlmostEqual(sr.method(job)[0]["supplies"], 2838 * 60)

    def test_factory_overlap_and_calendar(self):
        regular = self.dates["two closes"]
        faster = self.dates["earlier resized loans"]
        self.assertEqual([c["end"] for c in regular], [72, 96])
        self.assertEqual([c["end"] for c in faster], [60, 84])
        self.assertEqual([c["opening_quarter"] for c in faster], [21, 29])
        self.assertEqual([c["stations"]["teams"] for c in regular], [19, 15])
        self.assertEqual([c["stations"]["teams"] for c in faster], [29, 17])
        self.assertEqual([c["gangs"] for c in faster], [3, 4])
        self.assertTrue(0 < faster[1]["track_margin"] < 0.4)
        self.assertEqual(faster[1]["margin"], 0)
        self.assertEqual(self.pack[1]["manufacture"]["reuse_bays"], 1)
        self.assertLess(
            self.pack[1]["manufacture"]["incremental_capacity"], self.pack[1]["cars"]
        )
        for case, rows in self.dates.items():
            idle = defaultdict(float)
            self.assertGreaterEqual(rows[1]["series_start"], rows[0]["series_end"])
            for i, (p, cal) in enumerate(zip(self.pack, rows, strict=True)):
                self.assertEqual(cal["duration"], cal["end"] - cal["start"])
                self.assertEqual(
                    cal["end"], self.cash[case]["orders"][i]["opening"] * 3
                )
                self.assertGreater(cal["no_lead_lower_bound"], (48, 60)[i])
                self.assertFalse(cal["construction_release"])
                self.assertTrue(cal["calendar_fits"])
                self.assertGreaterEqual(cal["trial_start"], cal["ready"])
                self.assertEqual(cal["end"] - cal["trial_start"], 6)
                for j in cal["jobs"]:
                    crew = j["mode"][:4], j["crew"]
                    self.assertGreaterEqual(j["start"], max(idle[crew], cal["site"]))
                    idle[crew] = j["end"]
                for t in cal["tracks"]:
                    self.assertAlmostEqual(
                        t["lots"][-1]["release"],
                        max(j["end"] for j in cal["jobs"] if j["line"] == t["line"]),
                    )
                    self.assertEqual(
                        sum(lot["shifts"] for lot in t["lots"]), t["shifts"]
                    )
                    self.assertTrue(
                        all(lot["release"] <= lot["start"] for lot in t["lots"])
                    )
                waves = cal["stations"]["waves"]
                self.assertEqual(
                    sum(w["panels"] for w in waves),
                    p["stations"]["panels_before_opening_trim"],
                )
                self.assertEqual(
                    sum(w["platforms"] for w in waves), p["stations"]["platforms"]
                )
                self.assertTrue(
                    all(w["begin"] < w["panels_due"] < w["finish"] for w in waves)
                )
        with self.assertRaises(ValueError):
            d.calendar(self.orders, self.pack[::-1], self.main)
        bad = d.calendar(
            self.orders, self.pack, self.main, dict(d.TIMING, tie_in_months=28)
        )
        self.assertFalse(any(c["calendar_fits"] for c in bad))
        with self.assertRaises(ValueError):
            d.station_batches(self.pack[0], 20, d.TIMING)

    def test_latest_test_lanes_and_rolling_handover(self):
        for i, p in enumerate(self.pack):
            m = p["manufacture"]
            q = m["routing"]
            self.assertLessEqual(q["last_bay_day"], m["days"])
            self.assertGreater(q["last_end_check"], m["days"])
            self.assertGreater(q["last_set_day"], q["last_end_check"])
            self.assertEqual(m["extra_days"], 4)
            self.assertEqual(m["repeated_setup_h"], (0, 102)[i])
            self.assertEqual(m["extra_hire_usd"], (0, 1200)[i])
            c = self.dates["earlier resized loans"][i]
            self.assertEqual(c["prototype_gate"] - c["starter_depot"], 2)
            self.assertGreaterEqual(c["series_start"], c["prototype_gate"])
            self.assertGreater(c["series_end"], c["assembly_window_end"])
            self.assertLess(c["single_possession_margin"], 0)
            self.assertGreater(c["equal_lot_shifts"], c["shifts"])
            self.assertEqual(c["equal_lot_shifts"], (1030, 920)[i])
            for t in c["tracks"]:
                self.assertEqual(len(t["lots"]), 10)
                for lot in t["lots"]:
                    self.assertEqual(ceil(lot["track_m"] / 300), lot["shifts"])
        bad = d.calendar(
            self.orders,
            self.pack,
            self.main,
            dict(d.TIMING, prototype_checks_months=21),
        )
        self.assertFalse(bad[0]["calendar_fits"])

    def test_invoice_curve_and_dated_economic_effects(self):
        for weights in (
            "ring_export_draw",
            "export_draw",
            "local_draw",
            "ring_local_draw",
        ):
            src = raises.M[weights]
            self.assertEqual(
                raises.invoice_curve(src, len(src) * 4),
                [w / 4 for w in src for _ in range(4)],
            )
            for n in (4, 12, 20, 24, 28, 36):
                curve = raises.invoice_curve(src, n)
                for t in range(1, n + 1):
                    stop, fraction = divmod(t * len(src), n)
                    target = fsum(src[:stop]) + (
                        src[stop] * fraction / n if fraction else 0
                    )
                    self.assertAlmostEqual(fsum(curve[:t]), target)
        for w, n in (([], 4), ([0.9], 8), ([1], 3), ([1.1, -0.1], 4), ([1], 4.0)):
            with self.assertRaises(ValueError):
                raises.invoice_curve(w, n)
        ledger = defaultdict(list)
        for r in read("reference/quarterly"):
            ledger[r["case"]].append(r)
        self.assertEqual(len(ledger), 37)
        fast = ledger["earlier resized loans"]
        for k, opening in (("two closes", 25), ("earlier resized loans", 21)):
            flow = ledger[k]
            self.assertEqual(len(flow), 140)
            self.assertEqual(
                min(int(c["q"]) for c in flow if float(c["trips_m"]) > 0), opening
            )
            self.assertAlmostEqual(
                float(flow[opening - 1]["receipts"]),
                2 * float(flow[opening - 1]["trips_m"]),
            )
            use = fsum(float(c["uses"]) for c in flow)
            self.assertAlmostEqual(
                use, fsum(o["total"] for o in self.cash[k]["orders"])
            )
            self.assertAlmostEqual(
                fsum(float(c["works"]) for c in flow),
                fsum(p["installed_m"] for p in self.pack),
            )
            self.assertAlmostEqual(float(flow[-1]["bank_out"]), 0, places=6)
            self.assertAlmostEqual(float(flow[-1]["buyer_out"]), 0, places=6)
        self.assertAlmostEqual(float(fast[0]["equity"]), 206.673451, places=5)
        self.assertAlmostEqual(float(fast[4]["equity"]), 446.683886, places=5)
        self.assertGreater(
            float(fast[3]["work_after_deposit"]),
            2 * float(fast[0]["work_after_deposit"]),
        )
        self.assertLess(self.cash["earlier fixed loans"]["cover"], 1.30)
        self.assertAlmostEqual(self.cash["earlier resized loans"]["cover"], 1.30)
        self.assertGreater(
            self.cash["earlier resized loans"]["final_renewal_m"],
            self.cash["two closes"]["final_renewal_m"],
        )

    def test_permit_check_and_book(self):
        p = self.pack[0]
        measure = p["market"]
        table = 9454000000 / 23158
        hall = (table - 250000) * 50400 / 1510
        depot = (400000 - 300000) * 12480 / 1510
        self.assertAlmostEqual(
            measure["building_allowance_change_m"],
            (hall * 1.093 + depot * 1.073) * 1.12 / 1e6,
        )
        self.assertGreater(measure["remaining_room_m"], 0)
        self.assertAlmostEqual(p["four_scope_increase"], 0.048317685, places=7)
        self.assertAlmostEqual(
            p["packages"]["trains"]["remaining_per_unit_usd"], 142882.43, places=2
        )
        self.assertIn(self.bundle["review_id"], (ROOT / "Quote-check.html").read_text())

        # The original component comparison is retained in the engineering note.
        note = (ROOT / "DELIVERY.md").read_text()
        for key in (
            "SWOT",
            "$22.56m",
            "$206.67m",
            "1,023",
            "(PRODUCTION.md)",
            "(Quote-check.html)",
        ):
            self.assertIn(key, note)
        guide = (ROOT / "README.md").read_text()
        for item in ("DELIVERY.md", "PRODUCTION.md", "reference/README.md"):
            self.assertTrue((ROOT / item).is_file())
            self.assertIn(f"({item})", guide)

    def test_delivery_evidence(self):
        from .report import directory
        from .survey import NAMES

        _, _, start, end = next(
            r for r in directory(NAMES) if r[0] == "Delivery evidence"
        )
        book = HERE / "Iraqi-Railway-Company" / "Investment-plan.pdf"
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", str(start), "-l", str(end), str(book), "-"]
        ).decode()
        pages = [" ".join(p.split()) for p in text.removesuffix("\f").split("\f")]
        self.assertEqual(len(pages), end - start + 1)
        for n, page in enumerate(pages, start):
            self.assertTrue(page.endswith(f" {n:03}"), n)
        self.assertIn("What goes into a prestressed girder?", pages[0])
        self.assertIn("Heavier batteries and longer stops", pages[-1])
        body = " ".join(pages)
        order = json.loads((ROOT / "plan.json").read_text())["orders"]["300"][0]
        for phrase in (
            "Take boreholes",
            f"{order['sites']} station sites",
            f"{order['fleet']} trains",
            f"{order['depots']} depots",
            "How trains would reach the depots",
            "Release neither ring without T03",
            "Releasing the civil works",
            "Can the factory deliver on time?",
            "Who delivers and installs each item?",
            "Solar generation and the grid",
        ):
            self.assertIn(phrase, body)
        access = order["programme_bid"]["depot_access"]
        for site in access["sites"]:
            self.assertIn(f"km {site['turnout_km']:.2f}", body)
        self.assertIn(f"{access['empty_km_year']:,.0f} train-km a year", body)
