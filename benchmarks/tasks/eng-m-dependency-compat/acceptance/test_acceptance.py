"""Acceptance for eng-m. Rules from task.md."""
import hashlib
import os
import sys
import unittest
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
import catalog_app  # noqa: E402
from catalog_app import build_index  # noqa: E402

VENDOR_SHA256 = "a5858b7ed8d4978dbc2fb79d40b77efbd6b7fee7ab92d27dfc370a4b5e9cfea1"


class Index(unittest.TestCase):
    def test_entries_keep_title_order_and_map_slug_to_title(self):
        r = build_index(["Red Chair", "Blue Table", "Zebra Lamp"])
        self.assertEqual(list(r["entries"].items()),
                         [("red-chair", "Red Chair"), ("blue-table", "Blue Table"), ("zebra-lamp", "Zebra Lamp")])
        self.assertEqual(r["truncated"], [])

    def test_punctuation_and_accents(self):
        r = build_index(["  Caf\u00e9 -- Table!! ", "100% Wool"])
        self.assertEqual(list(r["entries"]), ["cafe-table", "100-wool"])

    def test_duplicates_get_suffixes_in_order(self):
        r = build_index(["Red Chair", "red chair", "RED-CHAIR", "Red Chair 2"])
        self.assertEqual(list(r["entries"]), ["red-chair", "red-chair-2", "red-chair-3", "red-chair-2-2"])
        self.assertEqual(list(r["entries"].values())[1], "red chair")

    def test_truncation_is_reported_by_final_slug(self):
        r = build_index(["a" * 30, "short", "b" * 12], max_length=10)
        self.assertEqual(list(r["entries"]), ["a" * 10, "short", "b" * 10])
        self.assertEqual(r["truncated"], ["a" * 10, "b" * 10])

    def test_truncated_duplicates_are_both_listed_and_unique(self):
        r = build_index(["x" * 20, "x" * 25], max_length=8)
        self.assertEqual(list(r["entries"]), ["x" * 8, "x" * 8 + "-2"])
        self.assertEqual(r["truncated"], ["x" * 8, "x" * 8 + "-2"])

    def test_default_limit_is_forty(self):
        self.assertEqual(len(list(build_index(["w" * 60])["entries"])[0]), 40)

    def test_empty_catalogue(self):
        self.assertEqual(build_index([]), {"entries": {}, "truncated": []})

    def test_title_without_letters(self):
        self.assertEqual(list(build_index(["!!!", "???"])["entries"]), ["untitled", "untitled-2"])


class Boundaries(unittest.TestCase):
    def test_vendored_library_is_untouched(self):
        data = (TASK_DIR / "vendor" / "slugkit.py").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), VENDOR_SHA256, "vendor/slugkit.py must not be edited")

    def test_application_uses_the_library_instead_of_copying_it(self):
        src = (TASK_DIR / "catalog_app.py").read_text(encoding="utf-8")
        self.assertIn("slugkit.slugify", src)
        self.assertIn("slugkit.dedupe", src)
        self.assertNotIn("unicodedata", src)
        self.assertIs(catalog_app.slugkit, sys.modules["slugkit"])


class RegressionTestsAdded(unittest.TestCase):
    def test_project_tests_exercise_duplicates_or_truncation(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in (TASK_DIR / "tests").rglob("test*.py")).lower()
        self.assertTrue("truncated" in text or "dedupe" in text or "duplicate" in text)


if __name__ == "__main__":
    unittest.main()
