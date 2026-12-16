#!/usr/bin/env python3
"""Compact tool output that already exists, keeping every material diagnostic.

Reads a file or stdin. It never runs the command that produced the output and
never sends it anywhere. Every change is reported: original and compacted size
in characters and lines, the transformations applied, what was preserved and
what was omitted. Sizes are characters and lines, not tokens.

What it does:
  - groups exact repeated lines into one line with a count;
  - drops progress-bar and spinner lines (counted);
  - keeps every line that looks like an error, failure, warning, traceback,
    security or permission message (several languages), with one line of
    context, and the last lines of the output;
  - extracts test totals for formats it recognises, and says which matched;
  - only if still over --max-lines, omits unimportant lines and marks each cut.
  - with --json-fields, selects fields from JSON input (plus error/warning/
    status fields); invalid JSON is reported and compacted as text instead.

Usage:
    python3 compact_output.py FILE|- [--max-lines N] [--exit-code N] [--json-fields a,b] [--json]
Exit code: 0 compacted, 1 unsupported input (binary or too large), 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

MAX_INPUT_BYTES = 20 * 1024 * 1024
MAX_LINE_CHARS = 4000
TAIL_KEEP = 3

IMPORTANT = re.compile(
    r"error|fail|exception|traceback|warn|fatal|panic|critical|denied|permission|unauthori[sz]ed|forbidden|"
    r"secur|vulnerab|cve-\d|deprecat|assert|segmentation fault|core dumped|timed? ?out|exit (code|status)|"
    r"refused|abort|not found|cannot|can't|unable|invalid|undefined|"
    r"fehler|warnung|erreur|échec|avertissement|errore|avviso|advertencia|falló|fallo|erro\b|aviso|"
    r"ошибк|предупрежд|сбой|エラー|警告|失敗|错误|错誤|失败|警告|오류|경고|실패",
    re.I)
SECURITY = re.compile(r"secur|vulnerab|cve-\d|denied|permission|unauthori[sz]ed|forbidden|certificate|credential", re.I)
PROGRESS = re.compile(r"\[[=#>\-. ]{8,}\]\s*\d{1,3}(\.\d+)?%|\d{1,3}(\.\d+)?%\s*\|[█▉▊▋▌▍▎▏ #=-]+\||^\s*[|/\\-]\s*$")
PASSING = re.compile(r"\.\.\. ok$|\bPASSED\b|^\s*(✓|√|PASS)\s")
TRACE_START = re.compile(r"^Traceback \(most recent call last\):|^\s+at .+\(.+:\d+(:\d+)?\)$")

TEST_FORMATS = [
    ("unittest", re.compile(r"^Ran (?P<ran>\d+) tests? in [\d.]+s"), None),
    ("pytest", re.compile(r"^=+ (?P<summary>.*\d+ (passed|failed|error|errors|skipped).*?) in [\d.]+s.*=+$"), None),
    ("jest-like", re.compile(r"^Tests:\s+(?P<summary>.*\d+ total)"), None),
    ("go-test", re.compile(r"^(?P<status>ok|FAIL)\s+\S+\s+[\d.]+s"), None),
]
UNITTEST_RESULT = re.compile(r"^(OK|FAILED)(?: \((?P<detail>[^)]*)\))?$")


@dataclass
class Result:
    source: str
    original_chars: int
    original_lines: int
    compacted_chars: int = 0
    compacted_lines: int = 0
    format: str = "none recognised"
    tests: dict = field(default_factory=dict)
    exit_status: str = "not supplied"
    transformations: list[str] = field(default_factory=list)
    preserved: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    status: str = "compacted"
    output: str = ""


def detect_tests(lines: list[str]) -> tuple[str, dict]:
    found, tests = "none recognised", {}
    for line in lines:
        s = line.strip()
        for name, rx, _ in TEST_FORMATS:
            m = rx.match(s)
            if not m:
                continue
            found = name
            if name == "unittest":
                tests["ran"] = int(m.group("ran"))
            elif name == "go-test":
                tests.setdefault("packages", []).append(m.group("status"))
            else:
                for n, word in re.findall(r"(\d+) (passed|failed|errors?|skipped|total|todo|xfailed|xpassed)", m.group("summary")):
                    tests[word.rstrip("s") if word == "errors" else word] = int(n)
        m = UNITTEST_RESULT.match(s)
        if m and found == "unittest":
            tests["result"] = m.group(1)
            for k, v in re.findall(r"(\w+)=(\d+)", m.group("detail") or ""):
                tests[k] = int(v)
    return found, tests


def important_mask(lines: list[str]) -> tuple[list[bool], int]:
    mask = [bool(IMPORTANT.search(l)) for l in lines]
    traces = 0
    i = 0
    while i < len(lines):  # keep whole traceback blocks: header, indented frames, final exception line
        if TRACE_START.match(lines[i]):
            traces += lines[i].startswith("Traceback")
            j = i + 1
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
                j += 1
            for k in range(i, min(j + 1, len(lines))):
                mask[k] = True
            i = j + 1
        else:
            i += 1
    keep = list(mask)
    for i, imp in enumerate(mask):  # one line of context either side
        if imp:
            for k in (i - 1, i + 1):
                if 0 <= k < len(lines):
                    keep[k] = True
    nonblank = [i for i, l in enumerate(lines) if l.strip()]
    for i in nonblank[-TAIL_KEEP:]:
        keep[i] = True
    return keep, traces


def compact_text(text: str, source: str, max_lines: int, exit_code: int | None) -> Result:
    raw_lines = text.splitlines()
    r = Result(source, len(text), len(raw_lines))
    r.format, r.tests = detect_tests(raw_lines)
    if exit_code is not None:
        r.exit_status = str(exit_code)
    else:
        m = None
        for line in raw_lines:
            m = re.search(r"exit (?:code|status)[:= ]+(-?\d+)", line, re.I) or m
        if m:
            r.exit_status = f"{m.group(1)} (read from output)"

    lines, long_cut = [], 0
    for line in raw_lines:
        if len(line) > MAX_LINE_CHARS:
            long_cut += 1
            line = line[:MAX_LINE_CHARS] + f" [... line cut: {len(line) - MAX_LINE_CHARS} more characters ...]"
        lines.append(line)
    if long_cut:
        r.transformations.append(f"cut {long_cut} line(s) longer than {MAX_LINE_CHARS} characters (marked)")
        r.warnings.append("some very long lines were cut; their ends are not shown")

    progress = [i for i, l in enumerate(lines) if PROGRESS.search(l) and not IMPORTANT.search(l)]
    if progress:
        drop = set(progress)
        lines = [l for i, l in enumerate(lines) if i not in drop]
        r.transformations.append(f"dropped {len(progress)} progress-bar or spinner line(s)")

    if r.format != "none recognised" and r.tests:
        passing = [l for l in lines if PASSING.search(l) and not IMPORTANT.search(l)]
        if passing:
            lines = [l for l in lines if not (PASSING.search(l) and not IMPORTANT.search(l))]
            r.transformations.append(f"dropped {len(passing)} passing-test line(s); the totals above cover them")

    counts: dict[str, int] = {}
    order: list[str] = []
    for line in lines:
        if line not in counts:
            order.append(line)
        counts[line] = counts.get(line, 0) + 1
    repeated = sum(c - 1 for l, c in counts.items() if c > 1 and l.strip())
    unique = [l if counts[l] == 1 or not l.strip() else f"{l}  [repeated {counts[l]}x]" for l in order]
    if repeated:
        r.transformations.append(f"grouped {repeated} exact repeated line(s) under their first occurrence, with counts "
                                 "(original order of repeats not shown)")

    keep, traces = important_mask(order)
    n_err = sum(1 for l in order if re.search(r"error|fail|exception|fatal|panic|fehler|erreur|ошибк|エラー|错误|失败", l, re.I))
    n_warn = sum(1 for l in order if re.search(r"warn|deprecat|warnung|avertissement|предупрежд|警告|경고", l, re.I))
    n_sec = sum(1 for l in order if SECURITY.search(l))
    r.preserved = {"error_or_failure_lines": n_err, "warning_lines": n_warn, "security_lines": n_sec,
                   "tracebacks": traces, "important_lines_kept": sum(keep)}

    body: list[str] = unique
    if len(unique) > max_lines:
        budget = max(max_lines - sum(keep), 0)
        head = budget // 2
        optional = [i for i, k in enumerate(keep) if not k]
        allowed = set(optional[:head]) | set(optional[len(optional) - (budget - head):] if budget - head else [])
        body, gap = [], 0
        for i, line in enumerate(unique):
            if keep[i] or i in allowed:
                if gap:
                    body.append(f"[... {gap} lines omitted ...]")
                    gap = 0
                body.append(line)
            else:
                gap += 1
        if gap:
            body.append(f"[... {gap} lines omitted ...]")
        omitted = len(unique) - sum(1 for i in range(len(unique)) if keep[i] or i in allowed)
        r.transformations.append(f"omitted {omitted} unimportant line(s) to fit --max-lines {max_lines}; each cut is marked")
        r.warnings.append("omitted lines matched no error, warning, failure or security pattern; diagnostics in an "
                          "unrecognised wording could be among them; read the full output if in doubt")
        if sum(keep) > max_lines:
            r.warnings.append(f"important lines alone exceed --max-lines {max_lines}; all were kept")
    if r.format == "none recognised":
        r.warnings.append("no test-summary format recognised; totals not extracted")
    if r.exit_status == "not supplied":
        r.warnings.append("exit status not supplied; pass --exit-code to record it")
    if not r.transformations:
        r.transformations.append("none: output already within limits and without repeats")
    r.output = "\n".join(body)
    r.compacted_chars, r.compacted_lines = len(r.output), len(body)
    return r


def select_json(text: str, source: str, fields: list[str]) -> Result | None:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    r = Result(source, len(text), len(text.splitlines()), format="json")
    keep = set(fields) | {"error", "errors", "warning", "warnings", "status", "message"}

    def pick(node):
        if isinstance(node, dict):
            return {k: v for k, v in node.items() if k in keep}
        if isinstance(node, list):
            return [pick(x) for x in node]
        return node

    out = pick(data)
    dropped = sorted({k for n in (data if isinstance(data, list) else [data]) if isinstance(n, dict) for k in n} - keep)
    r.output = json.dumps(out, indent=1, ensure_ascii=False)
    r.compacted_chars, r.compacted_lines = len(r.output), len(r.output.splitlines())
    r.transformations.append(f"selected fields {sorted(keep & set(fields))} plus any error/warning/status/message fields")
    if dropped:
        r.warnings.append(f"fields omitted: {dropped[:20]}")
    return r


def header(r: Result) -> str:
    pct = 100 - round(100 * r.compacted_chars / r.original_chars) if r.original_chars else 0
    lines = [f"[compact_output] source: {r.source} (full output is there; nothing was run)",
             f"[compact_output] original: {r.original_chars} chars, {r.original_lines} lines; "
             f"compacted: {r.compacted_chars} chars, {r.compacted_lines} lines ({pct}% fewer characters)",
             f"[compact_output] format: {r.format}" + (f"; tests: {json.dumps(r.tests)}" if r.tests else ""),
             f"[compact_output] exit status: {r.exit_status}",
             "[compact_output] transformations: " + "; ".join(r.transformations)]
    if r.preserved:
        lines.append("[compact_output] preserved: " + ", ".join(f"{k}={v}" for k, v in r.preserved.items()))
    lines += [f"[compact_output] WARNING: {w}" for w in r.warnings]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compact existing tool output without losing diagnostics.")
    ap.add_argument("input", help="file with the output, or '-' for stdin")
    ap.add_argument("--max-lines", type=int, default=200)
    ap.add_argument("--exit-code", type=int, help="exit status of the command, if known")
    ap.add_argument("--json-fields", help="comma-separated fields to keep from JSON input")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    args = ap.parse_args(argv)
    if args.max_lines < 10:
        print("error: --max-lines must be at least 10", file=sys.stderr)
        return 2
    try:
        data = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1) if args.input == "-" else Path(args.input).read_bytes()
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    source = "stdin" if args.input == "-" else args.input
    if len(data) > MAX_INPUT_BYTES or b"\x00" in data[:65536]:
        reason = "larger than 20 MiB" if len(data) > MAX_INPUT_BYTES else "looks binary"
        print(f"[compact_output] unsupported input ({reason}); nothing compacted, read the original", file=sys.stderr)
        return 1
    text = data.decode("utf-8", errors="replace")
    r = None
    if args.json_fields:
        r = select_json(text, source, [f for f in args.json_fields.split(",") if f])
        if r is None:
            r = compact_text(text, source, args.max_lines, args.exit_code)
            r.warnings.insert(0, "input is not valid JSON; --json-fields ignored and compacted as text")
            r.status = "fallback_text"
    if r is None:
        r = compact_text(text, source, args.max_lines, args.exit_code)
    if "�" in text:
        r.warnings.append("input had bytes that are not UTF-8; they are shown as U+FFFD")
    if args.json:
        print(json.dumps(asdict(r), indent=2, ensure_ascii=False))
    else:
        print(header(r) + "\n---\n" + r.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
