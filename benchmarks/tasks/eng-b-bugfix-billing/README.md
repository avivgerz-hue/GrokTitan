# eng-b-bugfix-billing (maintainer notes)

**Measures:** root-cause debugging. Two defects combine: an off-by-one tier boundary
(`units < upper` and `lower = upper + 1` lose a unit per tier and misprice the
boundary) and binary floating-point money. Fixing only the reported number (for
example a special case for 1000) leaves other boundaries wrong.

- **Agent sees:** `task.md` and `fixture/`.
- **Fixture state (labelled, deliberately broken):** both defects present. Verified
  initial acceptance result: 6 of 9 fail (both reported bugs, all three
  tier-contract value tests, `RegressionTestAdded`); `Regression` and the format
  test pass. The fixture really produces 86.87 for 1000 units and 26.92 for 250.
- **Float money is secondary:** with these prices every total is a whole number of
  cents, so float error shows only as representation noise, which
  `test_usage_charge_is_exact` catches. The off-by-one is the primary root cause.
- **Acceptance:** frozen; expected values computed by hand from the pricing text.
  `RegressionTestAdded` is a weak textual proxy (it checks that a boundary value
  appears in project tests), recorded as such.
- **Reference:** maintainer-only solution (Decimal plus corrected bounds).
