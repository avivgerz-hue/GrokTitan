#!/usr/bin/env python3
"""Run a frozen engineering acceptance suite against a candidate work directory.

Usage: python3 benchmarks/run_acceptance.py TASK_ID WORKDIR [--json] [--skip-hash-check]
                                             [--candidate-code-acknowledged]

Modes (the library function `run` is for trusted callers; the command line decides by content):
  trusted-fixture   WORKDIR is byte-identical to the task's own fixture or reference tree. Runs.
  candidate         anything else is code GrokTitan cannot vouch for. Refused (exit 2) unless
                    --candidate-code-acknowledged is given. That flag is an acknowledgement, not proof
                    of isolation: GrokTitan cannot verify that the environment is isolated, and the
                    result says so ("isolation": "unverified").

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
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

TASKS = Path(__file__).resolve().parent / "tasks"
MANIFEST = TASKS / "acceptance-manifest.json"
TIMEOUT_S = 600
MAX_CAPTURE = 1024 * 1024        # bytes of each stream kept for parsing (the tail); the rest is discarded and labelled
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


def tree_digest(root: Path) -> str:
    """Digest of a directory's regular files (relative names and contents); symlinks make it unequal on purpose."""
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if "__pycache__" in p.parts:
            continue
        if p.is_symlink():
            return "symlink:" + p.relative_to(root).as_posix()
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def workdir_mode(task: str, workdir: Path) -> str:
    """'trusted-fixture' when the work directory is exactly the task's fixture or reference, else 'candidate'."""
    have = tree_digest(workdir)
    for name in ("fixture", "reference"):
        d = TASKS / task / name
        if d.is_dir() and tree_digest(d) == have:
            return "trusted-fixture"
    return "candidate"


def _tail(path: Path) -> tuple[str, bool]:
    size = path.stat().st_size
    with open(path, "rb") as fh:
        if size > MAX_CAPTURE:
            fh.seek(size - MAX_CAPTURE)
        return fh.read().decode("utf-8", errors="replace"), size > MAX_CAPTURE


def run(task: str, workdir: Path) -> dict:
    """Run the frozen acceptance suite. Trusted callers only: see the module docstring.

    Output goes to temporary files and only the last MAX_CAPTURE bytes are read, so a noisy candidate cannot
    exhaust memory (disk use is not limited). On POSIX the child leads its own process group and the whole group
    is killed on timeout; elsewhere only the child is, and descendants may survive.
    """
    acc = TASKS / task / "acceptance"
    # Candidate code runs inside the suite: give it a minimal environment, never the
    # maintainer's tokens or credentials.
    env = {k: v for k, v in os.environ.items() if k in SAFE_ENV}
    env["TASK_DIR"] = str(workdir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    argv = [sys.executable, "-m", "unittest", "discover", "-s", str(acc), "-t", str(acc), "-p", "test_*.py"]
    with tempfile.TemporaryDirectory(prefix="titan-accept-") as tmp:
        out_p, err_p = Path(tmp) / "out", Path(tmp) / "err"
        with open(out_p, "wb") as fo, open(err_p, "wb") as fe:
            try:
                proc = subprocess.Popen(argv, cwd=str(acc), env=env, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe,
                                        start_new_session=(os.name == "posix"))
            except OSError as exc:
                return {"task": task, "result": "failed", "reason": f"could not start the test process: {exc}"}
            try:
                code = proc.wait(timeout=TIMEOUT_S)
            except subprocess.TimeoutExpired:
                _kill(proc)
                return {"task": task, "result": "failed", "reason": f"timeout after {TIMEOUT_S}s; the process was stopped",
                        "partial_output": True, "descendants_stopped": os.name == "posix"}
        stderr, truncated = _tail(err_p)
    counts = parse_counts(stderr)
    ok = code == 0 and counts["ran"] > 0
    # "FAIL: test_x (module.Class.test_x)" on 3.11+; older versions omit the method in parens.
    failed = re.findall(r"^(?:FAIL|ERROR): (\S+) \(([^)]+)\)", stderr, re.M)
    res = {"task": task, "result": "passed" if ok else "failed", **counts, "exit_status": code,
           "failed_tests": sorted({_label(name, where) for name, where in failed})}
    if truncated:
        res["output_truncated"] = True
    return res


def _kill(proc: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (OSError, ProcessLookupError):
        pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def _label(name: str, where: str) -> str:
    parts = where.split(".")
    cls = parts[-2] if parts[-1] == name and len(parts) > 1 else parts[-1]
    return f"{cls}.{name}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("task")
    ap.add_argument("workdir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--candidate-code-acknowledged", action="store_true",
                    help="run a work directory that is not the task's own fixture or reference; you assert it is "
                         "trustworthy or isolated, which GrokTitan cannot verify")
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
    mode = workdir_mode(args.task, workdir)
    if mode == "candidate" and not args.candidate_code_acknowledged:
        print("error: this work directory is not the task's own fixture or reference, so it is candidate code of unknown "
              "origin. Acceptance tests execute it with your permissions and this runner is not a sandbox, and GrokTitan "
              "cannot verify isolation. Run it only in a disposable, isolated environment you control, then re-run with "
              "--candidate-code-acknowledged. Nothing was executed.", file=sys.stderr)
        return 2
    result = run(args.task, workdir)
    result["mode"] = mode
    if mode == "candidate":
        result["isolation"] = "unverified"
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
