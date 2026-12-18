# Output: compact diagnostics that keep the evidence

Read this when a command prints more than you need to read, or before you put
tool output into a report.

## 1. Ask for less first

Most tools can print less: a quiet or summary flag, failures only, a file
filter, or a single test. Prefer that over printing everything and trimming
afterwards. Pipe into a line limit only when you know what you are cutting, and
say that you cut it.

## 2. What must survive

| Output | Keep |
|---|---|
| Test run | totals (passed, failed, skipped, errors) if printed; every distinct failure with its test name, location and message; the exit status |
| Build or compiler | every error with file, line and message; each distinct warning once, with a count; whether the build finished |
| Linter | every rule violation with location, grouped by rule if long |
| JSON | the fields the question needs, plus any `error`, `warning` or `status` field |
| Listing | the count and the entries that matter; say what was left out |
| Anything security-related | in full: vulnerability notices, permission or auth errors, certificate warnings |

Stack traces stay whole for the first occurrence. Later identical traces may be
counted.

## 3. What can go

- Exact repeats of a harmless line, replaced by the line and a count.
- Progress bars, spinners, download progress and timing chatter.
- Passing-test lines when totals are present.

## 4. When you can't tell

If you don't recognise the format, or a line might matter, keep it. Say
"unrecognised format; kept in full" rather than summarising. A confident summary
of output you didn't understand is a false report.

Never turn a failing command into an apparent success. The exit status and the
first failure are always part of the result.

## 5. The helper

`scripts/compact_output.py FILE` (or `-` for stdin) reads output that already
exists. It never runs a command. It:

- groups exact repeated lines with a count;
- keeps every line that looks like an error, failure, warning, traceback,
  security or permission message, with its neighbours;
- extracts test totals for formats it recognises (unittest, pytest, Jest-like
  summaries) and says which format it matched, or that it matched none;
- applies a line limit only to unimportant lines and marks every cut with
  `[... N lines omitted ...]`;
- prints a header with original and compacted size in characters and lines,
  the transformations applied, and warnings about anything omitted.

`--json` prints the same as structured data. `--max-lines N` sets the limit.
The sizes are characters and lines, not tokens.

## 6. In the report

Quote the important lines exactly. Give the totals as printed. Point to the full
log if it was saved. Say what was omitted.
