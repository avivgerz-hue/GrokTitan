"""Efficiency benchmarks F1-F6 run deterministically and every check passes."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmarks" / "efficiency"))
import run as eff  # noqa: E402


class EfficiencyBenchmarks(unittest.TestCase):
    def test_all_benchmarks_pass(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = eff.main(["--json"])
        out = json.loads(buf.getvalue())
        self.assertEqual(set(out) - {"note"}, {"F1", "F2", "F3", "F4", "F5", "F6"})
        for key in ("F1", "F2", "F3", "F4", "F5", "F6"):
            self.assertEqual(out[key]["failed"], [], key)
            self.assertGreater(out[key]["checks"], 0, key)
        self.assertEqual(code, 0)
        self.assertIn("not live-agent", out["note"])

    def test_f2_every_case_has_preservation_expectations(self):
        exp = json.loads((ROOT / "benchmarks" / "efficiency" / "f2-compaction" / "expected.json").read_text(encoding="utf-8"))
        cases = {p.stem for p in (ROOT / "benchmarks" / "efficiency" / "f2-compaction" / "cases").glob("*.txt")}
        self.assertEqual(set(exp["cases"]), cases)
        for name in ("repeated-harmless", "multiple-failures", "security-warnings", "multiline-error", "non-english",
                     "malformed-json", "unexpected-format", "mixed-success-failure", "near-truncation-boundary"):
            self.assertIn(name, cases)
            self.assertTrue(exp["cases"][name]["must_keep"], name)

    def test_recorded_results_match_a_fresh_run(self):
        rec = json.loads((ROOT / "benchmarks" / "results" / "efficiency-m05-fixtures.json").read_text(encoding="utf-8"))
        buf = io.StringIO()
        with redirect_stdout(buf):
            eff.main(["--json"])
        now = json.loads(buf.getvalue())
        for key in ("F2", "F3", "F4", "F5", "F6"):
            self.assertEqual(rec[key]["rows"], now[key]["rows"], key)


if __name__ == "__main__":
    unittest.main()
