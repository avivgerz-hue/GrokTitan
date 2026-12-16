# Task: settings are ignored or mis-typed in the `shipper` tool

Three reports about the `shipper` command line tool (`cli.py`, `config.py`, `retry.py`):

1. "`--retries 0` has no effect: the tool still retries 3 times."
2. "With `SHIPPER_TIMEOUT=2.5` set in the environment the tool crashes with a `TypeError`."
3. "A value in `shipper.json` overrides the environment variable, but our runbook says the
   environment should win. Also, after reading one config file, later calls in the same
   process keep that file's values even when no file is given."

Intended behaviour, highest priority first:

1. command line: `--retries N`, `--timeout SECONDS`
2. environment: `SHIPPER_RETRIES`, `SHIPPER_TIMEOUT`
3. JSON config file (passed as `config_file`): keys `retries`, `timeout`
4. built-in defaults: `retries` 3, `timeout` 30.0

`retries` is an integer ≥ 0 and `timeout` a number > 0. Anything else raises
`config.ConfigError`, and its message names the setting and where the bad value came
from (for example `SHIPPER_RETRIES`). `config.load(args, env, config_file=None)` returns a dict with
`retries` (int) and `timeout` (float). `retry.plan(cfg)` returns one timeout per
attempt; the number of attempts is `retries + 1`. `cli.main(args, env)` prints
`retries=<n> timeout=<t>` and returns 0, or prints the error to stderr and returns 2.

Fix the causes, keep the public function names and return types, and add tests to
`tests/` that would have caught these problems. The project's tests run with
`python3 -m unittest discover -s tests`.
