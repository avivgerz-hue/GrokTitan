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


if __name__ == "__main__":
    unittest.main()
