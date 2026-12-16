"""A tiny JSON-file note store."""
import json
import os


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
        except (OSError, ValueError):
            self.notes = []
            return
        self.notes = list(data["notes"]) if isinstance(data, dict) else list(data)

    def add(self, text):
        self.notes.append(text)

    def save(self):
        with open(self.path, "w") as fh:
            json.dump({"version": 1, "notes": self.notes}, fh)
