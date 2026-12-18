# Context: levels, staged loading and handoffs

Read this when the repository or the reference set is large, or a task runs
long enough that context could crowd out the work.

## 1. Five levels of context

| Level | What | When it is read |
|---|---|---|
| 0 Discovery | skill names and descriptions | always (the host's skill list) |
| 1 Essentials | Core `SKILL.md` | when a substantive task starts |
| 2 Specialist | the entry points and mode files the route loads | when the route names them |
| 3 On demand | deep references, facets, examples | when a concrete decision needs them |
| 4 Evidence and tools | scripts, logs, records, diffs | run or read for a specific check |

Level 0 is paid on every request by every installed skill, so descriptions stay
short. Level 1 is paid by every substantive task. Each later level is paid only
when it changes a decision.

## 2. Load skills in stages, not all at once

A large task does not need every specialist at the start. Load each one at the
stage it serves:

1. **Product** (if routed): write or update the brief. The brief now carries
   audience, purpose, journeys and non-goals.
2. **Design:** read the brief, then the design mode files. Don't restate the
   brief.
3. **Engineering:** take the accepted requirements and the acceptance criteria
   as given. Don't re-derive them.
4. **Verify:** check against the acceptance contract. Don't rewrite it.

Each handoff is an artifact, not a paraphrase: the brief, the acceptance
contract, the decision record. One source of truth per fact; the next stage
points to it.

## 3. Discover a repository in increasing detail

1. List the top level and read the manifest (`package.json`, `pyproject.toml`,
   `go.mod`, and so on). An inventory script, if a skill provides one, gives
   this in one call.
2. Find entry points: the main module, routes, the CLI, the test runner config.
3. Search for what the task names: the error text, the symbol, the route or the
   UI string. Use the host's search tool; it is usually enough.
4. Read the matching region with a little context, not the whole file.
5. Follow imports or calls only as far as the change reaches.

Don't read dependency folders, lockfiles line by line, build output, minified
or generated files, binaries, archives or old logs unless the task is about
them. Don't open secrets files (`.env`, keys, credential stores); note that they
exist if it matters.

## 4. Planning a context budget

A budget is advisory. Use it to notice waste, not to refuse work:

- Count what you plan to read: files, and their size in characters or lines.
- Prefer one targeted read over three speculative ones.
- If a needed file is large, read the section that matters and note the rest.
- If the plan keeps growing, stop and re-scope with the user instead of reading
  everything.

In the GrokTitan repository, `tools/context_plan.py` prints the planned files
for a route with reasons and estimated sizes. Its numbers are characters / 4,
an estimate, and a plan is not proof of what a host loaded.

## 5. Long tasks

- After each stage, write the established facts in a few lines: decisions,
  changed files, check results. Keep errors and decisions verbatim.
- If the host compacts context, re-read the brief or contract, not the whole
  history.
- If work will continue in another session and the user wants notes kept, use
  Titan Memory's handoff instead of a transcript.
