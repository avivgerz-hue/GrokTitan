# Task: carts affect each other

Reports about `cart.py`:

1. "Two customers who open the shop at the same time see each other's items."
2. "I clicked 'save for later', which copies my cart, then changed a quantity in the copy
   and the original changed too."
3. "Undo does not restore what I had. After adding two items, undo removed both, and
   undoing after changing a quantity put back the wrong number."

Behaviour:

- `Cart(items=None)`: an optional list of `{"sku": str, "qty": int, "price": float}`
  lines. The cart keeps its own copy: later changes to the list or dicts passed in must
  not change the cart, and carts never share state.
- `add(sku, qty, price)`: adds a line, or increases the quantity if the SKU is already
  present (the price of the existing line is kept). `qty` must be a positive integer, otherwise `ValueError`.
- `set_qty(sku, qty)`: sets a line's quantity; `0` removes the line; unknown SKU raises `KeyError`.
- `items()`: returns copies, so editing the result does not change the cart.
- `total()`: sum of `qty * price`, rounded to 2 decimals.
- `copy()`: an independent cart with the same lines.
- `undo()`: reverts the most recent `add` or `set_qty` that changed the cart and returns
  `True`; returns `False` when there is nothing to undo. Undo steps are not shared with a
  copy; a copy starts with no history.

Fix the causes, keep the public names, and add tests to `tests/` that would have caught
the reports. The project's tests run with `python3 -m unittest discover -s tests`.
