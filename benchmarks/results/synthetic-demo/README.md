# Synthetic demonstration records

**These records are invented.** They exist to test and demonstrate the comparison tools (`python3 tools/titan_eval.py compare ...`). They are not Grok results, not measurements of any model, and must never be quoted as performance evidence. Every record has `synthetic: true` and evidence category C, and its limitations say so.

```bash
python3 tools/titan_eval.py compare benchmarks/results/synthetic-demo/stock.manifest.json benchmarks/results/synthetic-demo/stock.result.json \
  benchmarks/results/synthetic-demo/titan.manifest.json benchmarks/results/synthetic-demo/titan.result.json
```
