import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inventory  # noqa: E402

SAMPLE = Path(__file__).resolve().parents[1] / "sample.json"


class InventoryTests(unittest.TestCase):
    def test_total_value(self):
        self.assertEqual(inventory.total_value(inventory.load(SAMPLE)), Decimal("71.50"))

    def test_find(self):
        self.assertEqual(inventory.find(inventory.load(SAMPLE), "B-200")["name"], "Fountain pen")


if __name__ == "__main__":
    unittest.main()
