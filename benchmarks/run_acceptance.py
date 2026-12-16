#!/usr/bin/env python3
"""Run a frozen engineering acceptance suite against a candidate work directory.

Usage: python3 benchmarks/run_acceptance.py TASK_ID WORKDIR [--json] [--skip-hash-check]

Maintainer harness, not a GrokTitan skill tool. It runs only the task's own
acceptance tests (in a child Python process, standard library unittest) with
TASK_DIR=WORKDIR. It never runs commands found in the work directory or in any
record, makes no network calls (eng-e's mock service binds 127.0.0.1 inside the
test), and writes nothing to WORKDIR itself; tests use temporary directories. The
child process gets a minimal environment (PATH, locale, temp dir), so candidate
code does not inherit tokens from environment variables. This is not a sandbox:
candidate code runs as the current user with full filesystem, process and network
access. Before running, it checks the acceptance files against
acceptance-manifest.json so an accidentally edited suite is refused; code that runs
can still change files after the check. Run untrusted candidates only in a
disposable, isolated environment.

Exit codes: 0 all tests passed, 1 a test failed or errored, 2 usage/integrity error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TASKS = Path(__file__).resolve().parent / "tasks"
MANIFEST = TASKS / "acceptance-manifest.json"
TIMEOUT_S = 600
SAFE_ENV = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "COMSPEC")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def acceptance_files(task: str) -> list[Path]:
    return sorted(p for p in (TASKS / task / "acceptance").rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts)


def build_manifest() -> dict[str, str]:
    out = {}
    for task_dir in sorted(TASKS.glob("eng-*")):
        for p in acceptance_files(task_dir.name):
            out[p.relative_to(TASKS).as_posix()] = digest(p)
    return out


def integrity_errors(task: str) -> list[str]:
    if not MANIFEST.is_file():
        return ["acceptance-manifest.json missing"]
    recorded = {k: v for k, v in json.loads(MANIFEST.read_text(encoding="utf-8")).items()
                if k.startswith(f"{task}/")}
    current = {p.relative_to(TASKS).as_posix(): digest(p) for p in acceptance_files(task)}
    errs = [f"changed: {k}" for k in sorted(recorded) if k in current and current[k] != recorded[k]]
    errs += [f"missing: {k}" for k in sorted(set(recorded) - set(current))]
    errs += [f"unrecorded: {k}" for k in sorted(set(current) - set(recorded))]
    if not recorded:
        errs.append(f"no manifest entries for {task}")
    return errs


def parse_counts(output: str) -> dict[str, int]:
    ran = re.search(r"^Ran (\d+) tests?", output, re.M)
    counts = {"ran": int(ran.group(1)) if ran else 0, "failures": 0, "errors": 0, "skipped": 0}
    for key in ("failures", "errors", "skipped"):
        m = re.search(rf"{key}=(\d+)", output)
        if m:
            counts[key] = int(m.group(1))
    return counts


def run(task: str, workdir: Path) -> dict:
    acc = TASKS / task / "acceptance"
    # Candidate code runs inside the suite: give it a minimal environment, never the
    # maintainer's tokens or credentials.
    env = {k: v for k, v in os.environ.items() if k in SAFE_ENV}
    env["TASK_DIR"] = str(workdir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(acc),
                               "-t", str(acc), "-p", "test_*.py"],
                              cwd=str(acc), env=env, capture_output=True, text=True, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return {"task": task, "result": "failed", "reason": f"timeout after {TIMEOUT_S}s"}
    counts = parse_counts(proc.stderr)
    ok = proc.returncode == 0 and counts["ran"] > 0
    # "FAIL: test_x (module.Class.test_x)" on 3.11+; older versions omit the method in parens.
    failed = re.findall(r"^(?:FAIL|ERROR): (\S+) \(([^)]+)\)", proc.stderr, re.M)
    return {"task": task, "result": "passed" if ok else "failed", **counts,
            "failed_tests": sorted({_label(name, where) for name, where in failed})}


def _label(name: str, where: str) -> str:
    parts = where.split(".")
    cls = parts[-2] if parts[-1] == name and len(parts) > 1 else parts[-1]
    return f"{cls}.{name}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("task")
    ap.add_argument("workdir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--skip-hash-check", action="store_true",
                    help="maintainers only, while editing a suite; never for recorded runs")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    if not re.fullmatch(r"eng-[a-z0-9-]+", args.task) or not (TASKS / args.task / "acceptance").is_dir():
        print(f"error: unknown task {args.task!r}", file=sys.stderr)
        return 2
    workdir = Path(args.workdir).resolve()
    if not workdir.is_dir():
        print(f"error: not a directory: {workdir}", file=sys.stderr)
        return 2
    if not args.skip_hash_check:
        errs = integrity_errors(args.task)
        if errs:
            print("error: acceptance suite integrity check failed: " + "; ".join(errs), file=sys.stderr)
            return 2
    result = run(args.task, workdir)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{result['task']}: {result['result']} ran={result.get('ran', 0)} "
              f"failures={result.get('failures', 0)} errors={result.get('errors', 0)}")
        for name in result.get("failed_tests", []):
            print(f"  - {name}")
    return 0 if result["result"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
