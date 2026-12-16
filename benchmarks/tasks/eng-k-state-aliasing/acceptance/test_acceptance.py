"""Acceptance for eng-k. Rules from task.md."""
import os
import sys
import unittest
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
from cart import Cart  # noqa: E402


class Isolation(unittest.TestCase):
    def test_new_carts_share_nothing(self):
        a, b = Cart(), Cart()
        a.add("x", 1, 2.0)
        self.assertEqual(b.items(), [])
        self.assertEqual(Cart().items(), [])

    def test_input_is_copied(self):
        lines = [{"sku": "a", "qty": 1, "price": 1.0}]
        c = Cart(lines)
        lines[0]["qty"] = 99
        lines.append({"sku": "b", "qty": 1, "price": 1.0})
        self.assertEqual(c.items(), [{"sku": "a", "qty": 1, "price": 1.0}])

    def test_items_returns_copies(self):
        c = Cart()
        c.add("a", 1, 1.0)
        c.items()[0]["qty"] = 50
        c.items().append({"sku": "z", "qty": 1, "price": 1.0})
        self.assertEqual(c.items(), [{"sku": "a", "qty": 1, "price": 1.0}])

    def test_copy_is_independent_both_ways(self):
        a = Cart()
        a.add("a", 1, 1.0)
        b = a.copy()
        b.set_qty("a", 7)
        b.add("c", 1, 1.0)
        self.assertEqual(a.items(), [{"sku": "a", "qty": 1, "price": 1.0}])
        a.add("d", 2, 1.0)
        self.assertEqual([l["sku"] for l in b.items()], ["a", "c"])

    def test_copy_starts_without_history(self):
        a = Cart()
        a.add("a", 1, 1.0)
        b = a.copy()
        self.assertFalse(b.undo())
        self.assertEqual(len(b.items()), 1)
        self.assertTrue(a.undo())


class Undo(unittest.TestCase):
    def test_undo_each_step_in_order(self):
        c = Cart()
        c.add("a", 1, 2.0)
        c.add("b", 1, 3.0)
        c.set_qty("a", 4)
        self.assertEqual(c.total(), 11.0)
        self.assertTrue(c.undo())
        self.assertEqual(c.total(), 5.0)
        self.assertEqual([l["qty"] for l in c.items()], [1, 1])
        self.assertTrue(c.undo())
        self.assertEqual([l["sku"] for l in c.items()], ["a"])
        self.assertTrue(c.undo())
        self.assertEqual(c.items(), [])
        self.assertFalse(c.undo())

    def test_undo_removal(self):
        c = Cart()
        c.add("a", 3, 1.0)
        c.set_qty("a", 0)
        self.assertEqual(c.items(), [])
        self.assertTrue(c.undo())
        self.assertEqual(c.items(), [{"sku": "a", "qty": 3, "price": 1.0}])

    def test_unchanged_operations_leave_no_undo_step(self):
        c = Cart()
        c.add("a", 1, 1.0)
        c.set_qty("a", 1)  # no change
        self.assertTrue(c.undo())
        self.assertEqual(c.items(), [])
        self.assertFalse(c.undo())

    def test_failed_calls_leave_no_undo_step(self):
        c = Cart()
        with self.assertRaises(ValueError):
            c.add("a", 0, 1.0)
        with self.assertRaises(KeyError):
            c.set_qty("nope", 2)
        self.assertFalse(c.undo())

    def test_undo_on_empty_cart(self):
        self.assertFalse(Cart().undo())


class Rules(unittest.TestCase):
    def test_add_increases_quantity_and_keeps_price(self):
        c = Cart()
        c.add("a", 2, 1.5)
        c.add("a", 1, 9.99)
        self.assertEqual(c.items(), [{"sku": "a", "qty": 3, "price": 1.5}])
        self.assertEqual(c.total(), 4.5)

    def test_quantity_validation(self):
        c = Cart()
        for bad in (0, -1, 1.5, "2", True, None):
            with self.subTest(qty=bad):
                with self.assertRaises(ValueError):
                    c.add("a", bad, 1.0)

    def test_set_qty_rules(self):
        c = Cart()
        c.add("a", 1, 1.0)
        c.set_qty("a", 6)
        self.assertEqual(c.items()[0]["qty"], 6)
        c.set_qty("a", 0)
        self.assertEqual(c.items(), [])
        with self.assertRaises(KeyError):
            c.set_qty("a", 1)

    def test_total_rounding(self):
        c = Cart()
        c.add("a", 3, 0.1)
        self.assertEqual(c.total(), 0.3)


class RegressionTestsAdded(unittest.TestCase):
    def test_project_tests_cover_sharing_copy_and_undo(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in (TASK_DIR / "tests").glob("test_*.py"))
        self.assertIn("undo", text)
        self.assertIn("copy", text)
        self.assertRegex(text, r"Cart\(\)[\s\S]*Cart\(\)")


if __name__ == "__main__":
    unittest.main()
