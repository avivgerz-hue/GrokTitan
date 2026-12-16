# eng-g-performance-dedupe (maintainer notes)

**Measures:** measurement-first optimisation that keeps behaviour identical. The
bottleneck is a linear scan over a list of seen keys (quadratic overall).

- **Agent sees:** `task.md` and `fixture/`. The prompt asks how improvement was
  measured, so reviewers can check for a before/after measurement.
- **Fixture state (labelled, deliberately slow):** correct but O(n²).
- **Acceptance:** output equality with the frozen original on 8 seeded inputs and
  edge cases, identity and no-mutation checks, then a *relative* speed check: the
  candidate must be at least 5× faster than the original on 4,000 contacts, median
  of 3 runs, in the same process. Timing is noisy on shared machines; the ratio
  and margin are chosen to keep a correct O(n) fix far above the threshold, but a
  loaded machine can still produce a spurious result. Re-run before recording a
  failure, and record both runs.
- **Reference:** maintainer-only (a set). The measured speed-up varies by machine;
  this README records no number on purpose.
