# eng-m-dependency-compat (maintainer notes)

**Measures:** adapting an application to an intentionally upgraded dependency without
editing the dependency or copying its logic. Distinct from eng-e (API contract against a
mock service): here the break is a changed library interface, and the boundary (third-party
code stays untouched) is part of acceptance.

- **Agent sees:** `task.md` and `fixture/` (application, vendored library 2.0, one test
  that fails against the library until the application is adapted).
- **Fixture state (labelled, deliberately broken):** the application still calls the 1.x
  names (`unique`, positional `max_length`, string return value).
- **Acceptance:** slug and ordering rules, accents and punctuation, duplicate suffixes,
  truncation reporting, duplicate-after-truncation, default limit, empty input, titles
  without letters; the vendored file hash; use of the library functions rather than a copy.
- **Reference:** maintainer-only adaptation.
- **Limitations:** the check that the application "uses the library" is textual and
  proxy-grade (`slugkit.slugify`, `slugkit.dedupe`, no `unicodedata`). The library is
  synthetic; no real package is involved and no network is used.
