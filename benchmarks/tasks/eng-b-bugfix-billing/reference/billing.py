"""Usage billing for the API plan.

Graduated tiers: each unit is priced by the tier it falls in.
  units    1-100   : 0.10 each
  units  101-1000  : 0.08 each
  units 1001+      : 0.05 each
Invoices are in dollars, rounded half-up to the cent once, on the total.

Money is computed in Decimal: binary floats cannot represent 0.10 or 0.08 exactly.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

TIERS = [  # (upper bound inclusive, price per unit); None = no upper bound
    (100, Decimal("0.10")),
    (1000, Decimal("0.08")),
    (None, Decimal("0.05")),
]


def usage_charge(units: int) -> Decimal:
    if units < 0:
        raise ValueError("units must be >= 0")
    total = Decimal("0")
    lower = 0  # units already priced
    for upper, price in TIERS:
        in_tier = units - lower if upper is None else max(0, min(units, upper) - lower)
        total += in_tier * price
        if upper is None or units <= upper:
            break
        lower = upper
    return total


def invoice_total(units: int, base_fee: float | str | Decimal = "5.00") -> str:
    """Total due as a string with two decimals, e.g. '12.30'."""
    total = Decimal(str(base_fee)) + usage_charge(units)
    return str(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
