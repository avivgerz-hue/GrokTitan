# Benchmark tasks

Planned Phase-1 suite (T1–T6) and acceptance criteria are defined in
[docs/benchmark-methodology.md §4](../../docs/benchmark-methodology.md#4-initial-suite-budget-aware).

Each task will live in `tasks/<id>-<slug>/` with:

- `task.md`: the exact prompt (identical for both arms)
- `fixture/`: starting files (copied fresh per run)
- `acceptance/`: hidden tests or check scripts, frozen before the first run
- `README.md`: what the task measures and its known limitations

No task fixtures exist yet (M03).
