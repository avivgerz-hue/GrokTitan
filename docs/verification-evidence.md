# Verification evidence contract

This is the contract between "the agent says it is done" and "it is done".
`skills/titan-verify/scripts/artifacts.py` enforces it on written records. Core's
completion record (`tools/validate_record.py`) uses the same result vocabulary.

**What the validator is, and is not.** It is deterministic software that checks
structure and internal consistency. It does **not** check that evidence is genuine:
a record can cite a command that never ran. It never executes commands found in a
record. The protection against fabricated evidence is the skill instruction "never
report a check you did not run", plus human review of the cited references.

## Results

| Result | Meaning | Counts as verified? |
|---|---|---|
| `passed` | Ran, and the observed result matches the expected one | Yes, if the evidence type can establish the gate |
| `failed` | Ran, and the result does not match | No; blocks both completed statuses |
| `not_run` | Could have run, but didn't | No |
| `unsupported` | The host lacks the tool (no browser, no shell) | No |
| `blocked` | Needs something the agent may not obtain itself: credentials, a permission, a paid call, the user | No |
| `inconclusive` | Ran, but the result can't decide the question (flaky, partial, wrong environment) | No |

**A missing result never defaults to `passed`.** A criterion with no evidence is
`not_run`.

## Per-criterion result

Derived from all evidence items for that criterion:

1. No evidence → `not_run`.
2. Any `failed` item → `failed`.
3. A `passed` item whose evidence type can establish the gate (for a
   `live_required` criterion, only `live`), and no `inconclusive` item → `passed`.
4. Otherwise the first present of `inconclusive`, `blocked`, `unsupported`,
   `not_run`. Only passes that can't establish the gate (for example mock passes
   for a live criterion) → `inconclusive`.

## Evidence types per gate

| Gate | Evidence that can pass it |
|---|---|
| functional | command, observation, artifact, mock, live |
| regression, build, type | command |
| design | observation, artifact, measurement, judgment |
| accessibility | command, observation, measurement, source |
| security | source, command |
| integration | mock, live, command (only `live` when `live_required`) |
| data | command, observation, measurement |
| performance | measurement |

A judgment can never pass a regression, build, type or performance gate. A mock is
evidence that the code handles the *documented* contract. It is reported as mock
evidence, never as a verified live integration.

## Completion status consistency

- `completed_verified`: at least one criterion is required, and every required criterion `passed`.
- `completed_limited_verification`: no required criterion failed, at least one is
  unverified, and `limitations` names what was not verified.
- `partial`, `blocked`, `failed`: need `limitations` or `follow_ups`.
- A failed required criterion rules out both completed statuses.
- Recommended criteria never block completion.

## Contract stability

`artifacts.py acceptance NEW.json --baseline OLD.json` (or `evidence`) reports any
criterion that disappeared, dropped from `required`, lost `live_required` or
changed its expected outcome without a matching `changes` entry. Removals and
weakenings also need `approved_by`.

## Privacy

Records are local, minimal and reviewable. The validator rejects keys such as
`transcript`, `reasoning`, `password` and `api_key`, and values that look like
credentials (private keys, common token formats, bearer tokens).

## Example

`skills/titan-verify/references/evidence.md` holds the canonical example: AC1
passes by a command; AC2 requires a live sandbox call, passes against a mock and is
blocked live (no credentials), so the only valid status is
`completed_limited_verification`. Changing it to `completed_verified` is rejected.
Tests keep every documented example valid.

```bash
python3 skills/titan-verify/scripts/artifacts.py evidence record.json [--baseline old.json] [--json]
```

Exit codes: 0 valid, 1 invalid, 2 unreadable input or bad arguments.
