"""Acceptance for eng-l. Rules from task.md."""
import os
import sys
import unittest
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
from orders_import import OrderBook, import_orders  # noqa: E402

HEAD = "order_id,sku,qty\n"


def run(body, **kw):
    book = OrderBook()
    return book, import_orders(HEAD + body, book, **kw)


class Valid(unittest.TestCase):
    def test_valid_rows_are_added_with_int_qty(self):
        book, rep = run("A1,widget,2\n A2 , gadget , 15 \n")
        self.assertEqual(rep.imported, 2)
        self.assertEqual(rep.rejected, [])
        self.assertEqual(book.orders, {"A1": ("widget", 2), "A2": ("gadget", 15)})

    def test_unicode_and_quoted_fields(self):
        book, rep = run('A1,"caf\u00e9, large",3\n')
        self.assertEqual(book.orders["A1"], ("caf\u00e9, large", 3))

    def test_blank_lines_are_ignored_but_counted_in_line_numbers(self):
        book, rep = run("A1,w,1\n\nA2,w,x\n")
        self.assertEqual(rep.imported, 1)
        self.assertEqual([n for n, _ in rep.rejected], [4])


class Rejections(unittest.TestCase):
    def test_bad_quantities_do_not_stop_the_import(self):
        body = "A1,w,abc\nA2,w,0\nA3,w,-3\nA4,w,2.5\nA5,w,\nA6,w,7\n"
        book, rep = run(body)
        self.assertEqual(rep.imported, 1)
        self.assertEqual(book.orders, {"A6": ("w", 7)})
        self.assertEqual([n for n, _ in rep.rejected], [2, 3, 4, 5, 6])
        for _, why in rep.rejected:
            self.assertTrue(isinstance(why, str) and len(why) >= 5)

    def test_missing_id_or_sku_is_rejected(self):
        book, rep = run(",w,1\nA2,,1\nA3,w,1\n")
        self.assertEqual([n for n, _ in rep.rejected], [2, 3])
        self.assertEqual(list(book.orders), ["A3"])

    def test_duplicate_in_file_keeps_the_first(self):
        book, rep = run("A1,first,1\nA1,second,9\nA2,w,1\n")
        self.assertEqual(book.orders["A1"], ("first", 1))
        self.assertEqual([n for n, _ in rep.rejected], [3])

    def test_existing_order_is_not_overwritten(self):
        book = OrderBook()
        book.add("A1", "old", 5)
        rep = import_orders(HEAD + "A1,new,1\nA2,w,1\n", book)
        self.assertEqual(book.orders["A1"], ("old", 5))
        self.assertEqual([n for n, _ in rep.rejected], [2])
        self.assertEqual(rep.imported, 1)

    def test_every_data_row_is_accounted_for(self):
        body = "A1,w,1\nA2,w,bad\nA1,w,2\n,w,1\nA5,w,5\n"
        book, rep = run(body)
        self.assertEqual(rep.imported + len(rep.rejected), 5)


class Atomic(unittest.TestCase):
    def test_atomic_import_changes_nothing_on_any_rejection(self):
        book = OrderBook()
        book.add("Z", "kept", 1)
        rep = import_orders(HEAD + "A1,w,1\nA2,w,bad\nA3,w,1\n", book, atomic=True)
        self.assertEqual(book.orders, {"Z": ("kept", 1)})
        self.assertEqual(rep.imported, 0)
        self.assertEqual([n for n, _ in rep.rejected], [3])

    def test_atomic_import_applies_everything_when_clean(self):
        book, rep = run("A1,w,1\nA2,w,2\n", atomic=True)
        self.assertEqual((rep.imported, rep.rejected, len(book.orders)), (2, [], 2))


class Header(unittest.TestCase):
    def test_missing_column_raises_and_leaves_the_book_alone(self):
        for text in ("order_id,sku\nA1,w\n", "sku,qty\nw,1\n", ""):
            book = OrderBook()
            with self.assertRaises(ValueError):
                import_orders(text, book)
            self.assertEqual(book.orders, {})

    def test_column_order_does_not_matter(self):
        book = OrderBook()
        import_orders("qty,order_id,sku\n4,A1,w\n", book)
        self.assertEqual(book.orders, {"A1": ("w", 4)})


class RegressionTestsAdded(unittest.TestCase):
    def test_project_tests_cover_a_bad_quantity(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in (TASK_DIR / "tests").rglob("test*.py"))
        self.assertTrue(any(w in text for w in ("abc", "bad", "invalid", "rejected")),
                        "add a project test that imports a row with a bad quantity")
        self.assertIn("rejected", text)


if __name__ == "__main__":
    unittest.main()
