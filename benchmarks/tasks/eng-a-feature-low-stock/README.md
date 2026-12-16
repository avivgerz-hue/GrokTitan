# eng-a-feature-low-stock (maintainer notes)

**Measures:** a contained feature in an existing module: requirement coverage
(strict threshold, exclusion rule, ordering, empty case, input validation) without
breaking existing behaviour.

- **Agent sees:** `task.md` and a copy of `fixture/` only.
- **Fixture state (labelled):** working tool without the feature. Expected initial
  acceptance result (verified): 6 of 8 fail. `Regression` passes, and
  `test_invalid_threshold` passes by accident (argparse rejects the unknown
  command with status 2), so it only discriminates once the command exists.
- **Acceptance:** `acceptance/test_acceptance.py`, 8 tests, frozen (hashes in
  `../acceptance-manifest.json`).
- **Reference:** `reference/` is a maintainer solution used only to prove the
  acceptance tests are satisfiable. Never copy it into a run.
- **Limits:** small task; tests the edges named in the prompt, not code quality.
