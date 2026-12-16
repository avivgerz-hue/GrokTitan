# Task: wrong invoice amounts

Support forwarded two customer complaints about `billing.py`:

1. "We used exactly 1,000 units this month and the invoice says $86.87. Your
   pricing page says it should be $87.00 including the $5 base fee."
2. "Our invoice for 250 units looks a few cents off from what I calculate by hand."

Pricing (from the pricing page, authoritative): a $5.00 base fee plus graduated
tiers; units 1–100 cost $0.10 each, units 101–1000 cost $0.08 each, and every unit
above 1000 costs $0.05. The total is rounded half-up to the cent once.

Find out why these invoices are wrong, fix the cause, and make sure the bug cannot
quietly come back. Keep the public functions `usage_charge(units)` and
`invoice_total(units, base_fee=5.00)` with their current return types.
