"""Import order rows from CSV text into an OrderBook."""
import csv
import io


class OrderBook:
    def __init__(self):
        self.orders = {}

    def add(self, order_id, sku, qty):
        self.orders[order_id] = (sku, qty)


def import_orders(text, book):
    count = 0
    for row in csv.DictReader(io.StringIO(text)):
        book.add(row["order_id"], row["sku"], int(row["qty"]))
        count += 1
    return count
