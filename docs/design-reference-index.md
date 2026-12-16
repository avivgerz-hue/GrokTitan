# Design reference index

How Titan Design chooses what to load. The source of truth is
`skills/titan-design/data/reference-index.json`. Tests keep the `SKILL.md` tables
equal to it, and every reference must be reachable from it.

Retrieval is a deterministic lookup: one mode plus any facets, filtered by profile.
It uses no embeddings, vector store or keyword search. Reason: the set is small (11 files),
and a lookup is reproducible and testable.

```
python3 skills/titan-design/scripts/design.py refs --mode MODE --facets a,b --profile P [--json]
```

## Reference sizes (measured 2026-12-16 with `context_audit.py`)

| Reference | Words |
|---|---|
| art-direction | 676 |
| composition | 671 |
| typography | 468 |
| color | 533 |
| systems | 615 |
| responsive | 433 |
| accessibility | 558 |
| interaction | 434 |
| imagery | 390 |
| ux | 373 |
| critique | 746 |

`SKILL.md` body: 1,098 words (about 1,840 estimated tokens), loaded whenever the skill activates.

## Loads by mode and profile

These figures come from `design.py refs`, with facets `motion,flows` for BALANCED and
APEX. Token figures are the tool's estimate, not provider counts.

| Mode | ECO files (words) | BALANCED files | APEX files (est. tokens) |
|---|---|---|---|
| component-fix | 2 (1,173) | 4 | 4 (~3,160) |
| ui-feature | 3 (1,719) | 5 | 6 (~5,270) |
| new-surface | 7 (4,142) | 9 | 10 (~8,870) |
| redesign | 4 (2,708) | 6 | 9 (~7,980) |
| density | 3 (1,754) | 5 | 7 (~6,010) |
| critique | 1 (746) | 3 | 4 (~3,460) |

The reference files are loaded progressively: the agent opens each one at the
workflow step that needs it. So these are upper bounds per task, not what is
always loaded.

## Data files

Data files are read through `design.py` lookups, never loaded whole:

| File | Entries | Lookup |
|---|---|---|
| `archetypes.json` | 12 | `design.py archetypes --product X` (compact) or `--id` |
| `anti-patterns.json` | 31 in 6 categories | `design.py antipatterns --category C` or `--id` |
| `typography.json` | 10 | `design.py typography --id` |

## Changing the index

When you edit `reference-index.json`:
1. Update the `SKILL.md` tables to match.
2. Run `python3 skills/titan-design/scripts/design.py check-data` and the tests.
3. Re-measure this page.
