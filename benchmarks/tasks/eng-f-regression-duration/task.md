# Task: timeouts configured as "1h30m" are wrong

Users configure job timeouts as text, for example `"1h30m"` or `"2d 4h"`. A user
reports that a job set to `"1h30m"` was killed after 30 minutes.

Fix `parse_duration` in `duration.py` and add a regression test to
`tests/test_duration.py` that would have caught this bug. The project's tests run
with `python3 -m unittest discover -s tests`.

The accepted format: one or more `<number><unit>` parts (units `d`, `h`, `m`, `s`,
case-insensitive), optionally separated by spaces, each unit at most once. Anything
else (unknown units, stray characters such as `"1h30"` or `"abc"`, repeated units,
empty input) raises `ValueError`.
