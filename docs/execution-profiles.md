# Execution profiles

ECO, BALANCED (the default) and APEX are **behavioural policies for the agent**.
They do not select a model, a reasoning mode or a provider setting, and they
never bypass usage limits (ADR-007).

| | ECO | BALANCED | APEX |
|---|---|---|---|
| Planning | none | short ordered plan when there are several steps | written plan and acceptance criteria before editing |
| Context | files the change touches | search, then relevant files | map the affected area; official docs for uncertain APIs |
| Checks | required only (recommended → optional) | required + recommended | required + recommended + edge cases |
| Quality refinement passes | 0 | 1 focused | up to 2; +1 only for a concrete blocking issue |
| Failure fixing | recovery policy (all profiles) | same | same |
| References loaded upfront | none beyond `SKILL.md` | Verify (`quality-governor.md`, `completion-report.md`) | same as BALANCED |
| Execution record | not needed | compact, in the report | compact, in the report |

## Selection algorithm

The same algorithm is implemented in `tools/route.py:select_profile` and
described in `references/routing.md` section 4.

1. Category `question` → ECO. Otherwise complexity small/moderate/substantial →
   ECO/BALANCED/APEX; if complexity is unknown, use the category default
   (`base_profile`).
2. High risk: raise one level, with a floor of BALANCED.
3. High uncertainty: ECO → BALANCED.
4. Premium quality bar → APEX.
5. Limited budget: lower one level, but never below the risk floor.
6. A user-named profile wins. Required checks are kept; if it is below the risk
   floor, a note says so.

## Why refinement is budgeted, not looped

Self-correction without external feedback is unreliable (Huang et al. 2023,
arXiv:2310.01798; Kamoi et al. 2024, arXiv:2406.01297; see
`research/evidence-and-methodology.md`). Titan Core therefore separates two
things:

- **Fixing failures** of required checks, under the recovery policy (all
  profiles).
- **Optional quality passes**, which must target a defect that a check, render
  or test found. The budget is 0 / 1 / 2.

A pass that finds nothing concrete ends refinement early. ADR-010 supersedes the
M01 round caps of 1/2/3.

## Evidence status

The specific budgets (0/1/2) and thresholds are **design choices, not measured
optima**. The M04 benchmark is where they get tested.
