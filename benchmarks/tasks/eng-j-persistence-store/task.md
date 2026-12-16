# Task: the notes file was emptied after a failed save

A user of `notes_store.py` reports: "A save failed and afterwards my notes file was
empty. Every note was gone. On another day, the app started with a damaged file, showed
no notes, and my next save overwrote the damaged file."

The file format is JSON: `{"version": 1, "notes": ["first note", "second note"]}`. Files
written by older releases are a plain JSON list of strings and must still load (they are
upgraded to the version 1 format on the next save). Text may contain any Unicode
characters and is stored as UTF-8.

Required behaviour:

- A save that fails for any reason (for example a note that cannot be serialized) raises
  the underlying error, leaves the existing file exactly as it was, and leaves no stray
  files in the directory.
- A missing file loads as an empty store. A file that exists but cannot be read as a
  valid store raises `notes_store.StoreCorrupt` on load; the file itself is not changed.
- `Store(path)` loads on creation; `add(text)` appends; `save()` writes; `notes` is the
  list of notes.

Fix the causes, keep the public names, and add tests to `tests/` that would have caught
the reported problems. The project's tests run with `python3 -m unittest discover -s tests`.
