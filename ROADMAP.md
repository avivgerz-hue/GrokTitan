# Roadmap

Time-boxed to the two-day initial release. Each milestone ends with validation and
an honest status update. Nothing moves to "available" in the README until it is
implemented and tested.

## M01: Research and foundation ✅ (this milestone)

Research documents, architecture and ADRs, benchmark and security design, the core
`groktitan` skill draft, `tools/validate_skills.py` with tests, and eval cases.

## M02: P0 capability packs (day 1)

1. `references/design/` pack: art-direction procedure from the brief, type and colour
   system decisions, layout and responsive rules, accessibility minimums, subjective
   critique against the stated direction. Target ≤3 focused files.
2. `references/engineering/` pack: debugging (reproduce → hypothesis → test),
   testing seams, dependency decisions, refactoring safety. ≤3 files.
3. `references/verify-ui.md` plus a **UI check script** (Playwright when installed,
   otherwise a clear "unavailable"): WCAG contrast, horizontal overflow at
   375/768/1280px, unlabeled controls, missing focus styles, console errors. Unit tests
   on fixture HTML.
4. Router updates that point to each pack, with a validator budget check.
5. Runtime smoke test in the **Grok Build TUI** without model spend if possible
   (`grok inspect`), then **one** explicit `/groktitan` session (needs approval).

## M03: Benchmark Phase 1 (day 2, needs approval of the request budget)

1. Build fixtures T1–T6 and the SDK harness (`benchmarks/`).
2. A 2-run harness dry run, then 36 runs (6 tasks × 2 arms × 3 seeds).
3. Publish results, including negative ones. Revise the skill based on observed
   failures only.
4. Decide ADR-004 (one router vs standalone skills) on the evidence.

## M04: P1 (after the release)

- Transparent installer (dry run, path listing, uninstall) for the TUI, Agents Window and Cloud
  Agents (`.cursor/skills`).
- Grok Bot adaptation: verify how a Bot saves a provided skill; write Bot-safe
  workflow guidance (approvals, no-data and stale-data policy, idempotent retries).
- "Decide" pack (research and product), Titan Memory convention.
- Documentation site / public demo using benchmark artifacts.

## P2: Future

Opt-in per-surface hooks for deterministic checks, a Grok Build plugin manifest,
marketplace listing, extended benchmarks (more seeds, external raters, other agents),
and reporting dashboards.

## Explicitly out of scope

Usage-limit evasion, changing model or provider settings, telemetry, and bundling
third-party skills.
