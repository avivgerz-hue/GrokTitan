# Manual result import

For a person who ran a benchmark in a real Grok host and wants it recorded. GrokTitan never contacts a host or reads credentials; it only validates files you provide.

Directory layout:

```
my-run/
  manifest.json   # groktitan-experiment/1, evidence_category E or F, synthetic false, provenance imported
  result.json     # groktitan-result/1, same experiment_id and arm
  artifacts/...   # optional, referenced from result.json "artifacts"
```

```bash
python3 tools/titan_eval.py import my-run            # preview only
python3 tools/titan_eval.py import my-run --apply    # copy into benchmarks/results/imported-results/<experiment_id>/
```

The importer rejects synthetic records, local-only categories, mismatched ids or arms, path traversal, symlinks, oversized files and an experiment id that was already imported. Artifacts are copied as data and never executed. The stored result gets a label: "imported: supplied by the evaluator, not independently observed by GrokTitan", plus SHA-256 checksums. Validation shows the record is well formed, not that it is true.

Record unknowns as null (for example `model: null` with a limitation saying the host did not show it). Do not put credentials, personal data or private transcripts in a record.

## M10 hardening

Import now verifies the benchmark id, version and digests against the lock, refuses secret-like content, warns on emails, home paths and transcript-like file names, and rejects measurement values that contradict declared availability. Results are stamped contributor-reported with an evidence tier (`docs/community-evaluation.md`).
