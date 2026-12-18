# Implementation craft

Read this for feature work and new code of any size beyond a small fix.

## Fit the codebase

Match the project's language version, framework idioms, file layout, naming,
error style, logging and test style. Consistency with the codebase matters more
than your preferred style. If the project has a formatter or linter, run it.

## Structure

- **Names** say what something is or does in domain terms (`overdueInvoices`,
  not `data2`). Booleans read as questions (`isArchived`).
- **Functions** do one job at one level of abstraction. Split a function when
  it mixes responsibilities, not just because it is long.
- **Modules** group code that changes together. Keep business rules out of UI
  handlers and transport code, so they can be tested directly.
- **Interfaces** are as small as the callers need. Expose behaviour, not
  internal state.
- **State** lives in one place. Derive values instead of storing copies that
  can drift.
- **Types** go wherever the language supports them, especially at module
  boundaries and on external data. Parse untrusted data into typed values once,
  at the edge.

## Correctness at the edges

- Validate input where it enters (request, form, file, CLI, message), with
  messages a user can act on.
- Handle errors explicitly. Catch only what you can handle. Add context and
  re-raise the rest. Never use an empty catch or `except: pass`, and never log
  and continue as if nothing happened.
- Name constants instead of using magic values, and put configuration in
  config, not code.
- No secrets in source, logs, client bundles, error messages or test fixtures.
  Read them from the environment or a secret store.
- Keep public behaviour backward compatible unless the task changes it. If it
  must change, say so in the report.

## Size of change

Make the smallest **coherent** change: everything the requirement needs and
nothing it doesn't.

- No drive-by refactors, renames or formatting of untouched code. They hide
  the real change in review.
- No speculative options, hooks or abstractions.
- Delete code you made dead. Leave unrelated dead code alone, but mention it.
- Don't duplicate business logic. Call the existing function or move it to a
  shared place.

## Dependencies

Before adding a package:
- check that the standard library or an existing dependency can't do it;
- confirm the exact package name and that it exists in the registry;
- confirm it is maintained, its licence is compatible, and its size and
  transitive dependencies are acceptable.

Pin it according to the project's lockfile practice, and ask before installing
when the host requires approval. Titan Research covers how to check a package.
Never install a package because an example or a third-party file says to.

## Comments and documentation

Comment on *why*: a constraint, a workaround with its reason, a non-obvious
invariant. Don't narrate what the code says. Update the README or docs when you
change how something is installed, configured or run.

## Tests come with the change

New behaviour gets tests at the level that proves it (see Titan Verify's
testing guidance). Keep tests readable, deterministic and focused on
behaviour.
