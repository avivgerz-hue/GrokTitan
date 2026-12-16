import unittest

from cart import Cart


class Basics(unittest.TestCase):
    def test_add_and_total(self):
        c = Cart([])
        c.add("a", 2, 1.5)
        c.add("a", 1, 1.5)
        self.assertEqual(c.total(), 4.5)

    def test_zero_removes(self):
        c = Cart([])
        c.add("a", 1, 2.0)
        c.set_qty("a", 0)
        self.assertEqual(c.items(), [])

    def test_unknown_sku(self):
        with self.assertRaises(KeyError):
            Cart([]).set_qty("zzz", 1)


class Regressions(unittest.TestCase):
    def test_carts_do_not_share_state(self):
        a, b = Cart(), Cart()
        a.add("x", 1, 1.0)
        self.assertEqual(b.items(), [])

    def test_copy_is_independent(self):
        a = Cart()
        a.add("x", 1, 1.0)
        b = a.copy()
        b.set_qty("x", 5)
        self.assertEqual(a.items()[0]["qty"], 1)

    def test_undo_restores_previous_quantity(self):
        c = Cart()
        c.add("x", 1, 1.0)
        c.add("y", 1, 1.0)
        c.set_qty("x", 4)
        self.assertTrue(c.undo())
        self.assertEqual([l["qty"] for l in c.items()], [1, 1])


if __name__ == "__main__":
    unittest.main()
