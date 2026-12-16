# Architecture decision records

Format: context → decision → alternatives → trade-offs → status. Evidence IDs (A1,
B1, …) refer to [`research/evidence-and-methodology.md`](research/evidence-and-methodology.md).

## ADR-001: Agent Skills format with spec-only frontmatter

- **Context:** Both Grok Build surfaces read `SKILL.md` folders but differ on extension
  fields. The reference validator rejects non-spec fields.
- **Decision:** Shipped skills use only `name`, `description`, `license`,
  `compatibility` and `metadata` (string values). Enforced by `tests/` in strict mode.
- **Alternatives:** Use `paths`, `when-to-use` and `disable-model-invocation` for finer
  Grok control.
- **Trade-offs:** We lose surface-specific scoping and gain one artifact that
  validates everywhere. Extensions can be added per surface by a future installer.
- **Status:** Accepted.

## ADR-002: One canonical source, per-surface installation

- **Context:** Discovery directories differ (`.grok/skills`, `.agents/skills`,
  `.cursor/skills`). `~/.agents/skills` is the only documented common user directory and
  is not synced to Cloud Agents.
- **Decision:** Keep the source in `skills/`. Install by copying or linking into the
  surface's directory. A future installer must list and confirm every path it writes and
  support uninstall.
- **Alternatives:** Commit the skill under `.cursor/skills` in this repository; ship a Grok
  Build plugin (`.cursor-plugin/plugin.json`).
- **Trade-offs:** The plugin format is documented for the Agents Window but the TUI manifest
  isn't, so it is deferred until runtime verification.
- **Status:** Accepted. Plugin packaging is P2.

## ADR-003: No hard dependency on hooks

- **Context:** Hook formats differ (PascalCase `.grok/hooks/*.json` against camelCase
  `.cursor/hooks.json`). Cloud Agents skip `sessionStart`. TUI project hooks need explicit
  trust. Always-on injection raises cost (A2) and over-triggers.
- **Decision:** Core value must come from the skill alone. Hooks may later offer
  opt-in deterministic checks (for example post-edit UI checks), shipped separately per
  surface.
- **Status:** Accepted.

## ADR-004: Consolidate nine proposed modules into one router skill with on-demand packs

- **Context:** A1 (focused skills with 2–3 modules beat comprehensive docs), A3 (skills
  are sometimes not loaded), and each extra skill adds an always-loaded description.
- **Decision:** One skill, `groktitan`. Flux and the Verify contract are merged into Core.
  Design and Engineering become reference packs that the router loads by relative path.
  Research and Product merge into a "decide" pack. Memory is a plain-file convention.
  Workflow is a Grok Bot adaptation.
- **Alternatives:** Nine independent skills (as proposed); two skills (core plus design).
- **Trade-offs:** Less granular `/titan-design` invocation. Users can say "groktitan design
  …". Re-evaluate with evals in M3; export standalone skills only if measured better.
- **Status:** Accepted, provisional on M3 evidence.

## ADR-005: Minimal repository skeleton

- **Decision:** Create directories only when they hold real content. `core/`,
  `adapters/`, `examples/` and `website/` were not created.
- **Trade-off:** The structure looks less "complete", but there is no misleading
  scaffolding.
- **Status:** Accepted.

## ADR-006: Evidence-gated refinement with round caps

- **Context:** C1/C2: intrinsic self-correction is unreliable; external feedback works.
- **Decision:** A refinement round requires a new failing signal (a test, tool, render or
  explicit requirement). Caps: ECO 1, BALANCED 2, APEX 3. No identical re-checks.
- **Status:** Accepted.

## ADR-007: Profiles are behavioural policies

- **Decision:** ECO, BALANCED and APEX are described only as workflow policies. They are
  never presented as model, reasoning or provider settings.
- **Status:** Accepted.

## ADR-008: Standard-library tooling

- **Decision:** Tools are Python 3.10+ standard library only (unittest, no PyYAML). No
  database, server, network access or paid API.
- **Trade-off:** The frontmatter parser supports a YAML subset (documented in the tool's
  docstring) and fails loudly on anything else.
- **Status:** Accepted.

## ADR-009: Benchmark before claims

- **Decision:** README and docs make no performance claims until the paired benchmark
  (`docs/benchmark-methodology.md`) has produced results. Negative results are
  published.
- **Status:** Accepted.

## Rejected concepts

| Concept | Reason |
|---|---|
| "Use the skill if there is a 1% chance" coercion | Over-triggering, cost (A2); the validator warns on it |
| Session-start injection of the full framework | Cost; not available in Cloud Agents |
| Command-rewriting output compression | Hides information; binary dependency; licensing (BUSL) |
| Numeric design scores | No external raters; false precision |
| Mandatory multi-agent debate or review | No evidence of benefit for routine tasks; cost |
