# GrokTitan

**Same model. Greater power.**

GrokTitan is an independent, open-source enhancement framework for **Grok Build**
and **Grok Bot**. Its goal is better UI/UX, better engineering, less wasted usage
and honest, evidence-backed results, by changing *how* the agent works rather
than by piling more instructions into its context.

> **Status: pre-alpha (Milestone 01, foundation).** Only the core skill entry point
> and a skill validator exist. **No benchmark has been run yet, so this project
> makes no performance claims.** See [ROADMAP.md](ROADMAP.md).
>
> GrokTitan is a community project. It is not affiliated with, endorsed by or
> supported by xAI / SpaceXSI.

## What it does today

| Component | What it is | Status |
|---|---|---|
| `skills/groktitan/` | Core skill (Agent Skills format): frames the task, chooses an **ECO / BALANCED / APEX** workflow profile, keeps context lean, verifies with real checks, and ends with an honest completion report | Draft, unbenchmarked |
| `tools/validate_skills.py` | Standard-library validator: Agent Skills spec rules, Grok compatibility warnings, size budgets, broken links and safety lint | Implemented, tested |
| `docs/research/` | Research on Grok's extension surfaces, competitors, licensing and the evidence base | Done for M01 |

The profiles are **workflow policies for the agent**. They do not change Grok's
model, reasoning settings or usage limits.

## Planned (not yet available)

Design and engineering reference packs, an objective UI check script (contrast,
overflow, labels, focus), a transparent installer, Grok Bot adaptation, and a
paired benchmark against stock Grok. Priorities and sequence are in
[ROADMAP.md](ROADMAP.md).

## Try the draft skill (manual install)

The paths below come from the official Grok Build docs (inspected 2026-12-16).
**They have not yet been verified at runtime by this project.** See
[COMPATIBILITY.md](COMPATIBILITY.md).

```bash
# Grok Build Terminal UI, project scope
mkdir -p .grok/skills && cp -R /path/to/GrokTitan/skills/groktitan .grok/skills/
```

```bash
# Grok Build Agents Window, project scope
mkdir -p .agents/skills && cp -R /path/to/GrokTitan/skills/groktitan .agents/skills/
# For Cloud Agents, commit the folder under the target repo's .cursor/skills/ instead
```

```bash
# Both local Build surfaces, user scope
mkdir -p ~/.agents/skills && cp -R /path/to/GrokTitan/skills/groktitan ~/.agents/skills/
```

To remove it, delete the copied `groktitan` folder. The skill activates when the agent
judges it relevant, or explicitly with `/groktitan`.

## Develop

```bash
python3 tools/validate_skills.py          # validate skills/*
```

```bash
python3 -m unittest discover -s tests -v  # run the test suite
```

Requires Python 3.10+. No third-party dependencies.

## Documentation

- [Architecture](docs/architecture.md) · [Decisions](docs/architecture-decisions.md)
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
