# Titan Product

`skills/titan-product/` adds product judgment to substantial, premium or
multi-stage work: a compact brief, prioritised scope, and complete user journeys.
Core routes to it for those tasks only, so a bug fix never loads it.

| Part | Kind | Status |
|---|---|---|
| `SKILL.md` (≈760 words): brief, priorities, journeys, completeness review, copy | Behavioural instruction | Implemented |
| `references/brief.md`, `journeys.md` | Reference knowledge | Implemented |
| Product briefs | Validated by `titan-verify/scripts/artifacts.py product-brief` | Implemented, tested |
| Benchmark `eng-h-product-library` | Benchmark fixture | Built, not run |

## Modes

`scope` (brief), `new-product` (brief, journeys), `journey-review` (journeys; APEX
adds brief). Facet `copy` adds journeys.

## The brief

The brief records the audience, where that audience description came from
(`stated_by_user`, `assumed` or `research` with a source), the problem, the core
journey (at least two steps), capabilities prioritised as essential, important,
optional or out of scope, non-goals and success signals. Personas and journeys
are hypotheses unless the user supplies research, and the brief says so.

## Journeys

A journey is complete when a user can start it, finish it, recover from mistakes,
and see the result persist. The completeness review checks empty, loading, error,
success and returning-user states. It treats a visible control that does nothing as
a defect, not as a feature.

## Shared with other skills

The product brief is the single source of truth for scope. Titan Design's
art-direction brief takes audience and purpose from it rather than restating them,
and Titan Verify derives acceptance criteria from its essential capabilities. See
[capability-coordination.md](capability-coordination.md).
