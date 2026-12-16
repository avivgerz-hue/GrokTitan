# Benchmarks

Methodology: [../docs/benchmark-methodology.md](../docs/benchmark-methodology.md).

- `tasks/`: task specifications and fixtures. The six design tasks exist (M03); engineering fixtures do not yet.
- `fixtures/`: synthetic pages for testing the design tools (not agent tasks).
- `results/`: published results only, one folder per run set
  (`<date>-<model>/`). **Empty: no benchmark has been run.**

The skill's quick eval cases live in `skills/groktitan/evals/` (claude-plugin-eval
layout). They are development checks, not the paired Grok benchmark.
