"""A tiny JSON-file note store."""
import json
import os
import tempfile


class StoreCorrupt(Exception):
    pass


class Store:
    def __init__(self, path):
        self.path = path
        self.notes = []
        self.load()

    def load(self):
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
        except FileNotFoundError:
            self.notes = []
            return
        except (OSError, ValueError) as exc:
            raise StoreCorrupt(f"cannot read {self.path}: {exc}") from exc
        if isinstance(data, dict) and data.get("version") == 1 and isinstance(data.get("notes"), list):
            notes = data["notes"]
        elif isinstance(data, list):
            notes = data
        else:
            raise StoreCorrupt(f"unrecognised store format in {self.path}")
        if not all(isinstance(n, str) for n in notes):
            raise StoreCorrupt(f"notes must be strings in {self.path}")
        self.notes = list(notes)

    def add(self, text):
        self.notes.append(text)

    def save(self):
        payload = json.dumps({"version": 1, "notes": self.notes}, ensure_ascii=False)  # may raise: nothing written yet
        directory = os.path.dirname(os.path.abspath(self.path))
        fd, tmp = tempfile.mkstemp(dir=directory, prefix=".notes-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
