import os
import tempfile
import unittest

from notes_store import Store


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


if __name__ == "__main__":
    unittest.main()
