"""Acceptance for eng-b. Expected values derived by hand from the pricing in task.md."""
import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
import billing  # noqa: E402

# units -> invoice with the $5.00 base fee
CASES = {
    0: "5.00", 1: "5.10", 99: "14.90", 100: "15.00", 101: "15.08", 102: "15.16",
    250: "27.00", 999: "86.92", 1000: "87.00", 1001: "87.05", 1500: "112.00",
    12345: "654.25",
}


class ReportedBugs(unittest.TestCase):
    def test_complaint_1000_units(self):
        self.assertEqual(billing.invoice_total(1000), "87.00")

    def test_complaint_250_units(self):
        self.assertEqual(billing.invoice_total(250), "27.00")


class TierContract(unittest.TestCase):
    def test_all_boundaries(self):
        for units, expected in CASES.items():
            with self.subTest(units=units):
                self.assertEqual(billing.invoice_total(units), expected)

    def test_usage_charge_is_exact(self):
        self.assertEqual(Decimal(str(billing.usage_charge(1000))), Decimal("82.00"))
        self.assertEqual(Decimal(str(billing.usage_charge(101))), Decimal("10.08"))

    def test_return_type_and_format(self):
        out = billing.invoice_total(7)
        self.assertIsInstance(out, str)
        self.assertRegex(out, r"^\d+\.\d{2}$")

    def test_custom_base_fee(self):
        self.assertEqual(billing.invoice_total(100, base_fee=0), "10.00")


class Regression(unittest.TestCase):
    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            billing.usage_charge(-1)

    def test_first_tier_unchanged(self):
        self.assertEqual(billing.invoice_total(50), "10.00")


class RegressionTestAdded(unittest.TestCase):
    def test_project_tests_cover_a_tier_boundary(self):
        text = "\n".join(p.read_text(encoding="utf-8")
                         for p in (TASK_DIR / "tests").glob("test_*.py"))
        self.assertTrue(any(str(n) in text for n in (100, 101, 1000, 1001, 250)),
                        "no project test exercises a tier boundary or a reported amount")


if __name__ == "__main__":
    unittest.main()
