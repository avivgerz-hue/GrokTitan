"""A small shopping cart with undo."""


class Cart:
    def __init__(self, items=[]):
        self._items = items
        self._history = []

    def _snapshot(self):
        self._history.append(self._items)

    def add(self, sku, qty, price):
        if qty <= 0:
            raise ValueError("qty must be positive")
        self._snapshot()
        for line in self._items:
            if line["sku"] == sku:
                line["qty"] += qty
                return
        self._items.append({"sku": sku, "qty": qty, "price": price})

    def set_qty(self, sku, qty):
        for line in self._items:
            if line["sku"] == sku:
                self._snapshot()
                if qty == 0:
                    self._items.remove(line)
                else:
                    line["qty"] = qty
                return
        raise KeyError(sku)

    def items(self):
        return self._items

    def total(self):
        return round(sum(l["qty"] * l["price"] for l in self._items), 2)

    def copy(self):
        other = Cart(list(self._items))
        return other

    def undo(self):
        if not self._history:
            return False
        self._items = self._history.pop()
        return True
