# Choosing and writing tests

Read this when you choose what to test, write tests, or judge whether existing
tests prove anything.

## Depth follows consequence

Ask what breaks, and for whom, if this is wrong. Spend testing effort there.

| Situation | Usually enough |
|---|---|
| copy, style or config tweak | run or render the affected thing once |
| pure function or calculation | unit tests over normal, boundary and invalid inputs |
| behaviour spanning modules | an integration test through the real modules |
| user journey (create, edit, pay, sign in) | an end-to-end test or a scripted walk-through of the journey |
| bug fix | a regression test that reproduces the bug |
| external service | contract tests against a mock built from the documented responses, plus a live check only when authorized |
| refactor | the existing tests, plus characterization tests where coverage is thin |
| data migration or transform | round-trip and reconciliation (counts, totals, keys) |

Use the project's existing test framework and layout. Run the smallest relevant
scope first, then widen it as far as the risk justifies.

Write the test before the code when the expected behaviour is already known: a
bug fix, a pure function, a clear contract. Seeing it fail first proves it can
fail. For exploratory, UI or configuration work, writing tests after the code is
fine, but make each new test fail once (for example against the old code or a
deliberately broken value) before trusting it.

## What makes a test meaningful

- It asserts **behaviour a user or caller depends on**: outputs, persisted state,
  messages, status codes. Not private helpers, call counts or internal
  variable names, unless those are the contract.
- Expected values come from an independent source (`references/acceptance.md`).
- It fails for the defect it targets. For a bug fix, run the new test against
  the unfixed code and see it fail, or explain why that wasn't possible.
- It covers the edges the requirement implies: empty, one, many, maximum,
  invalid, duplicate, concurrent, unauthorized. Cover the ones that apply.
- It is deterministic. Control time, randomness and network. A test that
  passes only sometimes counts as `inconclusive`, not passed.

**Property-based tests** suit code with a clear invariant over many inputs:
parsers, serializers (round-trip), sorting, pricing rules and state machines.
Use the library the project already has. Don't add one for a single check.

## Anti-patterns

- Asserting that a mock was called with what the code passed to it. That
  mirrors the implementation and proves nothing about behaviour.
- `assert result is not None`, snapshot tests nobody reads, or one test with
  no assertion. These raise the test count without adding checking.
- Rewriting an existing assertion so it matches new output, without first
  deciding whether the old expectation was wrong.
- Sleeping instead of waiting on a condition, which makes tests slow and flaky.
- Deleting, skipping or loosening a failing test to get green. If a test is
  wrong, say why and fix the test explicitly in the report.

## What each kind of evidence does *not* prove

| Evidence | Does not prove |
|---|---|
| it compiles or type-checks | any behaviour |
| the build succeeds | that a journey works |
| unit tests pass | that the units work together |
| tests pass against a mock | that the real service behaves the same |
| a screenshot looks right | that controls work, or how it behaves at other sizes |
| one automated accessibility scan | WCAG conformance |
| it worked once by hand | that it keeps working; record the steps |

Combine evidence in proportion to the risk, and name what remains.
