# Evidence contract

Read this when evidence must be written down: APEX work, an integration that
needs a live check, or a completion claim someone else will audit.

## One file, two stages

The acceptance contract (`references/acceptance.md`) becomes the evidence file:
- set `kind` to `evidence`;
- add an `evidence` list and the `claimed_status`;
- add `limitations` and `follow_ups` where they apply.

Criteria stay as written, and changes to them go in `changes`.

## Evidence item fields

| Field | Content |
|---|---|
| `criterion` | the criterion id it supports |
| `check` | the Core check id, if any (e.g. `targeted_tests`) |
| `method` | what you did: the command, the inspection or the measurement procedure |
| `expected` | what should have happened |
| `observed` | what actually happened: the real output, count or observation |
| `evidence_type` | `command`, `observation`, `measurement`, `artifact`, `source`, `mock`, `live` or `judgment` |
| `evidence_ref` | where someone can see it: a test name, log file, screenshot path or command line |
| `status` | `passed`, `failed`, `not_run`, `unsupported`, `blocked` or `inconclusive` |
| `limitations` | what this evidence does not cover |

The result for each criterion is derived from its items:
- **failed** if any item failed;
- **passed** if at least one item passed with evidence that can establish its
  gate, and nothing is inconclusive;
- **not_run** if it has no items.

Which evidence counts for each gate:

| Gate | Evidence that can pass it |
|---|---|
| functional | command, observation, artifact, mock, live |
| regression, build, type | command |
| design | observation, artifact, measurement, judgment |
| accessibility | command, observation, measurement, source |
| security | source, command |
| integration | mock, live, command (live only, if `live_required`) |
| data | command, observation, measurement |
| performance | measurement |

<!-- artifact: evidence -->
```json
{
  "kind": "evidence",
  "claimed_status": "completed_limited_verification",
  "criteria": [
    {"id": "AC1", "requirement": "Users can keep a task list",
     "given": "an empty list", "when": "the user adds a task titled 'Pay rent'",
     "then": "the task appears in the list and is still there after a page reload",
     "level": "required", "gate": "functional", "method": "browser journey test tests/e2e/tasks.spec"},
    {"id": "AC2", "requirement": "Reminders reach the user",
     "then": "a reminder email is accepted by the provider's sandbox API for a task due tomorrow",
     "level": "required", "gate": "integration", "method": "live sandbox call", "live_required": true}
  ],
  "evidence": [
    {"criterion": "AC1", "check": "targeted_tests", "method": "npx playwright test tests/e2e/tasks.spec",
     "expected": "1 passed", "observed": "1 passed (2.1s)", "evidence_type": "command",
     "evidence_ref": "playwright run on the dev server", "status": "passed"},
    {"criterion": "AC2", "check": "targeted_tests", "method": "unit tests with a mock built from the provider's documented 202 and 429 responses",
     "expected": "send() returns queued on 202 and retries on 429", "observed": "6 passed", "evidence_type": "mock",
     "evidence_ref": "tests/test_reminders.py", "status": "passed",
     "limitations": ["mock only; the real sandbox was not called"]},
    {"criterion": "AC2", "method": "live sandbox call", "observed": "no sandbox credentials in this environment",
     "evidence_type": "live", "status": "blocked"}
  ],
  "changes": [],
  "limitations": ["AC2 verified against a mock only; a live sandbox call needs credentials from the user"],
  "follow_ups": ["Run the sandbox check once credentials are available"]
}
```

`python3 scripts/artifacts.py evidence FILE` checks this file. It prints the
derived result for each criterion and rejects a `claimed_status` the results
don't support. For example:
- `completed_verified` with a required criterion that is `not_run`;
- any `completed_*` status with a failed required criterion;
- a pass with no `observed` or `evidence_ref`.

## Integrity rules

- Missing evidence means `not_run`. Nothing defaults to passed.
- An `unsupported` essential check stays visible in the report and its
  limitations; it is not dropped.
- Record observations, not conclusions. Write "14 passed, 0 failed", not
  "tests look fine".
- The validator checks structure, not truth. Never fill in an `observed` value
  you didn't see.
- No secrets, tokens, personal data, prompts or reasoning in the file; the
  validator flags common patterns. Keep the file local unless the user wants it
  shared.
