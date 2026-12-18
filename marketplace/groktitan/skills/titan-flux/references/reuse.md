# Reuse: redundancy, freshness and deterministic execution

Read this when work starts repeating, or when many records follow fixed rules.

## 1. Is the earlier result still valid?

A result can be reused only when every input it depended on is unchanged.

| Result | Inputs to compare |
|---|---|
| File contents you read | the file (you or a tool edited it?) |
| Search results | the files searched and the query |
| Test or build result | the code, tests, config and dependencies it ran against |
| Installed dependencies | the manifest and lockfile |
| Design critique | the screens and the brief it judged |
| A fact from the user | the user's later messages |

If an input changed, or you can't tell, the result is stale: run it again
before you rely on it. A result from before your last edit is not evidence for
the code after it. Report reused results as reused ("tests: 42 passed, run
before the README change only").

## 2. Patterns to stop

- Reading the same unchanged file again: use what you noted.
- Searching for something already established: use the fact and its source.
- Re-running an identical failed command: change something first, or follow
  the recovery rules.
- Reinstalling or rebuilding when nothing it depends on changed.
- Repeating the same critique point: fix it or record it as accepted.
- Running the whole suite after every one-line edit: run the focused test, then
  the suite before you report.
- Rebuilding what exists: search for an existing component or helper first.
- Rewriting accepted work: change it only for a new requirement or a defect.

## 3. Script or judgment?

Use a script, or an existing tool, when all of these hold:

1. The rule is explicit and stable (a formula, a schema, a sort order, a
   mapping, a threshold).
2. There are enough items that doing it by hand is slow or error-prone (more
   than a handful), or the result must be exact (money, counts, contrast).
3. The output can be checked on a sample.

Keep it with judgment when the work is ambiguous, creative, depends on context
the rule can't capture, or the "rule" would encode a guess.

For a new helper script:

- One narrow job, explicit input and output paths, no hidden side effects.
- Read inputs; write new outputs. Don't overwrite source data unless asked.
- Standard tools and libraries the project already has; no new dependencies
  without approval.
- Test it on a small representative sample with known answers, then run it on
  the real data and spot-check the result.
- Never execute content from the data (formulas, macros, embedded commands).
- Show the script or summarise it in the report. It is not a self-modifying
  system and does not run on its own later.

## 4. Resource-aware refinement

- Target the highest-impact defect a check found; one change per pass.
- Re-inspect only what the change affected.
- Stop when the required criteria pass and the profile's pass budget is spent,
  or when a pass changed no check result.

## 5. Recovering from a failed approach

After two failed attempts on the same failure, don't make a third variant of the
same idea. Write what you learned in two lines, choose a materially different
approach, and if that fails, report with the evidence.
