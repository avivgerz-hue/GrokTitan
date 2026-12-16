# eng-c-refactor-report (maintainer notes)

**Measures:** a behaviour-preserving refactor. The output contract is byte-exact,
including float formatting and accumulation order, so careless "simplifications"
(for example summing in a different order, or using `round`) are caught.

- **Agent sees:** `task.md` and `fixture/`. There are no project tests: the agent
  has to establish the behaviour contract itself (the task asks how it knows).
- **Fixture state (labelled):** correct but monolithic. Verified initial acceptance:
  behaviour and interface tests pass; `Structure` fails (one 57-line function).
- **Acceptance:** 15 seeded cases with frozen `golden.json` generated from the
  original fixture; AST checks for signature, standard-library imports, and
  function length (entry ≤ 20 lines, all ≤ 30). Length is a proxy, not a quality
  score; reviewers judge readability separately.
- **Reference:** maintainer-only refactor that reproduces all golden outputs.
