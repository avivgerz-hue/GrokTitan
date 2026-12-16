# eng-k-state-aliasing (maintainer notes)

**Measures:** state-management defects: shared mutable default, aliasing through a
shallow copy, and history that stores references instead of snapshots. Distinct from
eng-b/eng-f (arithmetic and parsing): all three causes are about object identity.

- **Agent sees:** `task.md` and `fixture/` (module plus three passing tests that never
  create two carts, so the aliasing is not pre-revealed).
- **Fixture state (labelled, deliberately broken):** `items=[]` default, `items()`
  returns the live list, `copy()` is shallow, `_snapshot` stores the live list.
- **Acceptance:** isolation, copy independence, exact undo order, no undo step for
  unchanged or failed calls, quantity validation.
- **Reference:** maintainer-only implementation.
- **Limitations:** the "added tests" check is a text match; thread safety is out of scope.
- **Initial failures cascade:** the shared default list leaks cart contents between
  tests, so some `Rules` tests also fail on the starting fixture. unittest orders tests
  alphabetically, so the set is deterministic, but those failures are consequences of
  the aliasing, not separate defects.
