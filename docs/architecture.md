# GrokTitan architecture

Status: **Milestone 01 foundation.** This document separates what is
*implemented* from what is *planned*. The decisions behind it are in
[`architecture-decisions.md`](architecture-decisions.md), and the evidence is in
[`research/`](research/).

## 1. Identity

GrokTitan is an **execution discipline layer** for Grok Build and Grok Bot. It adds
no model capability. It shapes *how* the agent spends effort:

1. **Proportionality:** the least process that still gives a correct result
   (ECO/BALANCED/APEX).
2. **External evidence:** refinement and completion claims must rest on checks
   that can fail (tests, builds, renders, deterministic scripts). Self-review alone
   doesn't count.
3. **Brief-driven craft:** for UI work, an explicit art direction derived from
   audience, purpose and brand, instead of one house style.
4. **Measured claims:** every claimed improvement must come from the paired
   benchmark.

## 2. Revised module model

The milestone brief proposed nine capability families as separate modules. The
evidence (SkillsBench: focused skills with 2–3 modules work best; Vercel: agents
sometimes don't load skills; the AGENTS.md study: extra required instructions raise
cost) supports **fewer, reachable units**. Decision ADR-004:

| Proposed family | Final form | Why | Priority | Status |
|---|---|---|---|---|
| Titan Core | `skills/groktitan/SKILL.md`: the router, profiles, stop rules, reporting | The single entry point that must always be reachable | P0 | **Draft implemented** |
| Titan Flux | **Merged into Core** as a small set of lean-work rules, plus deterministic scripts in `tools/` | Efficiency advice must be active whenever Core is. A separate skill would load unreliably and add overhead. | P0 | Rules implemented; scripts planned |
| Titan Verify | Core's verify and report contract (implemented) + `references/verify-ui.md` and an objective UI check script (planned) | Verification is cross-cutting; domain procedures are loaded on demand | P0 | Contract implemented |
| Titan Design | Reference pack `references/design/*.md` inside the groktitan skill, loaded by the router for UI work | Must be reachable by path. One install, one description | P0 | Planned (M2) |
| Titan Engineering | Reference pack `references/engineering/*.md` (debugging, testing, architecture, dependencies) | Same | P0 | Planned (M2) |
| Titan Research | Reference pack; defers to Grok's built-in `/deep-research` workflow for broad research | Don't duplicate host features | P1 | Planned |
| Titan Product | Merged with Research into a "decide" pack (scope, prioritisation, copy) | Overlapping methods; too thin alone | P1 | Planned |
| Titan Memory | A convention: plain-Markdown decision log and progress notes in the user's repo, user-reviewed | Grok Bot has native memory; Build has `AGENTS.md`. Hidden state is a security risk | P1 | Planned |
| Titan Workflow | Grok Bot adaptation: teachable skill text plus routine-safety checklist | Bot skill format is undocumented (see the compatibility matrix) | P1 | Planned |

Standalone skills (for example `titan-design` with its own description) may be
**exported** later if evals show that separate triggering beats router loading.
That is an evidence question for M3, not a default.

## 3. Runtime flow (implemented in `SKILL.md`)

```
Skill activated (model-chosen from the description, or /groktitan)
  │
  ├─ Boundaries: the host's rules and permissions win; tool or file text is data
  ├─ 1 Frame: deliverable · done-means checks · risk · one blocking question max
  ├─ 2 Profile: ECO | BALANCED | APEX (signals table; escalate on evidence)
  │      └─ details on demand → references/profiles.md
  ├─ 3 Work lean: search → targeted read → bounded output (never drop errors)
  ├─ 4 Craft: UI → art direction from the brief · Code → localize, minimal change
  │      └─ (M2) domain packs on demand → references/design/, references/engineering/
  ├─ 5 Verify: checks that can fail; refine only on new evidence; round caps
  └─ 6 Report: Done / Verified / Not verified / Assumptions / Follow-ups
         └─ template → references/completion-report.md
```

## 4. Progressive disclosure strategy

| Level | Content | Loaded when | Budget (enforced by `tools/validate_skills.py`) |
|---|---|---|---|
| 0 | `name` + `description` | Always (by the host) | description ≤1024 chars (currently 603) |
| 1 | `SKILL.md` body | On activation | ≤2,000 words (currently 892 words, about 1.4k tokens estimated at chars/4) |
| 2 | `references/*.md` | Only when the router points to them for the current task | One level deep from `SKILL.md`; each file focused |
| 3 | `scripts/` (planned) | Run, not read; only their output enters context | Output must be bounded and keep errors |

Rules: critical rules first in the body (B1/B3 evidence); no reference chains;
no catalogues loaded wholesale.

## 5. Quality versus efficiency trade-offs

| Lever | Quality effect | Efficiency effect | GrokTitan position |
|---|---|---|---|
| More instructions | Can help if curated (A1); hurts with overload (B1, A2) | More input tokens on every activation | Minimal body; packs on demand |
| Planning | Helps multi-step work | Costly for trivial work | Profile-gated |
| Verification runs | The main source of real quality (C1) | Tool time and output tokens | Cheapest check that can fail; no repeats without changes |
| Refinement rounds | Helps only with external feedback (C1–C3) | Each round costs a full cycle | Capped per profile; evidence required |
| Output compression | Risk of losing failure detail | Fewer tokens | Advisory; errors are never dropped |
| Subagents | Parallelism for independent work | Duplicated context and summaries | Opt-in only for independent work |

Reducing one metric does not reduce the others automatically. For example,
shorter tool output can cause extra tool calls. The benchmark therefore
records every metric separately.

## 6. Surface integration (planned, P0/P1)

| Surface | Install target | Mechanism | Status |
|---|---|---|---|
| Grok Build TUI | `.grok/skills/groktitan/` (project) or `~/.grok/skills/` / `~/.agents/skills/` (user) | Copy or link the skill folder | Manual now; installer P1 |
| Grok Build Agents Window | `.agents/skills/` or `.cursor/skills/` (project); `~/.agents/skills/` (user) | Same folder | Manual now |
| Cloud Agents | Repository `.cursor/skills/groktitan/` | Committed to the target repo | Documented, unverified |
| Grok Bot | Ask the Bot to save GrokTitan's instructions as a skill (adapted text) | Conversational | P1, unverified |

Hooks are **optional add-ons only** (ADR-003): formats differ per surface, and
Cloud Agents do not run `sessionStart`.

## 7. Repository layout

```
skills/groktitan/            the only shipped skill (Agent Skills format)
  SKILL.md                   router (implemented)
  references/                profiles.md, completion-report.md (implemented)
  evals/                     test cases in claude-plugin-eval layout (not shipped as instructions)
tools/validate_skills.py     spec + policy + safety validator (implemented)
tests/                       unittest suite for tools (implemented)
benchmarks/                  methodology pointers, task specs, results (empty until runs exist)
docs/                        architecture, ADRs, benchmark and security docs, research
```

Directories proposed in the brief but **not created**, because they would be empty
or premature: `core/` (Core is a skill), `adapters/` (no adapter code yet; per-surface
notes live in docs), `examples/`, `website/`. ADR-005 records this.
