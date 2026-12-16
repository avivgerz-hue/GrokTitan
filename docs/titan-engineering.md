# Titan Engineering

`skills/titan-engineering/` is a sibling skill that Titan Core routes to for code
changes. It covers how to understand a repository, size the process to the task,
make proportionate architecture decisions, build working software rather than demos,
debug from evidence, refactor safely, optimise only after measuring, and state
production readiness precisely.

## What kind of thing each part is

| Part | Kind | Status |
|---|---|---|
| `SKILL.md` (≈1,060 words): modes, facets, process sizes, implementation labels, debugging loop summary | Behavioural instruction | Implemented; effect on outcomes unmeasured |
| `references/` (10 files, 390–670 words each) | Reference knowledge, loaded per mode | Implemented |
| `data/reference-index.json` | Loading map (mode → files, facet → files) | Implemented; tests keep it in sync with `SKILL.md` |
| `scripts/repo_inventory.py` | Deterministic software (standard library) | Implemented, tested |
| ADR and debugging records | Validated by `titan-verify/scripts/artifacts.py` | Implemented, tested |
| Benchmarks `eng-a` … `eng-h` | Benchmark fixtures | Built and self-checked; **not run against any agent** |
| Grok discovering and following the sibling skill | Unverified runtime assumption | Not verified on Grok |

## Modes and loading

One mode per task, plus facets that apply. ECO loads only the mode's core files;
BALANCED and APEX add facet files. A mode's `deep` files are on demand at every
profile (ADR-020): the agent reads one when the decision it covers comes up. A
small fix loads no reference at all.

| Mode | Core references | Deep, on demand |
|---|---|---|
| small-fix | none | implementation |
| feature | implementation | workflows, architecture |
| bugfix | debugging | implementation |
| refactor | refactoring | architecture |
| new-app | applications, architecture | workflows, implementation, production |
| app-redesign | workflows, refactoring | applications |
| integration | integration | production |
| performance | performance | workflows |
| architecture | architecture | production |
| production | production | integration |

Facets: `unfamiliar-repo` → repository, `data` → integration, `decision` →
architecture, `security` → production.

## Workflows A–J

`references/workflows.md` sizes ten workflows: small fix, feature, bugfix, refactor,
new app, redesign of an existing app, API integration, performance, architecture
and production readiness. Each one lists what to confirm first, the smallest
complete path, and what evidence closes it. A small fix has no plan and no record.

## Repository inventory

```bash
python3 skills/titan-engineering/scripts/repo_inventory.py PROJECT_DIR [--json] [--max-files N] [--max-depth N]
```

It reports manifests, lockfiles, declared scripts (as data, never run), test
locations, config and CI files, instruction files, entry-point *candidates* and a
language breakdown. Boundaries (tested in `tests/test_titan_engineering.py`):

- It works only under the root you pass, and refuses `/` and your home directory.
- It never follows symbolic links; it only counts them.
- It never opens files that look like secrets (`.env*`, keys, `.npmrc`, `.netrc`,
  credential stores, `*.tfstate`); it reports only how many it skipped.
- It skips dependency, build and VCS directories, and is bounded by
  `--max-files` (5,000) and `--max-depth` (8).
- It reads only small manifests (≤256 KiB), parses them as data, and makes no
  writes, network calls or executions.

Its output separates facts (files that exist) from inferences (candidate entry
points). The skill asks the agent to keep that distinction in its own notes.

## Honest implementation labels

Every user-visible part of an application is reported as `functional`,
`prototype`, `mock`, `unimplemented` or `verified live`. A button that does nothing
is `unimplemented`, not a feature. Benchmark `eng-h` tests this with a deliberately
fake "renew" command.

## Debugging

A 12-step evidence loop (`references/debugging.md`): symptom, reproduce, expected
vs actual, recent changes, localize, hypotheses (two or three), discriminate with a
cheap observation, cause, fix the cause, confirm with the original reproduction,
regression test, report. The outcome is
classified as `confirmed_root_cause`, `probable_cause`, `unverified_hypothesis` or
`workaround`. A failed approach is never repeated unchanged; after three failures
the agent reports the blocker. `artifacts.py debug` enforces these rules on a record.
