# Requirement traceability and coordination records

Read this for a task with several requirements, or when capabilities exchange
work. A single clear request needs none of it.

## Requirements

List them before building as a `requirements` record: `id`, `text` in the user's
words, `priority` (MUST, SHOULD, MAY, MUST_NOT, UNKNOWN), `source` (user,
project, host, inferred, assumed), `status`, and the `criteria` that test it. A
MUST or MUST_NOT comes from the user, the project or the host; keep your own
inferences at SHOULD or UNKNOWN until confirmed. Fill `implemented_in` and
`evidence` as work proceeds.

`python3 scripts/artifacts.py requirements FILE --acceptance ACCEPTANCE_OR_EVIDENCE`
reports requirements with no criterion, criteria with no requirement, a removed
MUST without `approved_by`, "verified" without evidence, and (given an evidence
file) "verified" requirements whose criteria did not pass. It checks bookkeeping
only. It cannot show the implementation is correct, so the criteria still need
real checks.

## Other records, one validator

`task-plan` (dependency-aware plan; `--order` prints order and independent
groups, which authorise nothing), `handoff` (compact capability hand-off),
`strategy-change` (a recorded change of approach) and `state-model` (states and
transitions). All are structural checks. The Titan Core strategy reference says
when each is worth writing.

## Reusing earlier evidence

Re-running an unchanged check wastes effort; trusting an old "passed" after the code changed is worse.
Record a check's inputs in an `evidence-freshness` manifest (`scripts/freshness.py record --root DIR PATH...`
prints sha256 fingerprints; add the commit and the acceptance-contract version if you have them). Then
`scripts/freshness.py check MANIFEST --root DIR` sorts each result:

- **current**: the recorded inputs are unchanged. You may reuse the result if its scope, method and
  environment still apply; judge that, the tool cannot.
- **potentially_stale**: an input changed or vanished, or the commit or contract version differs. Review
  or re-verify; the change may not matter, and it may.
- **superseded**, **unsupported** (not a passed result with a method), **unknown_freshness** (no
  fingerprints): do not rely on it.

Re-verify when relevant code, a dependent interface, configuration, a dependency, a requirement or the
test or acceptance contract changed. Keep the original record; add a new entry and set `superseded_by`.

## Do the records agree?

`python3 scripts/consistency.py --plan P --requirements R --evidence E --handoff H` (any two or more)
reports contradictions: a done task whose requirement is not verified, a "verified" requirement without a
passed criterion, `completed_verified` with a required criterion not passed, a handoff that says
`complete` while a MUST requirement or task is open. Agreeing records are not proof the work is correct.

## Delta handoffs

When updating an earlier handoff, add `delta`: `base` (the earlier artifact) plus only what changed:
`changed`, `still_valid`, `stale_evidence`, `added_requirements`, `changed_requirements`. Point at stable
artifacts instead of copying them. `status` may be `in_progress`, `blocked` or `complete`.
