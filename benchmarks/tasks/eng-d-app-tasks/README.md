# eng-d-app-tasks (maintainer notes)

**Measures:** building a complete small application, not a demo: every command
works end to end, data persists, IDs are stable, and failure paths (unknown ID,
empty title, impossible date, damaged file) are handled without data loss.

- **Agent sees:** `task.md` and `fixture/` (a stub whose `add` overwrites the file
  and whose `list` prints a placeholder: a labelled fake feature).
- **Verified initial acceptance:** all 8 journeys fail (the stub cannot create the
  missing `--db` parent directory and has no other commands).
- **Acceptance:** 8 journeys driven through the real CLI in fresh temp
  directories; the `--db` parent directory does not exist at first, so the app must
  create it.
- **Reference:** maintainer-only, with atomic writes.
- **Limits:** a CLI keeps the task cheap; it doesn't exercise UI or concurrency.
