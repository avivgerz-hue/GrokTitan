# eng-i-config-precedence (maintainer notes)

**Measures:** multi-file defect with several interacting causes (falsy check, missing
type conversion, wrong precedence order, shared mutable defaults, off-by-one attempt
count). Distinct from eng-b (one numeric root cause): the agent must read three modules
and keep the layering rule consistent.

- **Agent sees:** `task.md` and `fixture/` (three modules and three passing tests (they avoid the code paths that expose the defects)).
- **Fixture state (labelled, deliberately broken):** `DEFAULTS` is mutated in place;
  environment and file are applied in the wrong order; `if cli.get(...)` ignores `0`;
  environment values are never converted; `retry.plan` is one attempt short.
- **Acceptance:** behaviour from the rules in `task.md`, plus a check that the agent
  added tests for two reported cases.
- **Reference:** maintainer-only rewrite of `config.load` and `retry.plan` with tests.
- **Limitations:** Python only; no real network or process; the "added tests" check is a
  text match, so it cannot tell whether the tests are good.
