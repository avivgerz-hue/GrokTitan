# eng-l-batch-import-recovery (maintainer notes)

**Measures:** error recovery and honest reporting in a batch operation. Distinct from
eng-j (persistence failure) because the defect is partial progress plus lost information:
one bad record aborts the run, leaves partial state, and the failing row is not named.

- **Agent sees:** `task.md` and `fixture/` (module plus two passing tests).
- **Fixture state (labelled, deliberately broken):** `int()` raises on the first bad
  quantity after earlier rows were added; missing fields raise `KeyError`; duplicates
  silently overwrite; no report exists.
- **Acceptance:** bad quantities of five kinds, missing id and sku, in-file and in-book
  duplicates, line numbers with blank lines, accounting (imported + rejected = rows),
  atomic mode, header errors, column order, Unicode and quoted fields.
- **Reference:** maintainer-only validate-then-apply implementation.
- **Negative controls:** `benchmarks/controls/` holds an implementation that drops invalid
  rows without reporting them and one that reports only the example case.
- **Limitations:** `RegressionTestsAdded` is a weak textual proxy. The line-number rule
  assumes fields never contain line breaks (stated in the task).
