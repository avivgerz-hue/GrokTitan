# Titan Workflow

`skills/titan-workflow/` covers non-code deliverables and repeatable procedures:
documents, reports, data transformations and step-by-step workflows, through
the lifecycle Understand → Prepare → Plan → Execute → Validate → Deliver → Reuse.

| Part | Kind | Status |
|---|---|---|
| `SKILL.md` (≈600 words): lifecycle, consequential actions, reuse | Behavioural instruction | Implemented (M05), unbenchmarked on Grok |
| `references/documents.md`, `data.md`, `contracts.md` | Reference knowledge | Implemented |
| `data/workflows/*.json`: research report, CSV cleanup, document creation, project handoff, development verification | Example contracts | Implemented, validated |
| `scripts/workflow.py` (`validate`, `profile-csv`) | Deterministic tool | Implemented, tested (F6) |
| Scheduling, sending, publishing, purchasing, running stored steps | — | Not implemented, by design (ADR-022) |

## Modes

`document` (documents), `report` (documents, data), `data` (data), `procedure`
(contracts). Facets: `reuse` adds contracts; `tables` adds data.

## Workflow contracts

A contract (`"schema": "groktitan-workflow/1"`, documented once in
`references/contracts.md`) describes inputs, outputs, steps, checks and
permissions in data. It is **not executable**: steps use a fixed operation
vocabulary and a contract carries no commands. Consequential operations (`overwrite_file`,
`delete`, `send_message`, `publish`, `purchase`, `schedule`, `external_api`) are valid only with
`requires_approval: true` and the `user_approval` permission, and the agent asks
the user at that step every time. `workflow.py validate` also warns on
command-like text and on a contract that claims a platform is verified.

## CSV profiling

`workflow.py profile-csv FILE [--key COL]` sniffs the delimiter and reports, per
column, inferred type, missing values and numeric sums; formula-like cells
(spreadsheet injection risk; negative numbers excluded); duplicate rows and
keys; and ragged rows. It changes nothing.

## Portability

Contracts and the CSV profiler need only Python 3. Whether Grok Bot can load
these files as a skill is unverified: no documented SKILL.md import for Grok Bot
was found, so the registry lists Bot as unverified and nothing here relies on it.
