# Resource measurement

Distinguish these quantities. Reducing one does not imply reducing another.

| Quantity | M07 status |
|---|---|
| Characters and estimated tokens of files a planner would load (characters / 4) | measured locally, deterministic |
| Output size of a compaction tool before and after, and whether material lines survive | measured locally on synthetic fixtures |
| Count of files and bytes in a built package | measured locally |
| Provider-reported input and output tokens | Reported by the host where available |
| Tool-call count, wall-clock time of a model run | **NOT MEASURED** |
| Subscription allowance consumed, request counts, money | **NOT MEASURED** |

Estimated tokens are not a tokenizer count. The "hypothetical eager" configuration (every skill and reference loaded up front) is a reference point computed by the planner. It is not how stock Grok behaves; whether Grok loads skills lazily is a documented design (progressive disclosure) that has not been observed here.

Do not claim token, cost or subscription savings from these numbers. Those claims are registered as UNVERIFIED (`token-savings`, `subscription-savings`).

To measure live usage later, record only what the host displays, per run, in a result record (`measurements` with null for anything not shown). Never infer usage.

## Statistics and timing (M10)

`analysis.describe` reports quartiles and p90 only from 20 observations, requires a pre-declared exclusion rule and reports exclusions. Local tool timings are in `benchmarks/results/local-measurements/tool-performance-m10.json` (script speed, not model speed; not asserted in tests).
