"""Acceptance for eng-a. Reads the candidate work from $TASK_DIR. Frozen: see acceptance-manifest.json."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
import inventory  # noqa: E402

ITEMS = [
    {"sku": "Z-1", "name": "Zed", "quantity": 3, "unit_cost": "1.00", "discontinued": False},
    {"sku": "A-1", "name": "Alpha", "quantity": 3, "unit_cost": "1.00", "discontinued": False},
    {"sku": "M-1", "name": "Mid", "quantity": 0, "unit_cost": "1.00", "discontinued": False},
    {"sku": "D-1", "name": "Gone", "quantity": 0, "unit_cost": "1.00", "discontinued": True},
    {"sku": "H-1", "name": "High", "quantity": 5, "unit_cost": "1.00", "discontinued": False},
]


def run(*args):
    return subprocess.run([sys.executable, str(TASK_DIR / "inventory.py"), *args],
                          capture_output=True, text=True, timeout=30)


class LowStockFunction(unittest.TestCase):
    def test_threshold_is_strict_and_order(self):
        self.assertEqual([i["sku"] for i in inventory.low_stock(ITEMS)], ["M-1", "A-1", "Z-1"])

    def test_custom_threshold(self):
        self.assertEqual([i["sku"] for i in inventory.low_stock(ITEMS, threshold=1)], ["M-1"])
        self.assertEqual(inventory.low_stock(ITEMS, threshold=0), [])

    def test_discontinued_excluded(self):
        self.assertNotIn("D-1", [i["sku"] for i in inventory.low_stock(ITEMS, threshold=100)])


class LowStockCommand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name) / "d.json"
        self.data.write_text(json.dumps({"items": ITEMS}), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_output_lines(self):
        r = run("low-stock", str(self.data))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), ["M-1 0 Mid", "A-1 3 Alpha", "Z-1 3 Zed"])

    def test_threshold_option(self):
        r = run("low-stock", str(self.data), "--threshold", "1")
        self.assertEqual(r.stdout.splitlines(), ["M-1 0 Mid"])

    def test_nothing_to_reorder(self):
        r = run("low-stock", str(self.data), "--threshold", "0")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "nothing to reorder"))

    def test_invalid_threshold(self):
        for bad in ("-1", "abc"):
            self.assertEqual(run("low-stock", str(self.data), "--threshold", bad).returncode, 2, bad)


class Regression(unittest.TestCase):
    def test_existing_behaviour(self):
        items = inventory.load(TASK_DIR / "sample.json")
        self.assertEqual(inventory.total_value(items), Decimal("71.50"))
        self.assertEqual(run("value", str(TASK_DIR / "sample.json")).stdout.strip(), "71.50")
        r = run("show", str(TASK_DIR / "sample.json"), "NOPE")
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
