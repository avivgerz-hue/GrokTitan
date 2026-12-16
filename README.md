# GrokTitan

**Same model. Greater power.**

GrokTitan is an independent, open-source enhancement framework for **Grok Build**
and **Grok Bot**. Its goal is better UI/UX, better engineering, less wasted usage
and honest, evidence-backed results, by changing *how* the agent works rather
than by piling more instructions into its context.

> **Status: pre-alpha (Milestone 04).** Titan Core, its deterministic tools and five
> sibling skills exist: Design, Engineering, Verify, Research and Product. Flux,
> Memory and Workflow are planned. **No benchmark has been run and nothing has been runtime-verified on
> Grok, so this project makes no performance claims.** See [ROADMAP.md](ROADMAP.md).
>
> GrokTitan is a community project. It is not affiliated with, endorsed by or
> supported by xAI / SpaceXSI.

## What it does today

| Component | What it is | Status |
|---|---|---|
| `skills/groktitan/` | **Titan Core** (Agent Skills format). It classifies the task into one of 16 categories, selects the minimum capability set, and picks an **ECO / BALANCED / APEX** workflow profile. It verifies with checks that can fail, degrades gracefully when tools are missing, and ends with an explicit completion status | Implemented (M02), unbenchmarked |
| `skills/titan-design/` | **Titan Design**, a sibling skill that Core routes to for UI work. Mode-based loading (6 modes, 6 facets), art-direction brief with a concrete visual thesis, 12 archetypes, 31 contextual anti-patterns, 10 type strategies, evidence-typed critique and bounded refinement. Scripts: WCAG contrast, brief/issue validators, token scan (Python stdlib) and an optional local-only layout probe (Node + Playwright). See [docs/titan-design.md](docs/titan-design.md) | Implemented (M03), experimental, unbenchmarked |
| `skills/titan-engineering/` | **Titan Engineering**: repository understanding, ten sized workflows (small fix to production readiness), complete-application rules with honest implementation labels, decision records, implementation and integration craft, a 12-step debugging loop with classified outcomes, refactoring, measurement-first performance. Script: bounded, read-only `repo_inventory.py`. See [docs/titan-engineering.md](docs/titan-engineering.md) | Implemented (M04), unbenchmarked |
| `skills/titan-verify/` | **Titan Verify**: acceptance contracts (Given/When/Then, no silent weakening), test selection, evidence typed by gate, six result values, false-completion review. Script: `artifacts.py`, the shared validator for six record types. Core keeps the quality governor. See [docs/titan-verify.md](docs/titan-verify.md) and [docs/verification-evidence.md](docs/verification-evidence.md) | Implemented (M04), unbenchmarked |
| `skills/titan-research/` | **Titan Research**: source hierarchy, version-pinned API and dependency verification, research records with stated confidence. See [docs/titan-research.md](docs/titan-research.md) | Implemented (M04), unbenchmarked |
| `skills/titan-product/` | **Titan Product**: compact brief, essential/important/optional/out-of-scope priorities, complete journeys. See [docs/titan-product.md](docs/titan-product.md) | Implemented (M04), unbenchmarked |
| `benchmarks/tasks/design-*` | Six design benchmark tasks (A–F) with synthetic fixtures and a functional acceptance script for the redesign task | Specs only; **not run** |
| `benchmarks/tasks/eng-*` | Eight engineering tasks (A–H) with starting code, frozen hash-checked acceptance suites and maintainer-only reference solutions. See [docs/engineering-benchmarks.md](docs/engineering-benchmarks.md) | Self-checked; **not run against any agent** |
| `skills/groktitan/registry.json` | Capability registry: 9 capability families (6 implemented, 3 planned contracts), categories, conditions, checks, platforms | Implemented, validated |
| `tools/route.py` | Deterministic router from structured task metadata, with rationale | Implemented, tested (38 simulated fixtures) |
| `tools/titan_registry.py`, `tools/context_audit.py`, `tools/validate_record.py`, `tools/validate_skills.py` | Validators: registry (including dependency cycles), context cost (estimates), execution records and acceptance criteria, skill spec and safety | Implemented, tested |
| `docs/research/` | Research on Grok's extension surfaces, competitors, licensing and the evidence base | Done (M01) |

The profiles are **workflow policies for the agent**. They do not change Grok's
model, reasoning settings or usage limits.

## Planned (not yet available)

Titan Flux, Memory and Workflow packs (only their registry contracts exist), a
transparent installer, Grok Bot adaptation, and a paired benchmark
against stock Grok. Priorities and sequence are in
[ROADMAP.md](ROADMAP.md).

## Try the draft skill (manual install)

The paths below come from the official Grok Build docs (inspected 2026-12-16).
**They have not yet been verified at runtime by this project.** See
[COMPATIBILITY.md](COMPATIBILITY.md).

```bash
# Grok Build Terminal UI, project scope
mkdir -p .grok/skills && cp -R /path/to/GrokTitan/skills/* .grok/skills/
```

```bash
# Grok Build Agents Window, project scope
mkdir -p .agents/skills && cp -R /path/to/GrokTitan/skills/* .agents/skills/
# For Cloud Agents, commit the folder under the target repo's .cursor/skills/ instead
```

```bash
# Both local Build surfaces, user scope
mkdir -p ~/.agents/skills && cp -R /path/to/GrokTitan/skills/* ~/.agents/skills/
```

This copies all six skill folders (`groktitan`, `titan-design`, `titan-engineering`,
`titan-verify`, `titan-research`, `titan-product`). Copy only the ones you want;
Core falls back to short craft notes for any that are missing. To remove them,
delete the copied folders. Each skill activates when the agent judges it relevant,
or explicitly by name (for example `/groktitan` or `/titan-engineering`). Each
specialist skill also works alone, without Core's routing. Its layout probe is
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
python3 skills/titan-engineering/scripts/repo_inventory.py . --max-files 2000
```

```bash
python3 skills/titan-verify/scripts/artifacts.py evidence record.json
```

```bash
python3 benchmarks/run_acceptance.py eng-b-bugfix-billing /path/to/workdir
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
- Specialist skills: [Design](docs/titan-design.md) · [Engineering](docs/titan-engineering.md) ·
  [Verify](docs/titan-verify.md) · [Research](docs/titan-research.md) · [Product](docs/titan-product.md) ·
  [coordination](docs/capability-coordination.md) · [evidence contract](docs/verification-evidence.md)
- [Benchmark methodology](docs/benchmark-methodology.md) · [engineering benchmarks](docs/engineering-benchmarks.md)
- [Security architecture](docs/security-architecture.md) · [SECURITY.md](SECURITY.md)
- Research: [Grok ecosystem](docs/research/grok-ecosystem.md) ·
  [Compatibility matrix](docs/research/compatibility-matrix.md) ·
  [Competitive analysis](docs/research/competitive-analysis.md) ·
  [Opportunities](docs/research/technical-opportunities.md) ·
  [Licensing](docs/research/licensing.md) ·
  [Evidence](docs/research/evidence-and-methodology.md) ·
  [Engineering research](docs/research/engineering-research.md)

## License

MIT for original project material ([LICENSE](LICENSE)). Third-party material, if any
is ever included, is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
