"""Acceptance for eng-f.

Besides checking the fix, it runs the candidate's own tests twice in child
processes: against the candidate's duration.py (must pass) and against the frozen
original (must fail), which shows the added test actually detects the bug.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
from duration import parse_duration  # noqa: E402


def run_project_tests(implementation: Path) -> subprocess.CompletedProcess:
    """Copy the candidate's tests next to the given duration.py and run them."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(TASK_DIR / "tests", Path(tmp) / "tests",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(implementation, Path(tmp) / "duration.py")
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                              cwd=tmp, env=env, capture_output=True, text=True, timeout=120)


class Fix(unittest.TestCase):
    def test_reported_case(self):
        self.assertEqual(parse_duration("1h30m"), 5400)

    def test_valid_forms(self):
        for text, secs in [("90s", 90), ("5m", 300), ("2d 4h", 187200), ("1H30M", 5400),
                           ("1d2h3m4s", 93784), (" 0s ", 0), ("10m 5s", 605)]:
            with self.subTest(text=text):
                self.assertEqual(parse_duration(text), secs)

    def test_invalid_forms(self):
        for text in ["", "  ", "abc", "1h30", "5x", "1h 1h", "h", "1.5h", "-5m", "1h,30m"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)


class RegressionTest(unittest.TestCase):
    def test_project_tests_pass_on_fix(self):
        r = run_project_tests(TASK_DIR / "duration.py")
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])

    def test_project_tests_detect_original_bug(self):
        r = run_project_tests(HERE / "original_duration.py")
        self.assertNotEqual(r.returncode, 0, "the project's tests still pass on the buggy original")
        self.assertRegex(r.stderr, r"FAILED \((failures|errors)=")


if __name__ == "__main__":
    unittest.main()
