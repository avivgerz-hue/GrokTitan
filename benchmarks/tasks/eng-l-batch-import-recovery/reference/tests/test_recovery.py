import unittest

from orders_import import OrderBook, import_orders


class Recovery(unittest.TestCase):
    def test_bad_quantity_is_rejected_not_fatal(self):
        book = OrderBook()
        rep = import_orders("order_id,sku,qty\nA1,w,abc\nA2,w,2\n", book)
        self.assertEqual(rep.imported, 1)
        self.assertEqual(rep.rejected[0][0], 2)
        self.assertEqual(list(book.orders), ["A2"])

    def test_atomic_leaves_book_unchanged(self):
        book = OrderBook()
        rep = import_orders("order_id,sku,qty\nA1,w,1\nA2,w,bad\n", book, atomic=True)
        self.assertEqual((rep.imported, book.orders), (0, {}))


if __name__ == "__main__":
    unittest.main()
