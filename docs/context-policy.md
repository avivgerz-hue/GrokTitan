# Context policy

Additional instructions are not free. Curated, focused skills help, but
self-generated or bloated ones don't, and required-reading files raise cost
(SkillsBench arXiv:2602.12670; the AGENTS.md evaluation arXiv:2602.11988;
instruction-following decay in IFScale arXiv:2507.11538; see
`research/evidence-and-methodology.md`). Titan Core therefore loads in levels.

| Level | Content | Loaded | Budget |
|---|---|---|---|
| L0 | `description` frontmatter | Always, by the host's skill list | ≤1024 chars (spec) |
| L1 | `SKILL.md` body | On activation | soft 1,500 words (audit warning), hard 2,000 (validator) |
| L2 | Routed entry points and mode `core` files (+ facets above ECO) | At routing time | ≤ about 1,200 words each (audit warning) |
| L3 | On demand: mode `deep` files, Core's situational references (routing, profiles, recovery, platforms, quality governor, completion report) | Only when the step needs them | same |
| L4 | Scripts, logs, records | Executed, not read; only bounded output enters context | Output keeps errors in full |

Progressive Disclosure 2.0 (ADR-020) moved depth out of preloading: `deep` files and
`on_demand` references are listed but never loaded up front, at any profile.
`tools/context_plan.py` measures the planned initial and expanded load per route;
[context-efficiency-report.md](context-efficiency-report.md) has the M04 → M05 audit.

## Rules

- One level deep: every reference sits directly under `references/`, and `SKILL.md`
  links each one. References may *name* a sibling (for example, the completion report
  names the quality governor), but no task requires following a chain of files.
- No duplicate prose: the audit flags lines of 8+ words repeated across files.
  Tables are exempt, because the routing tables are intentionally mirrored and
  covered by tests.
- No links to planned modules: the audit fails on a link into a
  `planned_references` path.
- No orphans: every file is either routed in the registry or linked from
  another file.
- Efficiency never removes errors, warnings, failures or security-relevant
  information.

## Context audit

```bash
python3 tools/context_audit.py          # human-readable
```

```bash
python3 tools/context_audit.py --json
```

The audit reports per-file bytes, words and **estimated** tokens (characters ÷ 4).
This is a heuristic and not a provider token count. Actual usage must come from
the host (for example the Grok Build SDK `TokenUsage`) and is recorded only in
benchmark results.

Result at the end of M02 (estimates):

| Level | Files | Words | Est. tokens |
|---|---|---|---|
| L0 | 1 | 102 | ~168 |
| L1 | 1 | 1,291 | ~2,104 |
| L2 | 2 | 1,354 | ~2,145 |
| L3 | 4 | 2,689 | ~4,099 |

Upfront load on activation: ECO ~2.3k, BALANCED and APEX ~4.4k estimated tokens.
L3 files load only when needed. `registry.json` (~5.2k) is data for tools and is
not meant to be read by the agent during a task.
