"""Reconcile the engineering comparison and the priced commercial order separately."""

import json
from math import fsum
from pathlib import Path
import unittest

from . import installation, factory


class Components(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = Path(__file__).resolve().parent / "Baghdad-stages"
        cls.review = json.loads((folder / "delivery.json").read_bytes())
        cls.order = json.loads((folder / "plan.json").read_bytes())["orders"]["300"][0]

    def test_measured_girder_support_and_foundation_scope(self):
        p = self.review["packages"][0]["verification"]
        beam = p["beam"]
        self.assertEqual(beam["count"], 19506)
        steel = beam["main_t"] + beam["links_t"]
        self.assertAlmostEqual(beam["bar_t"], steel)
        self.assertAlmostEqual(
            beam["material_usd"]["strand"], beam["strand_t"] * beam["strand_usd_t"]
        )
        self.assertAlmostEqual(
            beam["subtotal_usd"],
            fsum(beam["material_usd"].values())
            + beam["fabrication_usd"]
            + beam["fixed_post_usd"]
            + beam["variable_post_usd"],
        )
        self.assertAlmostEqual(beam["mean_usd"], beam["subtotal_usd"] / beam["count"])
        self.assertIsNone(beam["qualified_mix"])
        self.assertIsNone(beam["installed_anchor_count"])
        pier = p["pier"]
        self.assertEqual(pier["count"], 9762)
        self.assertAlmostEqual(
            pier["subtotal_usd"],
            pier["material_usd"] + pier["count"] * pier["field_usd_each"],
        )
        a, b = pier["route_trials"][:2]
        self.assertLess(b["kpa"], a["kpa"])
        self.assertGreater(b["concrete_m3"], a["concrete_m3"])
        self.assertGreater(b["material_change_usd"], 0)
        self.assertIsNone(b["installed_change_usd"])
        self.assertFalse(pier["foundation_accepted"])
        piles = p["shafts"]
        self.assertAlmostEqual(
            piles["metres"],
            (piles["route_shafts"] + piles["platform_shafts"]) * piles["length_m"],
        )
        self.assertFalse(piles["pile_group_design"])
        self.assertTrue(p["arithmetic_reconciled"])
        self.assertFalse(p["installed_price_confirmed"])

    def test_real_order_preserves_component_rates_and_changes_quantities(self):
        comparison = self.review["packages"][0]
        detail = self.order["delivery"]
        v = detail["vehicle"]
        actual = v["prices"][factory.BASIS]["parts_usd"]["vehicles"]
        h = comparison["verification"]["equipment"]
        self.assertEqual((comparison["cars"], v["cars"]), (1284, 1344))
        self.assertEqual(self.order["sites"], 171)
        self.assertEqual(detail["stations"]["accessible_lifts"], 342)
        self.assertEqual(detail["stations"]["staircases"], 342)
        self.assertEqual(h["seat_target"], comparison["cars"] * 20)
        self.assertEqual(h["wheelchair_target"], comparison["cars"] * 2)
        self.assertIsNone(h["glazing_m2"])
        self.assertIsNone(h["confirmed_seats_each"])
        self.assertAlmostEqual(actual["enclosure_interior"], 29000 * v["cars"])
        self.assertFalse(h["escalators_in_budget"])
        self.assertIsNone(h["escalator_offer_usd"])
        self.assertIsNone(h["station_backup_kwh"])
        self.assertGreater(
            detail["supply"]["stationary_mwh"], h["stationary_kwh"] / 1000
        )
        for part, n in (
            ("Removable powered bogie", 2),
            ("Door opening and controller", 8),
            ("Roof HVAC module", 2),
            ("Wheelset", 4),
        ):
            self.assertEqual(v["components"][part], n * v["cars"])
        self.assertAlmostEqual(actual["hvac"], v["cars"] * h["hvac_usd_car"])
        self.assertAlmostEqual(
            actual["traction_pack"] + actual["thermal_and_fire"],
            v["cars"] * h["traction_protected_usd_car"],
        )
        self.assertGreater(actual["spares"], 0)
        self.assertAlmostEqual(
            fsum(actual.values()) / 1e6,
            self.order["rates"][factory.BASIS]["build"]["vehicles"],
        )
        self.assertGreater(
            self.order["rates"][factory.BASIS]["build"][installation.BILL], 0
        )

    def test_allowance_does_not_release_the_design(self):
        info = self.review["packages"][0]["verification"]
        hot = max(info["cooling"]["summer"], key=lambda x: x["ambient_c"])
        self.assertEqual(hot["ambient_c"], 48)
        self.assertGreater(hot["required_kw"], hot["trial_kw"])
        self.assertAlmostEqual(hot["margin_kw"], hot["trial_kw"] - hot["required_kw"])
        self.assertFalse(info["equipment"]["cooling_duty_verified"])
        self.assertFalse(info["cooling"]["equipment_selected"])
        self.assertFalse(self.review["physical_release"])
