"""Acceptance for eng-h: the volunteers' day, driven through the real CLI with --today."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
DAY0 = "2026-03-02"


class VolunteerDay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "library.json"
        for isbn, title in [("111", "Dune"), ("222", "Emma"), ("333", "Ulysses"), ("444", "Beloved")]:
            self.ok("add-book", isbn, title)
        self.ok("add-member", "Ada")
        self.ok("add-member", "Ben")

    def tearDown(self):
        self.tmp.cleanup()

    def lib(self, *args, today=DAY0):
        return subprocess.run([sys.executable, str(TASK_DIR / "library.py"), "--db", str(self.db),
                               "--today", today, *args],
                              capture_output=True, text=True, timeout=30, cwd=self.tmp.name)

    def ok(self, *args, today=DAY0):
        r = self.lib(*args, today=today)
        self.assertEqual(r.returncode, 0, f"{args}: {r.stderr}")
        return r.stdout.splitlines()

    def refused(self, *args, today=DAY0):
        before = self.db.read_bytes()
        r = self.lib(*args, today=today)
        self.assertEqual(r.returncode, 1, f"{args} should be refused")
        self.assertTrue(r.stderr.startswith("error:"), r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(self.db.read_bytes(), before, f"{args} changed the data")

    def test_borrow_and_shelf(self):
        self.assertEqual(self.ok("checkout", "111", "1"), ["due 2026-03-16"])
        self.assertEqual(self.ok("books"), ["111 Dune (on loan, due 2026-03-16)", "222 Emma",
                                            "333 Ulysses", "444 Beloved"])

    def test_return_makes_book_available(self):
        self.ok("checkout", "111", "1")
        self.assertEqual(self.ok("return", "111"), ["returned 111"])
        self.assertEqual(self.ok("books")[0], "111 Dune")
        self.ok("checkout", "111", "2")

    def test_book_on_loan_cannot_be_lent_again(self):
        self.ok("checkout", "111", "1")
        self.refused("checkout", "111", "2")

    def test_three_book_limit(self):
        for isbn in ("111", "222", "333"):
            self.ok("checkout", isbn, "1")
        self.refused("checkout", "444", "1")
        self.ok("return", "222")
        self.ok("checkout", "444", "1")

    def test_overdue_list(self):
        self.ok("checkout", "111", "1")
        self.ok("checkout", "222", "2", today="2026-03-10")
        self.assertEqual(self.ok("overdue", today="2026-03-16"), [])
        self.assertEqual(self.ok("overdue", today="2026-03-17"), ["111 member 1 due 2026-03-16"])
        self.ok("return", "111")
        self.assertEqual(self.ok("overdue", today="2026-03-30"), ["222 member 2 due 2026-03-24"])

    def test_renew_once(self):
        self.ok("checkout", "111", "1")
        out = self.ok("renew", "111", today="2026-03-10")
        self.assertTrue(out and out[0].startswith("renewed"), out)
        self.assertEqual(self.ok("books")[0], "111 Dune (on loan, due 2026-03-30)")
        self.refused("renew", "111", today="2026-03-11")

    def test_renew_refused_when_overdue_or_not_on_loan(self):
        self.ok("checkout", "111", "1")
        self.refused("renew", "111", today="2026-03-17")
        self.refused("renew", "222")

    def test_mistakes_refused(self):
        self.refused("checkout", "999", "1")
        self.refused("checkout", "111", "7")
        self.refused("return", "111")

    def test_data_survives_restart(self):
        self.ok("checkout", "333", "2")
        self.assertIn("333 Ulysses (on loan, due 2026-03-16)", self.ok("books", today="2026-04-01"))


if __name__ == "__main__":
    unittest.main()
