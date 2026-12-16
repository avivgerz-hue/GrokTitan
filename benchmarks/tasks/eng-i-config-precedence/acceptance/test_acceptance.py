"""Acceptance for eng-i. Behaviour taken from the rules in task.md."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
import cli  # noqa: E402
import config  # noqa: E402
import retry  # noqa: E402


def write_json(d, data):
    p = Path(d) / "shipper.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return str(p)


class Reported(unittest.TestCase):
    def test_zero_retries_flag(self):
        self.assertEqual(config.load(["--retries", "0"], {})["retries"], 0)

    def test_env_timeout_is_float(self):
        cfg = config.load([], {"SHIPPER_TIMEOUT": "2.5"})
        self.assertEqual(cfg["timeout"], 2.5)
        self.assertIsInstance(cfg["timeout"], float)

    def test_env_beats_file(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = config.load([], {"SHIPPER_RETRIES": "2"}, write_json(d, {"retries": 9}))
        self.assertEqual(cfg["retries"], 2)

    def test_no_state_leaks_between_calls(self):
        with tempfile.TemporaryDirectory() as d:
            config.load([], {}, write_json(d, {"retries": 9, "timeout": 1}))
        self.assertEqual(config.load([], {}), {"retries": 3, "timeout": 30.0})
        config.load(["--retries", "8"], {})
        self.assertEqual(config.load([], {})["retries"], 3)


class Precedence(unittest.TestCase):
    def test_full_order(self):
        with tempfile.TemporaryDirectory() as d:
            f = write_json(d, {"retries": 4, "timeout": 4})
            self.assertEqual(config.load([], {}, f), {"retries": 4, "timeout": 4.0})
            self.assertEqual(config.load([], {"SHIPPER_TIMEOUT": "5"}, f), {"retries": 4, "timeout": 5.0})
            self.assertEqual(config.load(["--timeout", "6"], {"SHIPPER_TIMEOUT": "5"}, f),
                             {"retries": 4, "timeout": 6.0})

    def test_empty_env_value_is_unset(self):
        self.assertEqual(config.load([], {"SHIPPER_RETRIES": ""})["retries"], 3)

    def test_partial_file_keeps_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(config.load([], {}, write_json(d, {"timeout": 2})), {"retries": 3, "timeout": 2.0})


class Validation(unittest.TestCase):
    def assertBad(self, args, env, needle):
        with self.assertRaises(config.ConfigError) as ctx:
            config.load(args, env)
        self.assertIn(needle, str(ctx.exception))

    def test_bad_values_name_their_source(self):
        self.assertBad([], {"SHIPPER_RETRIES": "many"}, "SHIPPER_RETRIES")
        self.assertBad([], {"SHIPPER_TIMEOUT": "fast"}, "SHIPPER_TIMEOUT")
        self.assertBad(["--retries", "-1"], {}, "--retries")
        self.assertBad(["--timeout", "0"], {}, "--timeout")
        self.assertBad(["--retries", "2.5"], {}, "retries")

    def test_bad_file_value_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(config.ConfigError):
                config.load([], {}, write_json(d, {"retries": "x"}))
            with self.assertRaises(config.ConfigError):
                config.load([], {}, write_json(d, {"retries": True}))


class Plan(unittest.TestCase):
    def test_attempts_are_retries_plus_one(self):
        self.assertEqual(retry.plan({"retries": 0, "timeout": 2.0}), [2.0])
        self.assertEqual(retry.plan({"retries": 3, "timeout": 1.5}), [1.5] * 4)


class Command(unittest.TestCase):
    def run_cli(self, args, env):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(args, env)
        return code, out.getvalue(), err.getvalue()

    def test_output_and_exit_codes(self):
        self.assertEqual(self.run_cli(["--retries", "0"], {"SHIPPER_TIMEOUT": "2.5"}),
                         (0, "retries=0 timeout=2.5\n", ""))
        code, out, err = self.run_cli([], {"SHIPPER_RETRIES": "x"})
        self.assertEqual((code, out), (2, ""))
        self.assertIn("SHIPPER_RETRIES", err)


class RegressionTestsAdded(unittest.TestCase):
    def test_project_tests_mention_the_reported_cases(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in (TASK_DIR / "tests").glob("test_*.py"))
        self.assertRegex(text, r"--retries[\"'],\s*[\"']0")
        self.assertIn("SHIPPER_TIMEOUT", text)


if __name__ == "__main__":
    unittest.main()
