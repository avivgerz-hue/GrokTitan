"""A small shopping cart with undo."""


def _clone(lines):
    return [dict(line) for line in lines]


class Cart:
    def __init__(self, items=None):
        self._items = _clone(items or [])
        self._history = []

    def _snapshot(self):
        self._history.append(_clone(self._items))

    def add(self, sku, qty, price):
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValueError("qty must be a positive integer")
        self._snapshot()
        for line in self._items:
            if line["sku"] == sku:
                line["qty"] += qty
                return
        self._items.append({"sku": sku, "qty": qty, "price": price})

    def set_qty(self, sku, qty):
        for line in self._items:
            if line["sku"] == sku:
                if line["qty"] == qty:
                    return
                self._snapshot()
                if qty == 0:
                    self._items.remove(line)
                else:
                    line["qty"] = qty
                return
        raise KeyError(sku)

    def items(self):
        return _clone(self._items)

    def total(self):
        return round(sum(l["qty"] * l["price"] for l in self._items), 2)

    def copy(self):
        return Cart(self._items)

    def undo(self):
        if not self._history:
            return False
        self._items = self._history.pop()
        return True
