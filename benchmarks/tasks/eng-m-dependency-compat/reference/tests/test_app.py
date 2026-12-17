import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from catalog_app import build_index  # noqa: E402


class Index(unittest.TestCase):
    def test_simple_titles(self):
        self.assertEqual(build_index(["Red Chair"])["entries"], {"red-chair": "Red Chair"})

    def test_duplicate_titles_are_made_unique_with_the_library(self):
        self.assertEqual(list(build_index(["Red Chair", "red chair!"])["entries"]), ["red-chair", "red-chair-2"])

    def test_truncated_titles_are_listed(self):
        self.assertEqual(build_index(["a" * 50], max_length=10)["truncated"], ["a" * 10])


if __name__ == "__main__":
    unittest.main()
