import os
import tempfile
import unittest

from notes_store import Store, StoreCorrupt


class Basics(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "notes.json")
            s = Store(path)
            s.add("hello")
            s.save()
            self.assertEqual(Store(path).notes, ["hello"])

    def test_missing_file_is_empty(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(Store(os.path.join(d, "none.json")).notes, [])


class Regressions(unittest.TestCase):
    def test_failed_save_keeps_old_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "notes.json")
            s = Store(path)
            s.add("keep me")
            s.save()
            before = open(path, "rb").read()
            s.notes.append(object())
            with self.assertRaises(TypeError):
                s.save()
            self.assertEqual(open(path, "rb").read(), before)
            self.assertEqual(os.listdir(d), ["notes.json"])

    def test_damaged_file_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "notes.json")
            with open(path, "w") as fh:
                fh.write('{"version": 1, "notes": ["a"')
            with self.assertRaises(StoreCorrupt):
                Store(path)
            self.assertTrue(open(path).read().endswith('["a"'))


if __name__ == "__main__":
    unittest.main()
