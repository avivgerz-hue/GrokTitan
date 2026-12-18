# Engineering workflows

One section per kind of work. Each section gives the context needed, the
planning depth, the approach, the common failures, the verification and when to
stop. Verification names Core checks; Titan Verify covers how to run them.

## A. Small correction
- **Context:** the lines involved and their direct callers.
- **Plan:** none.
- **Approach:** inspect → change → targeted check → done.
- **Fails when:** the "small" fix touches shared code that other callers use
  differently. Check the callers.
- **Verify:** `diff_review`, plus the nearest test or a direct run.
- **Stop:** the change does what was asked and the diff contains nothing else.

## B. New feature
- **Context:** the requirement, the module the feature lives in, its
  neighbours, existing patterns for similar features, and the tests.
- **Plan:** a short ordered list. Acceptance criteria come before code.
- **Approach:** fit the existing architecture. Build the thinnest path
  end to end first (data → logic → interface), then fill it in.
- **Fails when:** the feature works only on the happy path, is wired to
  nothing, duplicates an existing utility, or adds a dependency for something
  small.
- **Verify:** `targeted_tests`, `acceptance_review`; regression tests for
  touched shared code.
- **Stop:** every required criterion has evidence.

## C. Bug fix
- Follow `references/debugging.md`.
- **Fails when:** you fix the symptom at the crash site instead of the cause,
  or the fix lacks a regression test.
- **Verify:** `reproduce_failure` before and after, then `regression_tests`.

## D. Refactoring
- Follow `references/refactoring.md`. Behaviour is frozen; structure changes in
  small, test-green steps.

## E. New application
- Follow `references/applications.md`: brief → decisions → vertical slice →
  increments → journey verification.
- **Fails when:** it is a polished shell with no working data path, has
  over-engineered infrastructure, or is half-built across every screen.

## F. Redesign of an existing application
- **Context:** the current behaviour, which you inventory before touching
  anything (routes, forms, API calls, stored data, keyboard paths), plus the
  existing tests.
- **Plan:** a list of behaviours to preserve, plus the intended changes.
- **Approach:** change the presentation and structure around the
  existing logic. Keep identifiers that tests, analytics or integrations depend
  on, unless asked to change them. Titan Design owns the visual direction.
- **Fails when:** validation, error states, or less-visible features
  (keyboard shortcuts, export, deep links) are dropped.
- **Verify:** the existing tests, plus a walk-through of each preserved
  behaviour.

## G. External API integration
- Follow `references/integration.md`. Verify the documented API before writing
  calls (Titan Research). Separate mocked contract tests from authorized live
  checks.

## H. Performance
- Follow `references/performance.md`. Measure → change one thing → measure
  again the same way.

## I. Architecture change
- Follow `references/architecture.md`. Write a decision record. Migrate
  incrementally behind the existing interface where you can. Keep a way back
  until the new path is verified.
- **Fails when:** the rewrite starts before the decision is clear, or two
  designs are left half-migrated.

## J. Production readiness
- Follow `references/production.md`. Adapt the checklist to the product. Report
  readiness precisely.

## Re-planning triggers

Revisit the plan, once and explicitly, when:
- the code contradicts an assumption;
- a check reveals hidden scope;
- the chosen approach needs something you can't get (permission, credential,
  service).

Don't restart the plan because of a minor surprise.
