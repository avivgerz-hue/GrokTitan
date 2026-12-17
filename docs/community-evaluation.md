# Community evaluation guide

Anyone can run GrokTitan benchmarks on their own Grok Build or Grok Bot access and share the results. GrokTitan never runs a model for you, never uploads anything, and this guide asks you to spend nothing you did not choose to spend. Results you submit are **contributor-reported evidence**; they do not become project claims until reviewed (see `docs/claims-policy.md`).

## 1. Setup

1. Clone the repository and check `python3 tools/titan_eval.py integrity` passes.
2. `python3 tools/titan_eval.py list` and `describe BENCHMARK` show what each benchmark needs, its scope level and what it covers. `coverage` shows gaps.
3. Pick a small set. A fair first comparison is one engineering benchmark (for example `eng-l-batch-import-recovery`) and one design benchmark. Use the same model, host, tools and permissions for both arms.

## 2. Running a comparison

- Arm A: stock agent. Arm B: the same agent with GrokTitan installed. Use the benchmark prompt as written (`task.md`); do not add hints for either arm. Fresh workspace per run, from the same fixture.
- Run each arm more than once if you can; one run shows what happened once.
- Do not edit benchmark prompts, fixtures or acceptance files. A modified benchmark is a different benchmark and the importer rejects its digests.
- Never use the holdout benchmarks to tune skills.

## 3. What to record

Follow `docs/benchmark-protocol.md` and `docs/manual-result-import.md`: the manifest (benchmark id and version, model, host, runtime versions, tools, permissions, resource budget, availability of each measurement), the produced workspace, acceptance output, and any usage numbers *your provider shows*. Mark unavailable measurements as unavailable; never estimate them into a measured field.

For design tasks, also record whether a rater saw which arm produced the output. Blinded review is stronger. Keep functional checks and subjective ratings separate.

## 4. Privacy first

Do not submit transcripts, credentials, tokens, private repositories, personal emails or home paths. The importer scans for secret-like patterns and reports email and home-path warnings without printing the matched text. The scan is heuristic: **review your artifacts yourself** before sharing.

## 5. Submitting

```bash
python3 tools/titan_eval.py import RESULT_DIR          # preview, writes nothing
python3 tools/titan_eval.py import RESULT_DIR --write  # after you fix every error
```

Open an issue or pull request with the stored result and its manifest. Say what you did not control.

## 6. Evidence tiers

| Tier | Meaning | Reached by |
|---|---|---|
| self-reported | complete, consistent record | importer |
| artifact-supported | workspace and acceptance output attached and consistent | importer |
| deterministically-rechecked | a maintainer reran the acceptance suite on your artifacts | maintainer |
| independently-reproduced | someone else repeated the run under comparable conditions | independent party |
| live-comparative | controlled A/B under identical conditions | designed study |

The tiers answer different questions and are not a quality ranking of contributors. Only the first two can be assigned automatically.

## 7. Reproducing someone else's result

Rerun the same benchmark with the same manifest values and import yours. `titan_eval.py compare` refuses to compute numbers when model, host, tools, permissions or budget differ, and says so instead of guessing.

## 8. Checklist

- [ ] Benchmark unmodified (integrity passes)
- [ ] Same model, host, tools, permissions, budget in both arms
- [ ] Unavailable measurements marked unavailable
- [ ] No secrets, transcripts or personal data
- [ ] Limitations stated, negative results included
