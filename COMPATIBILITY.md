# Compatibility

Last reviewed: 2026-12-16. Full research: [docs/research/compatibility-matrix.md](docs/research/compatibility-matrix.md).

**Runtime verification:** none yet. "Documented" means the official Grok docs describe
the behaviour; GrokTitan has not yet observed it.

| Surface | GrokTitan status | Basis |
|---|---|---|
| Grok Build: Terminal UI | **Planned primary target.** The skill folder format is documented as supported (`.grok/skills/`, `~/.agents/skills/`). Unverified. | `/build/features/skills-plugins-marketplaces.md` |
| Grok Build: Agents Window | **Planned primary target.** Documented as supported (`.agents/skills/`, `.cursor/skills/`, `~/.agents/skills/`). Unverified. | `/build/agents-window/skills.md` |
| Grok Build: Cloud Agents | **Planned.** Documented route: commit to the repository's `.cursor/skills/`. `~/.agents/skills/` is not synced. Unverified. | same |
| Grok Bot | **Unverified / investigation.** Bot skills are documented as created in conversation or by demonstration; no `SKILL.md` import format is documented. | `/grok-bot/skills-routines-and-automations.md` |
| Other Agent Skills clients | Likely compatible, because frontmatter is spec-only. Untested. | agentskills.io specification |

| Feature | Status |
|---|---|
| Titan Core skill (loop, routing, profiles, quality governor, recovery, platform degradation, completion statuses) | Implemented (M02), unbenchmarked, not runtime-verified on Grok |
| Deterministic tools (registry validator, router, context audit, record validator) | Implemented and unit-tested; run locally with Python 3.10+ |
| Design / engineering / flux / research / memory / product / workflow packs | Registry contracts only (planned) |
| UI objective checks script | Planned (M03) |
| Installer | Planned (M05) |
| Hooks | Not planned before P2. Formats differ between surfaces and Cloud Agents skip `sessionStart` |
| Per-run token measurement | Available through the Grok Build SDK (documented); unavailable on Grok Bot |
| Browser and screenshots (for visual checks) | Documented for Agents Window and Cloud Agents; unknown for the TUI; Bot browser documented, screenshots unknown. Without them, visual checks are reported unsupported, with a fallback. See [docs/platform-capabilities.md](docs/platform-capabilities.md) |
