import unittest

import cli
import config


class Basics(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(config.load([], {}), {"retries": 3, "timeout": 30.0})

    def test_flag_without_value(self):
        with self.assertRaises(config.ConfigError):
            config.load(["--retries"], {})

    def test_unknown_argument(self):
        self.assertEqual(cli.main(["--bogus"], {}), 2)


if __name__ == "__main__":
    unittest.main()
