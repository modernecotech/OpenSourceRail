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

    def test_national_reader_matches_costed_service_and_first_renewal(self):
        result = reference(NETWORK.read_bytes())
        reader = NETWORK.with_name("README.md").read_text(encoding="utf-8")
        section = reader.split("## How Baghdad enters the national accounts", 1)[1].split("\n## ", 1)[0]
        events = result["renewals_by_operating_year"]
        first = min(row["year"] for row in events)
        renewal = sum(row["usd_m"] for row in events if row["year"] == first)
        # The twelve-year build starts in 2027. Operations begin in 2039.
        for value in (
            f"{result['unique_stations']} distinct station sites",
            f"{result['annual_train_km'] / 1e6:.2f} million train-km",
            f"{result['annual_grid_gwh']:.2f} GWh",
            f"US${result['annual_operations_usd_m']:.2f}m",
            f"| {2038 + first} |",
            f"operating year {first}",
            f"US${renewal:.2f}m",
        ):
            with self.subTest(value=value):
                self.assertIn(value, section)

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
