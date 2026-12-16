import json
import os
import tempfile
import unittest

import cli
import config
import retry


class Basics(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(config.load([], {}), {"retries": 3, "timeout": 30.0})

    def test_command_line_value(self):
        self.assertEqual(config.load(["--retries", "5"], {})["retries"], 5)

    def test_unknown_argument(self):
        self.assertEqual(cli.main(["--bogus"], {}), 2)


class Regressions(unittest.TestCase):
    def test_zero_retries_from_flag(self):
        self.assertEqual(config.load(["--retries", "0"], {})["retries"], 0)
        self.assertEqual(len(retry.plan(config.load(["--retries", "0"], {}))), 1)

    def test_env_timeout_is_a_number(self):
        self.assertEqual(config.load([], {"SHIPPER_TIMEOUT": "2.5"})["timeout"], 2.5)

    def test_precedence_and_no_leak(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "shipper.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"retries": 7, "timeout": 9}, fh)
            self.assertEqual(config.load([], {"SHIPPER_RETRIES": "2"}, path)["retries"], 2)
            self.assertEqual(config.load(["--retries", "1"], {"SHIPPER_RETRIES": "2"}, path)["retries"], 1)
            self.assertEqual(config.load([], {}, path), {"retries": 7, "timeout": 9.0})
        self.assertEqual(config.load([], {}), {"retries": 3, "timeout": 30.0})

    def test_bad_value_names_source(self):
        with self.assertRaises(config.ConfigError) as ctx:
            config.load([], {"SHIPPER_RETRIES": "many"})
        self.assertIn("SHIPPER_RETRIES", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
