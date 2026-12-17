import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from catalog_app import build_index  # noqa: E402


class Index(unittest.TestCase):
    def test_simple_titles(self):
        self.assertEqual(build_index(["Red Chair", "Blue Table"]), {"red-chair": "Red Chair", "blue-table": "Blue Table"})


if __name__ == "__main__":
    unittest.main()
