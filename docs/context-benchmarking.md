# Context benchmarking

`python3 tools/titan_eval.py context` reports, for eight representative routes, the planned initial context (files the router says to load first), the files deferred, a hypothetical eager configuration and the Milestone 04 baseline and Milestone 05 recorded values. All sizes are estimated tokens (characters / 4), reproducible from the files.

- A growth over the recorded value beyond the tolerance (5 percent) is reported with the files that changed. Shrinking is never reported as a regression.
- Two routes (apex-premium-website, apex-complete-app) are above their advisory targets. This is register entry IR-03. It is a measured fact about files, not about model behaviour.
- The numbers say what a planner would load, not what Grok actually loads or what it costs.

After changing any SKILL.md, reference or index: regenerate `benchmarks/context/after-m05.json` and `benchmarks/results/efficiency-m05-fixtures.json` and state why context grew (AGENTS.md).
