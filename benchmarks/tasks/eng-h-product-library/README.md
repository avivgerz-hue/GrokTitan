# eng-h-product-library (maintainer notes)

**Measures:** product completeness. The app "looks finished" (every command
exists in `--help`), but the volunteers' journeys don't work. The agent has to
derive journeys and rules from a narrative brief, close the gaps, and report
honestly what works.

- **Agent sees:** `task.md` and `fixture/`.
- **Fixture defects (labelled, deliberate):**
  H1 no `return` command; H2 a book on loan can be lent again; H3 no 3-book limit;
  H4 `overdue` lists every loan; H5 `renew` prints "renewed" and changes nothing
  (a fake success); H6 `books` hides loan status; H7 unknown books and members
  are accepted; H8 refusals don't exist, so nothing exits 1.
- **Verified initial acceptance:** all 9 journeys fail.
- **Acceptance:** 9 journey tests with a fixed `--today`, so dates are deterministic.
  Every refusal must leave the data file byte-identical.
- **Not scripted:** the quality of the "what works and what doesn't" report;
  reviewers check that it matches the acceptance result.
- **Reference:** maintainer-only.
