# Understanding an unfamiliar repository

Read this before changing a codebase you haven't worked in. The aim is to learn
just enough to make a correct change: not everything, and not nothing.

## What to establish

| Question | Where to look |
|---|---|
| What is this project for? | README opening, package description, top-level docs |
| Language, framework, versions | manifests (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, `Gemfile`) and lockfiles |
| How do you build, run and test it? | manifest scripts, `Makefile`, CI workflow files, CONTRIBUTING |
| Where does execution start? | entry files, the framework's router, the `main` or `bin` fields in manifests |
| How is the code organised? | top-level directories, then the import graph around your task |
| What conventions apply? | lint and format configs, neighbouring code, existing tests |
| What must you not break? | tests, public APIs, migrations, configs used in deployment |
| What has the user changed? | `git status` and `git diff` before you edit; never overwrite their work |
| What rules apply here? | `AGENTS.md`, `CONTRIBUTING`, docs/ADRs, comments on the code you touch |

## Search first, then follow the thread

1. Run the inventory if the repository is new to you:
   `python3 scripts/repo_inventory.py ROOT`. It lists manifests, scripts, test
   folders, config files and entry-point candidates. It does not understand the
   architecture: names are hints.
2. Search for the words in the task: feature names, error messages, routes,
   component names and table names.
3. Open the hits that matter, then follow imports and callers one or two hops
   out. Stop when you know where the change goes and what depends on it.
4. Read the tests for that area. They show intended behaviour and how to run it.
5. Run the existing tests for the area once before changing anything, when a
   shell is available. A pre-existing failure is a fact to report, not to fix
   silently.

Don't read every file in a directory, open generated, vendored or minified code,
or reread files whose content you already know.

## Facts, inferences, assumptions

Write the working picture in three short lists (APEX), or keep them in mind
(ECO):

- **Facts:** "Tests run with `pytest`; 212 pass on main" (you ran it).
- **Inferences:** "Orders probably flow through `services/orders.py`" (from
  imports, unconfirmed).
- **Assumptions:** "The `legacy_` endpoints are unused; leaving them untouched."

Promote an inference to a fact before relying on it for anything risky.

## Reuse before writing

Before adding a helper, component, hook, client or validation routine, search
for an existing one. Two date formatters or two API clients in one codebase are
a defect. If an existing utility is close but not quite right, extend it in its
own module rather than forking a copy, and only when the change is small.
