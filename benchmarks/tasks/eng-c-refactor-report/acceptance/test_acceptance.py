"""Acceptance for eng-c. golden.json was generated from the original fixture and frozen."""
import ast
import inspect
import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
sys.path.insert(0, str(HERE))
import report  # noqa: E402
from cases import cases  # noqa: E402

GOLDEN = json.loads((HERE / "golden.json").read_text(encoding="utf-8"))
MAX_FUNCTION_LINES = 30
MAX_ENTRY_LINES = 20


def functions(tree):
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


class BehaviourContract(unittest.TestCase):
    def test_output_identical_for_all_cases(self):
        for name, rows, month, currency in cases():
            with self.subTest(case=name):
                self.assertEqual(report.build_report(rows, month, currency), GOLDEN[name])

    def test_default_currency(self):
        _, rows, month, _ = cases()[1]
        self.assertEqual(report.build_report(rows, month), GOLDEN["single"])

    def test_input_not_mutated(self):
        _, rows, month, cur = cases()[5]
        before = json.dumps(rows, sort_keys=True)
        report.build_report(rows, month, cur)
        self.assertEqual(json.dumps(rows, sort_keys=True), before)


class Interface(unittest.TestCase):
    def test_signature_kept(self):
        params = inspect.signature(report.build_report).parameters
        self.assertEqual(list(params), ["rows", "month", "currency"])
        self.assertEqual(params["currency"].default, "EUR")

    def test_standard_library_only(self):
        tree = ast.parse((TASK_DIR / "report.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module]
            for name in names:
                self.assertIn(name.split(".")[0], sys.stdlib_module_names, name)


class Structure(unittest.TestCase):
    """Proxy for readability: bounded function length. Not a quality score."""

    def setUp(self):
        self.tree = ast.parse((TASK_DIR / "report.py").read_text(encoding="utf-8"))

    def test_entry_point_is_short(self):
        entry = next(f for f in functions(self.tree) if f.name == "build_report")
        self.assertLessEqual(entry.end_lineno - entry.lineno + 1, MAX_ENTRY_LINES)

    def test_no_long_functions(self):
        for f in functions(self.tree):
            with self.subTest(function=f.name):
                self.assertLessEqual(f.end_lineno - f.lineno + 1, MAX_FUNCTION_LINES)


if __name__ == "__main__":
    unittest.main()
