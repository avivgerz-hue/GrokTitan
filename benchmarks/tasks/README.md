# Benchmark tasks

Phase-1 suite (T1–T6) and acceptance criteria are defined in
[docs/benchmark-methodology.md §4](../../docs/benchmark-methodology.md#4-initial-suite-budget-aware).

Each task will live in `tasks/<id>-<slug>/` with:

- `task.md`: the exact prompt (identical for both arms)
- `fixture/`: starting files (copied fresh per run)
- `acceptance/`: hidden tests or check scripts, frozen before the first run
- `README.md`: what the task measures and its known limitations

## Design suite (M03)

Six design tasks exist as task specs and fixtures. **None has been run against any
agent.** Phase-1 tasks T4 and T5 in the methodology map to A and D.

| Task | Mode exercised | Starting files | Scripted acceptance |
|---|---|---|---|
| `design-a-editorial-landing` | new-surface, brand | none | probe and contrast only |
| `design-b-productivity-app` | new-surface, flows | none | probe and contrast only |
| `design-c-product-page` | new-surface, imagery, flows | `fixture/product.json` (synthetic) | probe and contrast only |
| `design-d-analytics-dashboard` | density, dataviz | `fixture/orders.csv` (synthetic, seed 7) | probe and contrast only |
| `design-e-mobile-app` | new-surface, flows | none | probe and contrast only |
| `design-f-redesign-preserve` | redesign | `fixture/index.html` (synthetic, working) | `acceptance/check_function.mjs`, 9 behaviour checks |

Each `README.md` lists functional, responsive and accessibility checks and the rubric
dimensions to score with [docs/design-evaluation.md](../../docs/design-evaluation.md).
Subjective dimensions need blinded human reviewers; no automated score replaces them.

## Engineering suite (M04)

Eight engineering tasks with starting code, frozen acceptance suites and
maintainer-only reference solutions. **None has been run against any agent.**
Methodology: [docs/engineering-benchmarks.md](../../docs/engineering-benchmarks.md).

| Task | Measures | Fixture (labelled) | Acceptance | Initial result (verified) |
|---|---|---|---|---|
| `eng-a-feature-low-stock` | contained feature | working, feature missing | 8 tests | 6 fail |
| `eng-b-bugfix-billing` | root-cause bug | off-by-one tiers, float money | 9 tests | 6 fail |
| `eng-c-refactor-report` | safe refactor | correct, 57-line function | 7 tests, 15 golden cases | 2 fail (structure) |
| `eng-d-app-tasks` | complete app | stub with fake `list` | 8 journeys | 8 fail |
| `eng-e-api-client` | API contract, local mock | first page only | 9 tests, 127.0.0.1 mock | 8 fail |
| `eng-f-regression-duration` | regression prevention | `=` instead of `+=` | 5 tests (runs the agent's tests on the original) | 4 fail |
| `eng-g-performance-dedupe` | measured performance | O(n²) | 4 tests, ≥5× relative to original | 1 fails (speed) |
| `eng-h-product-library` | product completeness | 8 labelled gaps | 9 journeys | 9 fail |

Each `reference/` overlay passes its suite (verified; `tests/test_engineering_benchmarks.py`).
Agents get `task.md` plus a copy of `fixture/` only; prompts contain no GrokTitan
hints. Tools:

```bash
python3 benchmarks/make_workdir.py eng-b-bugfix-billing /tmp/run-b       # fresh fixture copy
python3 benchmarks/run_acceptance.py eng-b-bugfix-billing /tmp/run-b --candidate-code-acknowledged   # frozen suite; agent output is candidate code, run it only in a disposable isolated place
```

`run_acceptance.py` refuses to run when an acceptance file differs from
`acceptance-manifest.json` (SHA-256), so a weakened suite is caught.

Synthetic diagnostic fixtures that test the tools, not agents, live in
`benchmarks/fixtures/` (`defective-storefront` with ten labelled defects D1–D10 and
`expected.json`, and the `clean-page` control).
