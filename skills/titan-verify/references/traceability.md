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
