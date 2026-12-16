# Benchmark tasks

Planned Phase-1 suite (T1–T6) and acceptance criteria are defined in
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

Engineering tasks T1–T3 and T6 have no fixtures yet.

Synthetic diagnostic fixtures that test the tools, not agents, live in
`benchmarks/fixtures/` (`defective-storefront` with ten labelled defects D1–D10 and
`expected.json`, and the `clean-page` control).
