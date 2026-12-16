# Task: low-stock report

The shop owner reorders stock every Monday and wants the inventory tool to tell
them what to reorder.

Add a low-stock report to `inventory.py`:

- A function `low_stock(items, threshold=5)` that returns the items whose
  quantity is below `threshold`, as a list of item dicts.
- Discontinued items are never reordered, so leave them out.
- Order the result by quantity (lowest first), then by SKU.
- A command `python inventory.py low-stock DATA [--threshold N]` that prints one
  line per item, `SKU QUANTITY NAME`, in that order. When nothing is low it
  prints `nothing to reorder`. The threshold must be a non-negative integer;
  otherwise the command exits with status 2.

Existing commands and functions must keep working. `sample.json` is example data.
