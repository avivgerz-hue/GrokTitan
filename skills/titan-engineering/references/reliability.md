# Reliability, change impact and contracts

Read this when a change touches shared code, an interface, stored data or a user
journey, or when "what could break?" is a real question. Skip it for a local
edit whose callers you have already read.

## 1. Change impact

Before a substantial change, list what the change can reach:

- files you will edit and the public names they export
- their callers and importers, and the tests that exercise them
- stored data, configuration keys and environment variables involved
- visible behaviour: output formats, messages, URLs, command-line flags
- compatibility promises: who else depends on the old behaviour

`python3 scripts/repo_map.py ROOT --impact PATH...` lists static importers, related
tests and config mentions. It sees only static imports, so dynamic loading,
plugins and string lookups are invisible to it. "No dependents found" is a
reason to search by name (`grep` the symbol), not a conclusion. Write the result
as a short list in your notes or report; for a one-file change with read callers
write nothing. Higher risk (data, security, shared interfaces) means choosing
the checks before editing: which existing tests must stay green, which new test
pins the changed behaviour.

## 2. Keep the architecture coherent

Read how the project already does the thing before adding a layer, service, data
store, state manager or convention. Reuse an existing abstraction when it fits;
say why when it does not (it forces a workaround, it is wrong for this data) and
change it deliberately, not by adding a parallel one. Do not copy a poor pattern
just because it exists, and do not refactor the neighbourhood unasked.

| Context | Bias |
|---|---|
| small utility | functions and one file; no framework |
| frontend only | local state first; add a store when state is shared across distant parts |
| full stack | one source of truth per fact; the server enforces rules, the client explains them |
| data tool | explicit input and output formats; validate at the edge; keep steps re-runnable |
| command-line app | exit codes, stdout for data, stderr for messages |
| existing monolith | extend its seams; extract only when a change forces it |
| modular app | respect module boundaries and the direction of dependencies |
| external service | one adapter at the edge; keep vendor shapes out of the core |

These are starting points, not requirements.

## 3. Anticipate failure in proportion to consequence

A local script and a payment system deserve different care. Ask what the worst
realistic failure costs: lost data, wrong money, exposed data, a blocked user, or
a rerun. Spend checks where that cost is high. Label each point as **observed**
(you saw it fail) or **anticipated** (it could). Never present an anticipated risk
as a found bug.

`python3 scripts/patterns.py select --tag TAG [--tag TAG] --category C --risk R --stage plan`
returns a few failure modes and pattern cards with the reason each was chosen.
Choose tags yourself (`patterns.py tags` lists them); no tags returns nothing.
Cards are reference reasoning: check them against the project before applying.

## 4. States

Interactive features fail on the paths nobody drew. List the states the feature
really has (initial, loading, empty, ready, editing, saving, success, recoverable
error, blocking error) and what moves between them. Check duplicate actions,
cancel, retry and what survives a reload. If the model is non-trivial, write it
as a `state-model` record and run `python3 ../titan-verify/scripts/artifacts.py state-model FILE`:
it finds undefined or unreachable states and missing failure or recovery paths.
That checks the model, not the implementation; tests of the real behaviour are
still required.

## 5. Contracts between parts

Before connecting parts built separately, write down what each side sends and
expects: inputs, outputs, error shapes, units, ids, null handling. For a local
module read its real definition and callers. For an external API read the
documentation for the installed version and, where possible, a real response.
Do not guess at behaviour. Reuse the project's existing schemas; add one only
where none exists.

## 6. Regression discipline

1. Name the behaviour that must not change.
2. Find the existing tests that cover it; run them first.
3. Add a test that fails without your change and passes with it (table-driven
   when inputs vary; boundaries: zero, one, max, just over, empty, duplicate).
4. Run the affected existing tests again after the change.
5. Keep the evidence (command and result), and never edit a test to make it pass.

Use the test tools the project already has. Do not add a dependency for this.
