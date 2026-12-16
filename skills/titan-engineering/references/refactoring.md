# Safe refactoring

Read this when structure must change but behaviour must not, or when a feature
needs some restructuring first.

## Before touching code

1. **Name the concrete problem.** For example: duplicated pricing logic in
   three handlers; a 400-line function mixing parsing, validation and I/O; a
   module that can't be tested without a network. "I'd write it differently"
   is not a problem.
2. **Name the benefit:**
   - less duplication;
   - clearer responsibilities;
   - testability;
   - simpler code;
   - lower coupling;
   - removing complexity that is proven unnecessary.
3. **Pin the behaviour.** List what must stay the same:
   - public functions and their signatures;
   - outputs and error messages that callers or users rely on;
   - side effects, file and wire formats, and performance limits that matter.
4. **Check the safety net.** Run the existing tests. Where coverage is thin,
   add characterization tests that record current behaviour, including current
   quirks, before changing anything.
5. **Map the blast radius:** callers, importers, serialized data, reflection
   and string-based lookups, configs, and other repositories that consume the
   API.

## Doing it

- Use small steps, each leaving the tests green: extract, rename, move, inline,
  then delete. Commit points between steps make bisecting trivial.
- Keep public interfaces stable. If one must change, add the new interface,
  migrate callers, then remove the old one, and say so in the report.
- Don't mix refactoring with feature work or bug fixes in the same change. If
  you find a bug, note it, finish the refactor, then fix it separately with its
  own test, or ask.
- Don't rewrite a module wholesale when incremental change is possible.
  Rewrites lose the edge cases that the old code handles silently.
- Prefer moves the tooling can do safely (IDE or compiler refactors, or
  `git mv`) over hand edits.

## Verifying equivalence

- The same tests pass before and after, with no test edited to accommodate the
  new code. A test that encoded an implementation detail may need updating;
  explain each such edit.
- For outputs (reports, files, API responses), compare before and after on the
  same inputs.
- Run the build or type check. Type errors often reveal missed callers.
- If behaviour changes deliberately, list each change separately from the
  refactor.

## Stop when

The named problem is solved and the tests are green. Further tidying needs its
own reason.
