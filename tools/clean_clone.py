#!/usr/bin/env python3
"""Verify the COMMITTED source from a fresh local clone, not from your working directory.

    python3 tools/clean_clone.py [--rev REV] [--steps a,b,...] [--pythons 3.11,3.12,3.13] [--keep] [--json]

Why: a working directory can contain files that git ignores or that were never added. In Milestone 10 a
benchmark directory excluded by an ignore rule passed every local check and failed in a fresh clone. This tool
clones the repository to a temporary folder (a local clone: no network, no remote), checks out REV (default
HEAD), and runs the same commands the CI workflow runs, there. It also lists files that git ignores in your
working directory (other than caches) because those exist for you but not for anyone else.

It starts only fixed commands (git, and Python interpreters found on PATH as python3.X), with a reduced
environment, a timeout per step, and reads nothing from the repository to decide what to run. Uncommitted
changes are NOT tested: commit first. A pass here is a LOCAL reproduction of CI, not evidence that a remote CI
run happened.

Exit codes: 0 every selected step passed, 1 a step failed, 2 usage or clone error.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_KEYS = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "COMSPEC")
CACHE_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache"}

# name -> (argument vector after the interpreter, timeout seconds). Fixed here; never read from the repository.
STEPS: dict[str, tuple[list[str], int]] = {
    "integrity": (["tools/titan_eval.py", "integrity", "--selfcheck"], 300),
    "skills": (["tools/validate_skills.py", "--strict-spec"], 120),
    "registry": (["tools/titan_registry.py"], 120),
    "context-audit": (["tools/context_audit.py"], 120),
    "compat-matrix": (["tools/compat_matrix.py", "--check"], 120),
    "ref-graph": (["tools/ref_graph.py"], 120),
    "claims": (["tools/titan_eval.py", "claims"], 120),
    "register": (["tools/titan_eval.py", "register"], 120),
    "comprehensive": (["tools/titan_eval.py", "suite", "comprehensive"], 600),
    "release-check": (["tools/release.py", "check"], 300),
    "release-rehearsal": (["tools/release.py", "rehearse"], 300),
    "website": (["tools/titan_site.py", "check"], 300),
}


def _env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k in ENV_KEYS}
    env.update(PYTHONDONTWRITEBYTECODE="1", GIT_TERMINAL_PROMPT="0")
    return env


def _run(argv: list[str], cwd: Path, timeout: int) -> tuple[str, int | None, str]:
    t0 = time.monotonic()
    try:
        p = subprocess.run(argv, cwd=cwd, env=_env(), capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return "missing", None, f"program not found: {argv[0]}"
    except subprocess.TimeoutExpired:
        return "timeout", None, f"stopped after {timeout}s"
    tail = "\n".join((p.stdout + p.stderr).strip().splitlines()[-4:])
    return ("ok" if p.returncode == 0 else "failed"), p.returncode, f"{tail} ({time.monotonic() - t0:.0f}s)"


def ignored_files(root: Path) -> list[str] | None:
    """Files git ignores in the working directory, other than caches. None when git cannot say."""
    st, _, _ = _run(["git", "rev-parse", "--git-dir"], root, 20)
    if st != "ok":
        return None
    p = subprocess.run(["git", "ls-files", "--others", "--ignored", "--exclude-standard"], cwd=root, env=_env(),
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        return None
    return sorted(f for f in p.stdout.splitlines() if f and not CACHE_PARTS & set(Path(f).parts))


def available_pythons(wanted: list[str]) -> tuple[dict[str, str], list[str]]:
    found, missing = {}, []
    for v in wanted:
        exe = shutil.which(f"python{v}")
        (found.__setitem__(v, exe) if exe else missing.append(v))
    return found, missing


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--steps", default=",".join([*STEPS, "tests"]), help="comma-separated subset of: " + ", ".join(STEPS) + ", tests")
    ap.add_argument("--pythons", default="3.11,3.12,3.13", help="versions to run the test suite on (those on PATH)")
    ap.add_argument("--keep", action="store_true", help="keep the clone and print its path")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    wanted = [s for s in a.steps.split(",") if s]
    unknown = [s for s in wanted if s not in STEPS and s != "tests"]
    if unknown or not wanted:
        print(f"error: unknown step(s): {', '.join(unknown) or '(none given)'}", file=sys.stderr)
        return 2
    report: dict = {"schema": "groktitan-clean-clone/1", "rev_requested": a.rev, "steps": [], "note":
                    "Local reproduction of the CI commands from a fresh local clone of committed source."}
    tmp = Path(tempfile.mkdtemp(prefix="titan-clean-clone-"))
    clone = tmp / "clone"
    try:
        st, _, msg = _run(["git", "clone", "--quiet", "--no-hardlinks", "--local", str(ROOT), str(clone)], tmp, 300)
        if st == "ok":
            st, _, msg = _run(["git", "checkout", "--quiet", "--detach", a.rev], clone, 60)
        if st != "ok":
            print(f"error: could not prepare the clone: {msg}", file=sys.stderr)
            return 2
        rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=clone, env=_env(), capture_output=True, text=True).stdout.strip()
        report["rev"] = rev
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, env=_env(), capture_output=True, text=True).stdout.strip()
        report["working_tree_clean"] = not dirty
        ign = ignored_files(ROOT)
        report["ignored_files_in_working_tree"] = ign
        failed = False

        def record(name: str, status: str, code: int | None, detail: str) -> None:
            nonlocal failed
            failed |= status != "ok"
            report["steps"].append({"step": name, "status": status, "exit_status": code, "detail": detail})

        for s in wanted:
            if s == "tests":
                found, missing = available_pythons([v for v in a.pythons.split(",") if v])
                report["pythons_missing"] = missing
                for v, exe in found.items():
                    record(f"tests python{v}", *_run([exe, "-m", "unittest", "discover", "-s", "tests"], clone, 900))
            else:
                argv_, timeout = STEPS[s]
                record(s, *_run([sys.executable, *argv_], clone, timeout))
        report["passed"] = not failed
        if a.keep:
            report["clone"] = str(clone)
    finally:
        if not a.keep:
            shutil.rmtree(tmp, ignore_errors=True)
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Clean-clone check of {report['rev'][:10]} (local reproduction; uncommitted changes are not tested)")
        if not report["working_tree_clean"]:
            print("WARNING: the working tree has uncommitted changes; they were NOT part of this check")
        if report["ignored_files_in_working_tree"]:
            print(f"WARNING: {len(report['ignored_files_in_working_tree'])} ignored file(s) exist only in your working directory, "
                  "for example: " + ", ".join(report["ignored_files_in_working_tree"][:3]))
        for r in report["steps"]:
            print(f"  {r['status']:8} {r['step']}")
            if r["status"] != "ok":
                print("           " + r["detail"].replace("\n", "\n           "))
        if report.get("pythons_missing"):
            print("  not available (not run, not claimed): python" + ", python".join(report["pythons_missing"]))
        print("PASSED" if report["passed"] else "FAILED")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
