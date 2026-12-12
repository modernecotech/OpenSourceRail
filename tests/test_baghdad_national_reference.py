import json
import unittest
from pathlib import Path

from cities.Baghdad.national_reference import reference

NETWORK = Path(__file__).resolve().parents[1] / "cities/Baghdad/metropolitan-network.json"


class NationalReference(unittest.TestCase):
    def test_full_costed_case(self):
        result = reference(NETWORK.read_bytes())
        self.assertEqual(result["services"], ["M09", "M15", "M16", "T01", "T02", "T03", "T04", "U01"])
        self.assertEqual(result["unique_stations"], 256)
        self.assertAlmostEqual(result["route_km"], 350.254448)
        self.assertAlmostEqual(result["installed_planning_usd_m"], 17532.28493529193)
        self.assertAlmostEqual(result["annual_grid_gwh"], 978.2819567920683)

    def test_reject_mixed_costs_and_energy(self):
        for key in ("identity", "service", "power"):
            case = json.loads(NETWORK.read_bytes())
            if key == "identity":
                case["cost"]["candidate_id"] = "another-network"
            elif key == "service":
                case["cost"]["service"]["rolling_stock_lines"].pop("U01")
            else:
                case["cost"]["power"]["annual_grid_gwh"] *= 2
            with self.subTest(key=key), self.assertRaises(ValueError):
                reference(json.dumps(case).encode())

    def test_lifecycle_preserves_simultaneous_renewals(self):
        result = reference(NETWORK.read_bytes())
        self.assertAlmostEqual(result["annual_operations_usd_m"], 486.17537906156394)
        events = result["renewals_by_operating_year"]
        self.assertEqual(min(row["year"] for row in events), 15)
        self.assertAlmostEqual(sum(r["usd_m"] for r in events if r["year"] == 15), 766.7735870661111)
        for field in ("renewals", "annual_operations_usd_m"):
            case = json.loads(NETWORK.read_bytes())
            items = case["cost"]["cost_cases"]["base"][field]
            if field == "renewals":
                items.pop(0)
            else:
                items.popitem()
            with self.subTest(field=field), self.assertRaises(ValueError):
                reference(json.dumps(case).encode())
