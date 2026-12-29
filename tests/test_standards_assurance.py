"""Regression tests for standards evidence and change impact."""

from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from engineering.assurance.standards import REGISTER, change_impact, compile_register

REVIEW_DATE = date(2026, 11, 24)
CONFIG = """schema = 1
reviewed = 2026-11-24
review_due = 2027-02-24
[standards]
example = "https://www.iso.org/standard/9001"
[[control]]
id = "QMS"
subject = "Quality"
standards = ["example"]
scope = "Workshop sample"
risk = "Wrong revision"
objective = "Trace each part"
match = "The sample shows one record"
evidence = ["evidence.txt"]
maturity = "sample"
owner = "Manufacturer"
gap = "Inspect the fitted article"
"""


class StandardsAssuranceTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.register = self.root / REGISTER
        self.register.parent.mkdir(parents=True)
        self.register.write_text(CONFIG)
        self.evidence = self.root / "evidence.txt"
        self.evidence.write_text("original evidence")

    def compile(self):
        return compile_register(self.root, today=REVIEW_DATE)

    def test_evidence_changes_reopen_mapped_control(self):
        old = self.compile()
        self.assertEqual(change_impact(old, self.compile()), {})
        self.evidence.write_text("revised evidence")
        current = self.compile()
        self.assertEqual(change_impact(old, current)["QMS"]["changed_evidence"], ["evidence.txt"])
        self.assertEqual(current["controls"]["QMS"]["acceptance"], "open")
        self.assertEqual(current["controls"]["QMS"]["deployment_applicability"], "open")

    def test_publisher_changes_require_review(self):
        old = self.compile()
        self.register.write_text(CONFIG.replace("/9001", "/79427"))
        self.assertEqual(change_impact(old, self.compile())["QMS"]["changed_publishers"], ["example"])

    def test_missing_and_uncontained_evidence_are_rejected(self):
        self.evidence.unlink()
        with self.assertRaisesRegex(ValueError, "Missing evidence file"):
            self.compile()
        self.register.write_text(CONFIG.replace("evidence.txt", "../evidence.txt"))
        with self.assertRaisesRegex(ValueError, "must stay in the checkout"):
            self.compile()

    def test_expired_review_and_unknown_standard_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Review the publisher records"):
            compile_register(self.root, today=date(2027, 2, 25))
        self.register.write_text(CONFIG.replace('["example"]', '["unregistered"]'))
        with self.assertRaisesRegex(ValueError, "registered standards"):
            self.compile()


class StationEvidenceTests(unittest.TestCase):
    """Catch a change to a procedure embedded in an issued drawing set."""

    def test_station_procedure_agrees_with_all_airport_packages(self):
        root = Path(__file__).resolve().parents[1]
        city = root / "cities/Baghdad"
        controls = city / "engineering/controls"
        original = (controls / "STATION-BENCH.md").read_bytes()
        # The two portable drawing packs qualify the local link to the
        # brake handover procedure. Every other byte must still agree.
        portable = original.replace(
            b"(README.md#",
            b"(https://github.com/modernecotech/OpenSourceRail/blob/main/"
            b"cities/Baghdad/engineering/controls/README.md#",
        )
        prototype = city / "engineering/prototype"
        for path, member, expected in (
            (city / "airport-dossier.zip", "sources/engineering/controls/STATION-BENCH.md", original),
            (prototype / "airport-prototype.zip", "station-bench.md", portable),
            (prototype / "airport-enquiries.zip", "drawings/station-bench.md", portable),
        ):
            with self.subTest(package=path.name), ZipFile(path) as package:
                self.assertEqual(package.namelist().count(member), 1)
                self.assertEqual(package.read(member), expected)

        # The additional test is live guidance supplied with the workshop.
        supplement = controls / "BRAKE-RELEASE.md"
        with ZipFile(root / "docs/operator-review/OpenSourceRail-Operator-Kit.zip") as kit:
            guide = kit.read(supplement.relative_to(root).as_posix()).decode()
        for line in supplement.read_text().splitlines():
            if line.startswith("|"):
                self.assertIn(line, guide)
        self.assertIn("second release", guide)
