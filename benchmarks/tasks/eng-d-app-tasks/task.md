# Task: finish the todo app

`todo.py` is the start of a command-line task list for one person. Finish it so it
is genuinely usable day to day. Use only the Python standard library.

Commands (all accept `--db PATH`, default `todo.json`, placed before the command):

- `todo.py add TITLE [--due YYYY-MM-DD]` adds a task and prints `added #ID`. IDs
  are positive integers, assigned in order and never reused, even after a delete.
- `todo.py list [--all]` prints open tasks, one per line, as `#ID [ ] TITLE` (with
  ` (due YYYY-MM-DD)` appended when there is a due date). `--all` also shows done
  tasks as `#ID [x] TITLE`. With nothing to show it prints `no tasks`.
- `todo.py done ID` marks a task done and prints `done #ID`.
- `todo.py delete ID` removes a task and prints `deleted #ID`.

Tasks must survive between runs. Mistakes (an unknown ID, an empty title, a bad
date, a damaged data file) must produce a one-line message on stderr starting with
`error:` and exit status 1, never a traceback, and must not destroy existing data.
