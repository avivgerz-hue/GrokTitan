"""Monthly sales report. Used by the finance team's export job; output is parsed downstream.

The text layout is a contract: change it only together with the downstream parser.
"""
from __future__ import annotations

from dataclasses import dataclass

RULE = "=" * 40
SUBRULE = "-" * 40


@dataclass
class Totals:
    units: int = 0
    revenue: float = 0.0
    refunds: float = 0.0

    def add(self, other: "Totals") -> None:
        self.units += other.units
        self.revenue += other.revenue
        self.refunds += other.refunds


def _money(value: float) -> str:
    return ("%.2f" % value).rjust(10)


def _line(label: str, units: str, amount: float, currency: str) -> str:
    return "  " + label.ljust(20) + units.rjust(6) + " " + _money(amount) + " " + currency


def _product_totals(rows: list[dict], region: str) -> dict[str, Totals]:
    products: dict[str, Totals] = {}
    for r in rows:
        if r["region"] != region:
            continue
        t = products.setdefault(r["product"], Totals())
        amount = r["units"] * r["unit_price"]
        if r["refunded"]:
            t.refunds += amount
        else:
            t.units += r["units"]
            t.revenue += amount
    return products


def _region_section(rows: list[dict], region: str, currency: str) -> tuple[list[str], Totals]:
    lines = ["", "Region: " + region, SUBRULE]
    region_total = Totals()
    products = _product_totals(rows, region)
    for name in sorted(products):
        p = products[name]
        line = _line(name, str(p.units), p.revenue, currency)
        if p.refunds > 0:
            line += "  (refunds " + ("%.2f" % p.refunds) + ")"
        lines.append(line)
        region_total.add(p)
    lines.append(_line("Subtotal", str(region_total.units), region_total.revenue, currency))
    if region_total.refunds > 0:
        lines.append(_line("Refunds", "", region_total.refunds, currency))
    return lines, region_total


def _grand_total(total: Totals, currency: str) -> list[str]:
    lines = ["", RULE, _line("TOTAL", str(total.units), total.revenue, currency)]
    if total.refunds > 0:
        lines.append(_line("Refunds", "", total.refunds, currency))
        lines.append(_line("Net", "", total.revenue - total.refunds, currency))
    return lines


def build_report(rows, month, currency="EUR"):
    out = ["SALES REPORT " + month, RULE]
    grand = Totals()
    for region in sorted({r["region"] for r in rows}):
        lines, region_total = _region_section(rows, region, currency)
        out.extend(lines)
        grand.add(region_total)
    out.extend(_grand_total(grand, currency))
    if not rows:
        out.append("  (no sales)")
    return "\n".join(out) + "\n"
