# Results

Milestone 07 was completed with zero monetary expenditure and zero live model requests. **No agent benchmark has been run: there are no Grok results here.**

| Directory | Contents | Evidence |
|---|---|---|
| `local-measurements/` | Deterministic measurements from this repository (`titan_eval.py run-local --json-out`): context sizes, compaction, package builds, fixture self-checks | A, B, C |
| `experiment-manifests/` | Manifests for planned experiments (`groktitan-experiment/1`). Empty until an authorised run is planned | pending |
| `imported-results/` | Live results supplied by an evaluator and imported with `titan_eval.py import --apply`. Labelled "supplied by the evaluator, not independently observed by GrokTitan". Empty | E, F pending |
| `evaluations/` | Human evaluation records (blinded). Empty: no genuine human ratings exist | pending |
| `reports/` | Generated comparison reports for imported results. Empty | pending |
| `artifacts/` | Artifacts referenced by imported results. Empty | pending |
| `synthetic-demo/` | Invented records that exercise the tools. Not results | C (synthetic) |
| `efficiency-m05-fixtures.json` | M05 tool results on fixed inputs | B |

Publishable evidence should eventually include the task instructions, starting fixtures, methodology, outputs, verification results, resource measurements, known limitations, failed runs and reproduction instructions. Nothing is uploaded or published by these tools. Do not add credentials, private files or private conversations.

Do not edit published results by hand, except to add errata notes. Regenerate local measurements by re-running their command and say why in the commit.
