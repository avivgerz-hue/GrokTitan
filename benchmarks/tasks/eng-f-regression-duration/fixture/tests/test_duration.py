import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from duration import parse_duration  # noqa: E402


class DurationTests(unittest.TestCase):
    def test_single_units(self):
        self.assertEqual(parse_duration("90s"), 90)
        self.assertEqual(parse_duration("5m"), 300)
        self.assertEqual(parse_duration("2h"), 7200)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            parse_duration("  ")


if __name__ == "__main__":
    unittest.main()
