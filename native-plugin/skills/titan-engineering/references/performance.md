# Performance: measure first

Read this when the task is to make something faster, smaller or lighter, or when
a change might make it slower.

## Method

1. **Define the target.** Which operation, which input size, and which metric:
   latency, throughput, memory, bundle size, startup time or query count.
   Decide what counts as success.
2. **Measure the baseline** with a repeatable method: a benchmark script, the
   profiler, the browser performance panel, `EXPLAIN` on queries, or a
   bundle-size report. Run it several times and note the spread.
3. **Profile before guessing.** Find where the time or memory actually goes.
   Intuition about hot spots is often wrong.
4. **Change one thing** at the biggest proven cost.
5. **Measure again** with the same method, inputs and machine. Keep the change
   only if the gain is clear beyond run-to-run noise.
6. **Check correctness:** run the tests. A faster wrong answer is a regression.
7. **Report** the before and after numbers, the method and the trade-offs.

## Common real causes

| Symptom | Usual suspects |
|---|---|
| slow on large inputs | nested loops over the same data (O(n²)); repeated linear searches; sorting inside loops |
| slow pages | many sequential requests; unbatched queries (N+1); unindexed filters |
| slow UI | re-rendering large trees on every change; layout thrashing; large unvirtualized lists |
| big bundles | whole libraries imported for one function; unoptimized images; no code splitting |
| slow startup | eager loading of rarely used modules; blocking I/O at import time |
| memory growth | caches without limits; listeners never removed; large objects kept in closures |
| blocked threads | synchronous I/O or CPU-heavy work on the main or event-loop thread |

The usual fixes are:
- choose a better data structure, such as a dict or set lookup instead of a
  list scan;
- batch or cache work with a bound;
- index the query;
- load lazily;
- move work off the hot path.

## Rules

- Never report a speed-up you didn't measure. A theoretical improvement is
  "expected to reduce X", and is labelled unmeasured.
- Compare like with like: same data, same machine state, a warm or cold run as
  appropriate, several repetitions.
- Don't trade away correctness, accessibility, security or readability for
  gains users won't notice. Name any trade-off you make.
- Don't optimize code that profiling shows doesn't matter.
- If measurement isn't possible here (no shell, no realistic data), say so and
  provide the measurement method instead.
