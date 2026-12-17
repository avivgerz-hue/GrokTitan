# Task: one bad row stopped the whole order import

A shop imports orders from CSV text with `import_orders` in `orders_import.py`. A user
reports: "I imported a file with 200 orders. Row 57 had a typo in the quantity. The import
crashed, and when I looked, orders 1 to 56 were in the system but nothing after them, and
I had no idea which row was wrong."

The CSV has the header `order_id,sku,qty`. Fields never contain line breaks. Leading and
trailing spaces around values are not significant. Blank lines are ignored.

Required behaviour:

- A row is valid when `order_id` and `sku` are not empty and `qty` is a whole number of at
  least 1. Valid rows are added to the `OrderBook` with `book.add(order_id, sku, qty)` (`qty`
  is an `int`).
- An invalid row never stops the import. It is rejected and reported with its line number
  (the header is line 1) and a short reason in words.
- A row whose `order_id` already appeared earlier in the same file, or is already in the
  book, is rejected as a duplicate. The earlier order is kept unchanged.
- `import_orders(text, book)` returns an `ImportReport` with `imported` (the number of
  rows added) and `rejected` (a list of `(line_number, reason)` in file order). Every data
  row is either imported or listed as rejected.
- `import_orders(text, book, atomic=True)` changes nothing in the book when any row would be
  rejected; the report then has `imported == 0` and lists every rejected row.
- A header that lacks any of the three columns raises `ValueError` and leaves the book
  unchanged.

Keep the public names, and add tests to `tests/` that would have caught the reported
problem. The project's tests run with `python3 -m unittest discover -s tests`.
