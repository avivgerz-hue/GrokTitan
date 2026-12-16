# GrokTitan

**Same model. Greater power.**

GrokTitan is an independent, open-source enhancement framework for **Grok Build**
and **Grok Bot**. Its goal is better UI/UX, better engineering, less wasted usage
and honest, evidence-backed results, by changing *how* the agent works rather
than by piling more instructions into its context.

> **Status: pre-alpha (Milestone 03, Titan Design).** Titan Core, its deterministic
> tools and the Titan Design skill exist. The other specialist packs (engineering and
> others) are planned. **No benchmark has been run and nothing has been runtime-verified on
> Grok, so this project makes no performance claims.** See [ROADMAP.md](ROADMAP.md).
>
> GrokTitan is a community project. It is not affiliated with, endorsed by or
> supported by xAI / SpaceXSI.

## What it does today

| Component | What it is | Status |
|---|---|---|
| `skills/groktitan/` | **Titan Core** (Agent Skills format). It classifies the task into one of 16 categories, selects the minimum capability set, and picks an **ECO / BALANCED / APEX** workflow profile. It verifies with checks that can fail, degrades gracefully when tools are missing, and ends with an explicit completion status | Implemented (M02), unbenchmarked |
| `skills/titan-design/` | **Titan Design**, a sibling skill that Core routes to for UI work. Mode-based loading (6 modes, 6 facets), art-direction brief with a concrete visual thesis, 12 archetypes, 31 contextual anti-patterns, 10 type strategies, evidence-typed critique and bounded refinement. Scripts: WCAG contrast, brief/issue validators, token scan (Python stdlib) and an optional local-only layout probe (Node + Playwright). See [docs/titan-design.md](docs/titan-design.md) | Implemented (M03), experimental, unbenchmarked |
| `benchmarks/tasks/design-*` | Six design benchmark tasks (A–F) with synthetic fixtures and a functional acceptance script for the redesign task | Specs only; **not run** |
| `skills/groktitan/registry.json` | Capability registry: 9 capability families (3 implemented, 6 planned contracts), categories, conditions, checks, platforms | Implemented, validated |
| `tools/route.py` | Deterministic router from structured task metadata, with rationale | Implemented, tested (38 simulated fixtures) |
| `tools/titan_registry.py`, `tools/context_audit.py`, `tools/validate_record.py`, `tools/validate_skills.py` | Validators: registry (including dependency cycles), context cost (estimates), execution records and acceptance criteria, skill spec and safety | Implemented, tested |
| `docs/research/` | Research on Grok's extension surfaces, competitors, licensing and the evidence base | Done (M01) |

The profiles are **workflow policies for the agent**. They do not change Grok's
model, reasoning settings or usage limits.

## Planned (not yet available)

Titan Engineering, Flux, Research, Memory, Product and Workflow packs (only
their registry contracts exist), a transparent installer, Grok Bot adaptation, and a paired benchmark
against stock Grok. Priorities and sequence are in
[ROADMAP.md](ROADMAP.md).

## Try the draft skill (manual install)

The paths below come from the official Grok Build docs (inspected 2026-12-16).
**They have not yet been verified at runtime by this project.** See
[COMPATIBILITY.md](COMPATIBILITY.md).

```bash
# Grok Build Terminal UI, project scope
mkdir -p .grok/skills && cp -R /path/to/GrokTitan/skills/groktitan /path/to/GrokTitan/skills/titan-design .grok/skills/
```

```bash
# Grok Build Agents Window, project scope
mkdir -p .agents/skills && cp -R /path/to/GrokTitan/skills/groktitan /path/to/GrokTitan/skills/titan-design .agents/skills/
# For Cloud Agents, commit the folder under the target repo's .cursor/skills/ instead
```

```bash
# Both local Build surfaces, user scope
mkdir -p ~/.agents/skills && cp -R /path/to/GrokTitan/skills/groktitan /path/to/GrokTitan/skills/titan-design ~/.agents/skills/
```

To remove them, delete the copied `groktitan` and `titan-design` folders. Each skill
activates when the agent judges it relevant, or explicitly with `/groktitan` or
`/titan-design`. Titan Design also works alone, without Core's routing. Its layout probe is
optional and needs Node and Playwright already installed. Nothing is installed for you.

## Develop

```bash
python3 tools/validate_skills.py          # validate skills/*
```

```bash
python3 tools/titan_registry.py           # validate the capability registry
```

```bash
python3 tools/context_audit.py            # context cost per level (estimates)
```

```bash
echo '{"category":"bugfix","risk":"high"}' | python3 tools/route.py -
```

```bash
python3 skills/titan-design/scripts/design.py refs --mode new-surface --profile balanced
```

```bash
python3 skills/titan-design/scripts/contrast.py "#767676" "#ffffff"
```

```bash
node skills/titan-design/scripts/layout_probe.mjs benchmarks/fixtures/defective-storefront/index.html --viewports 390x844
```

```bash
python3 -m unittest discover -s tests -v  # run the test suite
```

Python standard library only, with no third-party dependencies. The tests pass on Python 3.11, 3.12 and 3.13; older versions are untested.

## Documentation

- [Architecture](docs/architecture.md) · [Decisions](docs/architecture-decisions.md)
- Titan Core: [overview](docs/titan-core.md) · [profiles](docs/execution-profiles.md) ·
  [registry and routing](docs/capability-registry.md) · [context policy](docs/context-policy.md) ·
  [quality governor](docs/quality-governor.md) · [platform capabilities](docs/platform-capabilities.md)
- [Benchmark methodology](docs/benchmark-methodology.md)
- [Security architecture](docs/security-architecture.md) · [SECURITY.md](SECURITY.md)
- Research: [Grok ecosystem](docs/research/grok-ecosystem.md) ·
  [Compatibility matrix](docs/research/compatibility-matrix.md) ·
  [Competitive analysis](docs/research/competitive-analysis.md) ·
  [Opportunities](docs/research/technical-opportunities.md) ·
  [Licensing](docs/research/licensing.md) ·
  [Evidence](docs/research/evidence-and-methodology.md)

## License

MIT for original project material ([LICENSE](LICENSE)). Third-party material, if any
is ever included, is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
