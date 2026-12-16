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


if __name__ == "__main__":
    unittest.main()
