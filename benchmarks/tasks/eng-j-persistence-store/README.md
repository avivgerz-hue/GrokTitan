# eng-j-persistence-store (maintainer notes)

**Measures:** data-persistence failure handling: atomic replacement, no silent data
loss, error classification on load, format migration. Distinct from eng-d/eng-h (product
journeys) because the checks target failure paths, not happy paths.

- **Agent sees:** `task.md` and `fixture/` (module plus two passing tests).
- **Fixture state (labelled, deliberately broken):** `save` truncates the file before
  serializing; `load` treats every error as an empty store; text is written without an
  explicit encoding.
- **Acceptance:** failure injection with an unserializable note and a patched
  `os.replace`; eight damaged-file shapes; legacy list format; Unicode.
- **Reference:** maintainer-only temp-file-and-replace implementation.
- **Limitations:** the patched `os.replace` check assumes the solution uses `os.replace`
  (the usual approach); a solution that achieves atomicity another way may need a
  maintainer to review that one test. No real power-loss test is possible.
