# GrokTitan

**Same model. Greater power.**

GrokTitan is an independent, open-source enhancement framework for **Grok Build**
and **Grok Bot**. Its goal is better UI/UX, better engineering, less wasted usage
and honest, evidence-backed results, by changing *how* the agent works rather
than by piling more instructions into its context.

> **Status: pre-alpha (Milestone 09).** Titan Core, its deterministic tools and eight
> sibling skills exist: Design, Engineering, Verify, Research, Product, Flux, Memory and
> Workflow. **No agent benchmark has been run and nothing has been runtime-verified on
> Grok, so this project makes no performance claims.** Context figures are static
> estimates (characters / 4) of what the routing asks a host to load; see
> [docs/context-efficiency-report.md](docs/context-efficiency-report.md). See [ROADMAP.md](ROADMAP.md).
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
| `skills/titan-flux/` | **Titan Flux**: staged context loading (levels L0–L4), honest tool-output compaction, reuse only while inputs are unchanged, scripts for rule-based work, verification timing. Script: `compact_output.py` (reads existing output, never runs commands). Never controls or evades provider limits. See [docs/titan-flux.md](docs/titan-flux.md) | Implemented (M05), unbenchmarked |
| `skills/titan-memory/` | **Titan Memory**: opt-in, local, reviewable project memory with sources, freshness and invalidation, and session handoffs. Script: read-only `memory.py` (validate, stale, fingerprint, list, handoff). See [docs/titan-memory.md](docs/titan-memory.md) | Implemented (M05), unbenchmarked |
| `skills/titan-workflow/` | **Titan Workflow**: lifecycle for documents, reports, data and procedures; non-executable workflow contracts with five examples; approval before any consequential action. Script: `workflow.py` (validate, profile-csv). See [docs/titan-workflow.md](docs/titan-workflow.md) | Implemented (M05), unbenchmarked |
| `tools/context_plan.py`, `benchmarks/context/` | Deterministic context planner and the before/after audit of eight routes | Implemented, tested |
| `benchmarks/efficiency/` | Deterministic efficiency fixtures F1–F6 (planning, compaction, discovery, reuse, memory freshness, CSV profiling) | Run on fixtures; **not agent runs** |
| `benchmarks/tasks/design-*` | Nine design benchmark tasks (A–I; G–I are holdout) with synthetic fixtures and a functional acceptance script for the redesign task | Specs only; **not run** |
| `benchmarks/tasks/eng-*` | Eleven engineering tasks (A–K; I–K are holdout) with starting code, frozen hash-checked acceptance suites and maintainer-only reference solutions. See [docs/engineering-benchmarks.md](docs/engineering-benchmarks.md) | Self-checked; **not run against any agent** |
| `skills/groktitan/registry.json` | Capability registry: 9 capability families, all implemented as skills, categories, conditions, checks, platforms | Implemented, validated |
| `tools/route.py` | Deterministic router from structured task metadata, with rationale | Implemented, tested (38 simulated fixtures) |
| `tools/titan_registry.py`, `tools/context_audit.py`, `tools/validate_record.py`, `tools/validate_skills.py` | Validators: registry (including dependency cycles), context cost (estimates), execution records and acceptance criteria, skill spec and safety | Implemented, tested |
| `tools/package.py`, `tools/install.py`, `tools/doctor.py`, `adapters/` | **Titan Connect**: generates the portable plugin, native Grok Build plugin (4 commands), marketplace layout, plain skills package and a Grok Bot kit; a plan-first installer with a manifest, conflict handling and uninstall; a read-only doctor with four evidence levels. See [docs/titan-connect.md](docs/titan-connect.md) | Implemented (M06), tested on synthetic folders; **not installed into or run on any Grok surface** |
| `skills/titan-verify/scripts/plan_artifacts.py`, `skills/titan-engineering/scripts/{repo_map,patterns}.py`, `skills/titan-design/scripts/static_check.py`, `tools/route.py --phases` | **Advanced capabilities (M08)**: validators for task plans, requirement traces, hand-offs, strategy changes and state models; bounded static repository map and change impact; pattern and failure-mode retrieval; source-level design checks and issue classes; deterministic strategy suggestion. All local and deterministic. See [docs/advanced-intelligence.md](docs/advanced-intelligence.md) | Implemented (M08), tested on fixtures. **No live evidence that they improve agent results** |
| `tools/context_plan.py`, `skills/titan-verify/scripts/{freshness,consistency}.py`, `tools/ref_graph.py`, `titan_eval.py routing` | **Unification (M09)**: phase and per-capability context attribution, evidence-freshness classification, cross-record consistency, delta hand-offs, reference graph, nine cross-capability routing scenarios. See [docs/unification-report.md](docs/unification-report.md) | Implemented (M09), tested. **The all-required APEX footprint did not shrink; no live evidence** |
| `tools/titan_eval.py` (`list`, `suite`, `controls`, `reproduce`, `snapshot`, `observatory`), `benchmarks/suites`, `benchmarks/controls` | **Evidence (M10)**: benchmark catalog with coverage, executable local suites, negative controls, replay records, history snapshots, hardened manual import. See [docs/comprehensive-evaluation.md](docs/comprehensive-evaluation.md) and [docs/community-evaluation.md](docs/community-evaluation.md) | Implemented (M10), tested locally. **Evaluation tooling only; not in installed packages; no live or comparative result exists** |
| `tools/titan_eval.py`, `benchmarks/harness/`, `benchmarks/suites/` | **Evaluation framework (M07)**: result records, integrity lock for 20 benchmarks, 154 synthetic scenarios, local context/compaction/package measurements, comparison and manual import tooling, claims registry. Offline and deterministic. See [docs/evaluation-framework.md](docs/evaluation-framework.md) and [docs/local-evaluation-report.md](docs/local-evaluation-report.md) | Implemented (M07), tested. **Completed with zero spend and zero live model requests; no live evidence exists** |
| `docs/research/` | Research on Grok's extension surfaces, competitors, licensing and the evidence base | Done (M01) |

The profiles are **workflow policies for the agent**. They do not change Grok's
model, reasoning settings or usage limits.

## Planned (not yet available)

A live Grok smoke test (all of S1–S10 are NOT RUN; plan in [docs/runtime-validation.md](docs/runtime-validation.md), needs your
approval of a request budget) and a paired benchmark against stock Grok. Priorities and sequence are in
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

This copies all nine skill folders (`groktitan`, `titan-design`, `titan-engineering`,
`titan-verify`, `titan-research`, `titan-product`, `titan-flux`, `titan-memory`,
`titan-workflow`). Copy only the ones you want;
Core falls back to short craft notes for any that are missing. To remove them,
delete the copied folders. Each skill activates when the agent judges it relevant,
or explicitly by name (for example `/groktitan` or `/titan-engineering`). Each
specialist skill also works alone, without Core's routing. Its layout probe is
optional and needs Node and Playwright already installed. Nothing is installed for you.

## Install

Preview, then apply (nothing is written without `--apply`; see [docs/installation/](docs/installation/manual.md)):

```bash
python3 tools/install.py plan --scope agents-project --project .
python3 tools/install.py install --scope agents-project --project . --apply
python3 tools/doctor.py check --scope agents-project --project .
```

Static validation only so far; discovery by a real Grok host is unverified.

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
python3 benchmarks/run_acceptance.py eng-b-bugfix-billing /path/to/workdir --candidate-code-acknowledged   # candidate code: only in an environment you isolate (no sandbox is provided)
```

```bash
python3 tools/context_plan.py benchmarks/context/routes.json   # planned context per route (estimates)
```

```bash
python3 benchmarks/efficiency/run.py      # efficiency fixtures F1-F6
```

```bash
python3 skills/titan-flux/scripts/compact_output.py build.log --exit-code 1
```

```bash
python3 skills/titan-memory/scripts/memory.py validate memory.json
```

```bash
python3 skills/titan-workflow/scripts/workflow.py profile-csv data.csv --key id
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
  [Flux](docs/titan-flux.md) · [Memory](docs/titan-memory.md) · [Workflow](docs/titan-workflow.md) ·
  [coordination](docs/capability-coordination.md) · [evidence contract](docs/verification-evidence.md)
- Unification (M09): [report](docs/unification-report.md) · [context benchmarking](docs/context-benchmarking.md)
- Shield (M11): [security audit](docs/security-audit.md)
- Evidence (M10): [comprehensive evaluation](docs/comprehensive-evaluation.md) · [community evaluation](docs/community-evaluation.md)
- Advanced capabilities (M08): [overview](docs/advanced-intelligence.md)
- Evaluation (M07): [framework](docs/evaluation-framework.md) · [protocol](docs/benchmark-protocol.md) · [local report](docs/local-evaluation-report.md) · [claims policy](docs/claims-policy.md) · [improvement register](docs/improvement-register.md) · [resource measurement](docs/resource-measurement.md) · [context benchmarking](docs/context-benchmarking.md) · [benchmark security](docs/benchmark-security.md) · [manual import](docs/manual-result-import.md) · [design evaluation](docs/design-evaluation.md)
- [Benchmark methodology](docs/benchmark-methodology.md) · [engineering benchmarks](docs/engineering-benchmarks.md) ·
  [context efficiency report](docs/context-efficiency-report.md)
- Titan Connect: [overview](docs/titan-connect.md) · [plugin architecture](docs/plugin-architecture.md) · [compatibility matrix](docs/compatibility-matrix.md) · [runtime validation](docs/runtime-validation.md) · [installation](docs/installation/manual.md) · [platform research](docs/research/platform-integration.md)
- [Security architecture](docs/security-architecture.md) · [SECURITY.md](SECURITY.md)
- Research: [Grok ecosystem](docs/research/grok-ecosystem.md) ·
  [Compatibility matrix](docs/research/compatibility-matrix.md) ·
  [Competitive analysis](docs/research/competitive-analysis.md) ·
  [Opportunities](docs/research/technical-opportunities.md) ·
  [Licensing](docs/research/licensing.md) ·
  [Evidence](docs/research/evidence-and-methodology.md) ·
  [Engineering research](docs/research/engineering-research.md) ·
  [Context engineering](docs/research/context-engineering.md)

## License

MIT for original project material ([LICENSE](LICENSE)). Third-party material, if any
is ever included, is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
