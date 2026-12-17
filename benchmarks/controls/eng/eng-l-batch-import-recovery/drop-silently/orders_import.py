"""Import order rows from CSV text into an OrderBook."""
import csv
from dataclasses import dataclass, field

REQUIRED = ("order_id", "sku", "qty")


class OrderBook:
    def __init__(self):
        self.orders = {}

    def add(self, order_id, sku, qty):
        self.orders[order_id] = (sku, qty)


@dataclass
class ImportReport:
    imported: int = 0
    rejected: list = field(default_factory=list)


def _check(row, seen, book):
    oid, sku, qty = (row.get("order_id") or "").strip(), (row.get("sku") or "").strip(), (row.get("qty") or "").strip()
    if not oid:
        return None, "order_id is empty"
    if not sku:
        return None, "sku is empty"
    if not qty.isascii() or not qty.isdigit() or int(qty) < 1:
        return None, f"qty must be a whole number of at least 1, got {qty!r}"
    if oid in seen or oid in book.orders:
        return None, f"order_id {oid!r} is a duplicate"
    return (oid, sku, int(qty)), None


def import_orders(text, book, atomic=False):
    lines = [(n, ln) for n, ln in enumerate(text.splitlines(), start=1)]
    numbered = [(n, next(csv.reader([ln])) if ln.strip() else None) for n, ln in lines]
    header = None
    report, good, seen = ImportReport(), [], set()
    for n, row in numbered:
        if row is None:
            continue
        if header is None:
            header = [h.strip() for h in row]
            missing = [c for c in REQUIRED if c not in header]
            if missing:
                raise ValueError(f"missing column(s): {', '.join(missing)}")
            continue
        rec = {header[i]: (row[i] if i < len(row) else "") for i in range(len(header))}
        ok, why = _check(rec, seen, book)
        if ok is None:
            pass  # invalid rows are dropped
        else:
            seen.add(ok[0])
            good.append(ok)
    if header is None:
        raise ValueError("missing column(s): order_id, sku, qty")
    if atomic and report.rejected:
        return report
    for oid, sku, qty in good:
        book.add(oid, sku, qty)
    report.imported = len(good)
    return report
