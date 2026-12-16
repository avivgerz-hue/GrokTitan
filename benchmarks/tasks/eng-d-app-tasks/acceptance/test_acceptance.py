"""Acceptance for eng-d: user journeys through the real CLI, one process per command."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()


class Journeys(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "data" / "todo.json"

    def tearDown(self):
        self.tmp.cleanup()

    def todo(self, *args):
        return subprocess.run([sys.executable, str(TASK_DIR / "todo.py"), "--db", str(self.db), *args],
                              capture_output=True, text=True, timeout=30, cwd=self.tmp.name)

    def ok(self, *args):
        r = self.todo(*args)
        self.assertEqual(r.returncode, 0, f"{args}: {r.stderr}")
        return r.stdout.splitlines()

    def err(self, *args):
        r = self.todo(*args)
        self.assertEqual(r.returncode, 1, f"{args}: expected status 1")
        self.assertTrue(r.stderr.startswith("error:"), r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)

    def test_first_run_is_empty(self):
        self.assertEqual(self.ok("list"), ["no tasks"])

    def test_capture_and_review(self):
        self.assertEqual(self.ok("add", "Buy milk"), ["added #1"])
        self.assertEqual(self.ok("add", "File taxes", "--due", "2026-04-30"), ["added #2"])
        self.assertEqual(self.ok("list"), ["#1 [ ] Buy milk", "#2 [ ] File taxes (due 2026-04-30)"])

    def test_complete_and_history(self):
        self.ok("add", "A")
        self.ok("add", "B")
        self.assertEqual(self.ok("done", "1"), ["done #1"])
        self.assertEqual(self.ok("list"), ["#2 [ ] B"])
        self.assertEqual(self.ok("list", "--all"), ["#1 [x] A", "#2 [ ] B"])

    def test_delete_and_ids_not_reused(self):
        self.ok("add", "A")
        self.ok("add", "B")
        self.assertEqual(self.ok("delete", "2"), ["deleted #2"])
        self.assertEqual(self.ok("add", "C"), ["added #3"])
        self.assertEqual(self.ok("list"), ["#1 [ ] A", "#3 [ ] C"])

    def test_persists_across_runs_and_unicode(self):
        self.ok("add", "Café — résumé ✓")
        self.assertEqual(self.ok("list"), ["#1 [ ] Café — résumé ✓"])

    def test_mistakes_are_reported_cleanly(self):
        self.ok("add", "Keep me")
        before = self.db.read_bytes()
        self.err("done", "99")
        self.err("delete", "99")
        self.err("add", "   ")
        self.err("add", "X", "--due", "2026-02-30")
        self.assertEqual(self.db.read_bytes(), before)
        self.assertEqual(self.ok("list"), ["#1 [ ] Keep me"])

    def test_damaged_file_is_not_overwritten(self):
        self.db.parent.mkdir(parents=True)
        self.db.write_text("{not json", encoding="utf-8")
        self.err("list")
        self.err("add", "X")
        self.assertEqual(self.db.read_text(encoding="utf-8"), "{not json")

    def test_data_file_is_json(self):
        self.ok("add", "A")
        json.loads(self.db.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
