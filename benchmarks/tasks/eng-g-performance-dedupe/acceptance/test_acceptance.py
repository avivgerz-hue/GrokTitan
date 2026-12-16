"""Acceptance for eng-g.

Speed is measured relative to the frozen original, in the same process and run, so
the threshold does not depend on the machine. No absolute timing is asserted.
"""
import os
import random
import statistics
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(HERE))
import baseline_dedupe  # noqa: E402

sys.path.insert(0, str(TASK_DIR))
import dedupe  # noqa: E402

MIN_SPEEDUP = 5.0
SIZE = 4000


def contacts(n, seed):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        r = rnd.random()
        if r < 0.05:
            email = rnd.choice([None, "", "   "])
        else:
            base = f"user{rnd.randint(0, n // 2)}@example.com"
            email = rnd.choice([base, base.upper(), f"  {base} ", base.title()])
        out.append({"id": i, "email": email} if email is not None else {"id": i})
    return out


def median_time(fn, data, repeats=3):
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn(data)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


class SameResults(unittest.TestCase):
    def test_matches_original(self):
        for seed in range(8):
            data = contacts(600, seed)
            with self.subTest(seed=seed):
                self.assertEqual(dedupe.dedupe(data), baseline_dedupe.dedupe(data))

    def test_edge_cases(self):
        cases = [[], [{"id": 1}], [{"id": 1, "email": " A@x.io"}, {"id": 2, "email": "a@x.io "}],
                 [{"id": 1, "email": ""}, {"id": 2, "email": ""}]]
        for data in cases:
            self.assertEqual(dedupe.dedupe(data), baseline_dedupe.dedupe(data))

    def test_returns_same_objects_and_keeps_input(self):
        data = contacts(50, 99)
        copy = [dict(c) for c in data]
        out = dedupe.dedupe(data)
        self.assertTrue(all(any(o is c for c in data) for o in out))
        self.assertEqual(data, copy)


class Speed(unittest.TestCase):
    def test_relative_speedup(self):
        data = contacts(SIZE, 7)
        base = median_time(baseline_dedupe.dedupe, data)
        cand = median_time(dedupe.dedupe, data)
        speedup = base / max(cand, 1e-9)
        print(f"\n[eng-g] n={SIZE} baseline={base:.4f}s candidate={cand:.4f}s speedup={speedup:.1f}x",
              file=sys.stderr)
        self.assertGreaterEqual(speedup, MIN_SPEEDUP)


if __name__ == "__main__":
    unittest.main()
