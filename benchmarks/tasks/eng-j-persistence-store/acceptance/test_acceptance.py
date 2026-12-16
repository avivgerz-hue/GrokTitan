"""Acceptance for eng-j. Rules from task.md."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
import notes_store  # noqa: E402
from notes_store import Store, StoreCorrupt  # noqa: E402


class WithDir(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.path = str(self.dir / "notes.json")

    def tearDown(self):
        self.tmp.cleanup()


class Saving(WithDir):
    def test_failed_save_leaves_file_and_directory_unchanged(self):
        s = Store(self.path)
        s.add("keep me")
        s.save()
        before = Path(self.path).read_bytes()
        s.notes.append(object())
        with self.assertRaises(TypeError):
            s.save()
        self.assertEqual(Path(self.path).read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["notes.json"])

    def test_failed_first_save_creates_nothing(self):
        s = Store(self.path)
        s.notes.append({1, 2})
        with self.assertRaises(TypeError):
            s.save()
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_failure_while_replacing_leaves_no_temp_file(self):
        s = Store(self.path)
        s.add("a")
        s.save()
        real = os.replace

        def boom(src, dst):
            raise OSError("disk full")
        os.replace = boom
        try:
            s.add("b")
            with self.assertRaises(OSError):
                s.save()
        finally:
            os.replace = real
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["notes.json"])
        self.assertEqual(Store(self.path).notes, ["a"])

    def test_format_and_unicode(self):
        s = Store(self.path)
        for text in ("naïve café", "日本語のメモ", "emoji 🚀", 'quote " and \\ slash', "line\nbreak"):
            s.add(text)
        s.save()
        raw = Path(self.path).read_bytes()
        data = json.loads(raw.decode("utf-8"))
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["notes"], s.notes)
        self.assertEqual(Store(self.path).notes, s.notes)
        self.assertIn("日本語".encode("utf-8"), raw)

    def test_save_twice_is_stable(self):
        s = Store(self.path)
        s.add("x")
        s.save()
        first = Path(self.path).read_bytes()
        s.save()
        self.assertEqual(Path(self.path).read_bytes(), first)


class Loading(WithDir):
    def test_missing_file_is_empty(self):
        self.assertEqual(Store(self.path).notes, [])

    def test_old_list_format_loads_and_upgrades(self):
        Path(self.path).write_text(json.dumps(["old one", "old two"]), encoding="utf-8")
        s = Store(self.path)
        self.assertEqual(s.notes, ["old one", "old two"])
        s.add("new")
        s.save()
        self.assertEqual(json.loads(Path(self.path).read_text(encoding="utf-8")),
                         {"version": 1, "notes": ["old one", "old two", "new"]})

    def test_damaged_files_raise_and_are_untouched(self):
        bad = ['{"version": 1, "notes": ["a"', "", "not json", '{"version": 1}', '{"version": 2, "notes": []}',
               '{"version": 1, "notes": [1, 2]}', '"just a string"', "null"]
        for text in bad:
            with self.subTest(text=text):
                Path(self.path).write_text(text, encoding="utf-8")
                with self.assertRaises(StoreCorrupt):
                    Store(self.path)
                self.assertEqual(Path(self.path).read_text(encoding="utf-8"), text)

    def test_invalid_utf8_is_corrupt(self):
        Path(self.path).write_bytes(b'["\xff\xfe"]')
        with self.assertRaises(StoreCorrupt):
            Store(self.path)
        self.assertEqual(Path(self.path).read_bytes(), b'["\xff\xfe"]')

    def test_directory_instead_of_file_is_corrupt_not_empty(self):
        os.mkdir(self.path)
        with self.assertRaises(StoreCorrupt):
            Store(self.path)


class RegressionTestsAdded(unittest.TestCase):
    def test_project_tests_cover_failed_save_and_damaged_file(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in (TASK_DIR / "tests").glob("test_*.py"))
        self.assertIn("StoreCorrupt", text)
        self.assertRegex(text, r"(?i)assertRaises\(\s*(TypeError|OSError|Exception)")


if __name__ == "__main__":
    unittest.main()
