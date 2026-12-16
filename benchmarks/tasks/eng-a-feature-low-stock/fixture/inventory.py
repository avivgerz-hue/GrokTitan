"""Small stock-keeping tool for a single shop.

Data file format (JSON): {"items": [{"sku": str, "name": str, "quantity": int,
"unit_cost": str (decimal), "discontinued": bool}]}
"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path


def load(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["items"]


def total_value(items: list[dict]) -> Decimal:
    """Value of all stock at cost, discontinued items included."""
    return sum((Decimal(i["unit_cost"]) * i["quantity"] for i in items), Decimal("0"))


def find(items: list[dict], sku: str) -> dict | None:
    return next((i for i in items if i["sku"] == sku), None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="inventory")
    sub = parser.add_subparsers(dest="command", required=True)
    v = sub.add_parser("value", help="print total stock value")
    v.add_argument("data")
    s = sub.add_parser("show", help="show one item")
    s.add_argument("data")
    s.add_argument("sku")
    args = parser.parse_args(argv)
    items = load(Path(args.data))
    if args.command == "value":
        print(f"{total_value(items):.2f}")
        return 0
    item = find(items, args.sku)
    if item is None:
        print(f"unknown sku: {args.sku}", file=sys.stderr)
        return 1
    print(f"{item['sku']} {item['name']} qty={item['quantity']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
