# Contributing to GrokTitan

Thank you for helping. GrokTitan values a few well-engineered capabilities over many
mediocre ones, so the bar is deliberately high.

## What we accept

A change to skill instructions should come with:

1. **An observed failure:** a real session where the agent did the wrong thing (what
   you ran, what happened, what you expected), or a cited source for the practice.
   "It would be nice if…" alone is not enough.
2. **The smallest change** that addresses it. More words are a cost: every line is
   loaded into the agent's context.
3. **Evidence it helps:** an eval case under `skills/<skill>/evals/` that fails before
   and passes after, or a benchmark note. If you couldn't run it, say so.

Code changes (tools and scripts) need unit tests and must use only the Python standard
library unless an ADR approves a dependency.

## Checklist

- [ ] `python3 tools/validate_skills.py --strict-spec` passes
- [ ] `python3 -m unittest discover -s tests -v` passes
- [ ] No unverified performance or compatibility claims (see `AGENTS.md`)
- [ ] No copied third-party text or code, or it is recorded in `THIRD_PARTY_NOTICES.md`
      with an approved license
- [ ] No network calls, telemetry or credential handling added
- [ ] Docs updated, and planned work is not described as implemented

## Evaluation expectations

- Never weaken a test, grader or benchmark task to make a change look better.
- Report negative results. They are as valuable as positive ones.
- Benchmark runs use real model requests. Don't run them without the maintainers
  agreeing the budget.

## Third-party skills

We don't bundle third-party skills. If you propose borrowing an idea, cite it and write
it in your own words. If you propose reusing text or code, open an issue first so the
license can be checked (see `docs/research/licensing.md`).
