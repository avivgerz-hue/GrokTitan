import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import billing  # noqa: E402


class BillingTests(unittest.TestCase):
    def test_first_tier(self):
        self.assertEqual(billing.invoice_total(50), "10.00")

    def test_zero_usage_pays_base_fee(self):
        self.assertEqual(billing.invoice_total(0), "5.00")

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            billing.usage_charge(-1)

    def test_tier_boundaries_from_pricing_page(self):
        # Expected values computed by hand from the published tiers.
        for units, expected in [(100, "15.00"), (101, "15.08"), (250, "27.00"),
                                (1000, "87.00"), (1001, "87.05")]:
            self.assertEqual(billing.invoice_total(units), expected, units)


if __name__ == "__main__":
    unittest.main()
