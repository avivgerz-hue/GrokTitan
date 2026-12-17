# Context benchmarking

`python3 tools/titan_eval.py context` reports, for eight representative routes, the planned initial context (files the router says to load first), the files deferred, a hypothetical eager configuration and the Milestone 04 baseline and Milestone 05 recorded values. All sizes are estimated tokens (characters / 4), reproducible from the files.

- A growth over the recorded value beyond the tolerance (5 percent) is reported with the files that changed. Shrinking is never reported as a regression.
- Two routes (apex-premium-website, apex-complete-app) are above their advisory targets. This is register entry IR-03. It is a measured fact about files, not about model behaviour.
- The numbers say what a planner would load, not what Grok actually loads or what it costs.

After changing any SKILL.md, reference or index: regenerate `benchmarks/context/after-m05.json` and `benchmarks/results/efficiency-m05-fixtures.json` and state why context grew (AGENTS.md).

## Milestone 09: measurement 3.0

`context_plan.py` reports, per route, `attribution`: unique files, chars, bytes, words and est. tokens for required and deferred files, a per-capability breakdown, de-duplicated requests and phase footprints (`first_phase`, per-phase required and conditional tokens, cumulative required). Shared-artifact and provider context are `null` (unmeasured). The "initial" figure keeps its M05 meaning (everything the route requires) so it stays comparable with `baseline-m08.json`; the first-phase figure says when files are needed, not that anything is unloaded. Results and the IR-03 diagnosis: `docs/unification-report.md`.

## Milestone 08 change

Planned initial context (estimated tokens), before (`benchmarks/context/before-m08.json`, the M05 values) and after:

| Route | Before | After |
|---|---|---|
| eco-small-correction, eco-small-bugfix | 3092 | 3119 |
| balanced-feature | 5590 | 5684 |
| balanced-bugfix | 5909 | 6003 |
| balanced-research | 6680 | 6707 |
| balanced-document | 4743 | 4770 |
| apex-premium-website | 17582 | 17752 |
| apex-complete-app | 18534 | 18704 |

Growth is at most about 1 percent. Cause: one pointer sentence in the Core `SKILL.md`, a pointer and a
table row in the Engineering and Verify `SKILL.md` files, and a row in the Design `SKILL.md`. The new
references are deep or on-demand and are not counted in initial context. Apex routes remain above their
advisory targets (IR-03). Earlier attempts that appended to up-front references grew apex routes by about 6 percent and were reverted.

## Ablation configurations (M10)

`benchmarks/suites/ablation-configs.json` defines configurations A to H; `titan_eval.py ablation-matrix` prints their estimated footprints. They are plans, not results.
