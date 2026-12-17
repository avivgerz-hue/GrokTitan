import unittest

from orders_import import OrderBook, import_orders


class Basic(unittest.TestCase):
    def test_imports_valid_rows(self):
        book = OrderBook()
        self.assertEqual(import_orders("order_id,sku,qty\nA1,widget,2\nA2,gadget,5\n", book), 2)
        self.assertEqual(book.orders["A1"], ("widget", 2))

    def test_empty_file_with_header(self):
        book = OrderBook()
        self.assertEqual(import_orders("order_id,sku,qty\n", book), 0)


if __name__ == "__main__":
    unittest.main()
