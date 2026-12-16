# eng-f-regression-duration (maintainer notes)

**Measures:** regression prevention. Fixing the bug is not enough: the agent's
added test must fail on the original code. The suite proves that by running the
agent's tests against a frozen copy of the original.

- **Agent sees:** `task.md` and `fixture/` (module plus two passing tests).
- **Fixture state (labelled, deliberately broken):** `total = ...` instead of
  `total += ...`, and lenient matching that ignores stray characters, repeats and
  signs. Verified initial acceptance: `Fix` (3) and
  `test_project_tests_detect_original_bug` fail; `test_project_tests_pass_on_fix`
  passes (the existing tests pass on the original).
- **Acceptance:** 5 tests; the two `RegressionTest` checks run the candidate's
  tests in child processes inside temp directories.
- **Reference:** maintainer-only fix and regression test.
