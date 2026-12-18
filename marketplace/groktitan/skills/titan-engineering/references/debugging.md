# Debugging from evidence

Read this for any failure whose cause isn't obvious from one look. For an
obvious typo or a one-line fix, just fix it and run the check.

## The loop

1. **Symptom:** restate what was reported, precisely: the message, input,
   environment and frequency.
2. **Reproduce:** find the fastest way to make it fail: a failing test, a
   script, a command or a request. A reproduction you can rerun in seconds is
   worth more than any amount of reading.
3. **Expected vs actual:** write both down. Many bugs dissolve here.
4. **Recent changes:** check `git log` and `git diff` around the area, recent
   dependency bumps, and config or data changes.
5. **Localize:** shrink the path. Bisect the input, the code path or the commit
   history until the smallest failing piece is in view.
6. **Hypotheses:** list two or three plausible causes, not one favourite.
7. **Discriminate:** for each hypothesis, find a cheap observation it predicts
   and the others don't: a log line, an assertion, a debugger value, a minimal
   case. Gather it.
8. **Cause:** pick the hypothesis the evidence supports most strongly. Say how
   strong that support is.
9. **Fix:** change the cause, not the symptom site, with the smallest
   coherent edit.
10. **Confirm:** rerun the original reproduction. It must now pass.
11. **Regressions:** add a regression test that fails without the fix, and run
    the surrounding tests.
12. **Report:** the cause, the fix, the evidence and any remaining uncertainty.

## Rules that prevent thrashing

- Don't change code you don't understand to "see what happens" in the real
  code. Experiment in a scratch copy, test or REPL.
- Don't wrap the failure in try/except, add null checks everywhere, or raise a
  timeout to make the error disappear. That hides it.
- Don't edit a test to match buggy output.
- Don't add a dependency on speculation.
- Don't touch unrelated code while debugging.
- If an attempt fails, the next one needs a **new hypothesis or new evidence**.
  The same approach with small tweaks doesn't count. After two failed
  attempts, step back to the hypotheses list. If you still can't separate the
  causes, report what you know, what you ruled out and what would decide it.
  This follows Titan Core's recovery policy.
- Non-deterministic failures (timing, ordering, shared state): rerun several
  times, control randomness and time, and look for shared mutable state before
  blaming the framework.

## Name the strength of the conclusion

| Label | Meaning |
|---|---|
| confirmed root cause | reproduced; one hypothesis confirmed by discriminating evidence; the fix makes the reproduction pass |
| probable cause | strong evidence, but not fully confirmed (e.g. no reliable reproduction) |
| unverified hypothesis | plausible, not tested |
| workaround | the symptom is avoided; the cause is not addressed or not known |

Never present a workaround as a root-cause fix.

## Debugging record (substantial problems only)

Use this for a bug that took several attempts, crosses components or will
matter later. Skip it for obvious fixes.

<!-- artifact: debug -->
```json
{
  "kind": "debug",
  "symptom": "Invoice totals are off by one cent for some multi-line orders",
  "expected": "Order 1042 total = 30.03",
  "actual": "Order 1042 total = 30.02",
  "reproduction": {"steps": "pytest tests/test_invoice.py::test_order_1042", "reproduced": true},
  "hypotheses": [
    {"statement": "Each line is rounded before summing", "status": "confirmed",
     "evidence": "line_total() rounds; the summed unrounded lines give 30.03 in a REPL"},
    {"statement": "Tax rate is read as a float string", "status": "refuted",
     "evidence": "rate is Decimal('0.2') at the call site"}
  ],
  "attempts": [{"approach": "Round once at invoice level using Decimal", "result": "succeeded"}],
  "cause": {"classification": "confirmed_root_cause", "statement": "Per-line rounding accumulated error across lines"},
  "fix": "Sum unrounded Decimal line totals; round once in Invoice.total()",
  "verification": {"original_failure_resolved": true,
                   "checks": ["test_order_1042 fails before, passes after", "tests/test_invoice.py: 18 passed"]}
}
```

Check it with `python3 ../titan-verify/scripts/artifacts.py debug FILE`. It
rejects:
- a "confirmed root cause" without a reproduction, a confirmed hypothesis, or
  a verified fix;
- a workaround with no stated remaining uncertainty;
- a repeated failed attempt.
