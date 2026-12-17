"""The only place (besides the test runner in reporting.py) where the harness starts a process.

Every call uses a fixed argument vector written in this repository: git (read-only queries), node (the
layout probe) or the current Python interpreter (this repository's own tools). Nothing here takes a
command, an argument or a path from a record, an import or a contributor's file. This is a narrow trusted
launcher, not a sandbox.

What it guarantees
  * No shell: argument vectors only, standard input closed.
  * A reduced environment (PATH, locale, temporary directory; HOME and the browser location only for node).
    Tokens in the parent's environment are not passed on.
  * A timeout. On POSIX the child leads its own process group and the whole group is killed when the time
    runs out; on other systems only the child is, and descendants may survive.
  * Output is read from temporary files and only the last MAX_OUTPUT bytes are kept (`truncated` says so).
  * The outcome is explicit (`ok`, `nonzero`, `timeout`, `missing`, `error`) and keeps the exit status. A
    timeout or a missing program is never reported as success.
What it does not guarantee
  * Isolation from the filesystem, network or other processes, or limits on CPU, memory or disk.
  * That the program it starts is trustworthy: PATH is searched for git and node.
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ALLOWED_GIT = {"rev-parse", "status"}
MAX_OUTPUT = 1024 * 1024
BASE_ENV = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "TEMP", "TMP", "SYSTEMROOT", "COMSPEC")
NODE_ENV = ("HOME", "USERPROFILE", "PLAYWRIGHT_BROWSERS_PATH", "NODE_PATH")


@dataclass
class Outcome:
    status: str                  # ok | nonzero | timeout | missing | error
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""
    truncated: bool = False
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def _env(extra: tuple[str, ...] = ()) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k in BASE_ENV + extra}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def _tail(path: Path) -> tuple[str, bool]:
    size = path.stat().st_size
    with open(path, "rb") as fh:
        if size > MAX_OUTPUT:
            fh.seek(size - MAX_OUTPUT)
        return fh.read().decode("utf-8", errors="replace"), size > MAX_OUTPUT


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


def run_fixed(argv: list[str], cwd: Path, timeout: int, env_extra: tuple[str, ...] = ()) -> Outcome:
    """Run one fixed argument vector. Only functions in this module call it."""
    if not cwd.is_dir():
        return Outcome("error", detail=f"working directory does not exist: {cwd.name}")
    with tempfile.TemporaryDirectory(prefix="titan-proc-") as tmp:
        out_p, err_p = Path(tmp) / "out", Path(tmp) / "err"
        with open(out_p, "wb") as fo, open(err_p, "wb") as fe:
            try:
                proc = subprocess.Popen(argv, cwd=cwd, env=_env(env_extra), stdin=subprocess.DEVNULL, stdout=fo, stderr=fe,
                                        start_new_session=(os.name == "posix"))
            except FileNotFoundError:
                return Outcome("missing", detail=f"program not found: {Path(argv[0]).name}")
            except OSError as exc:
                return Outcome("error", detail=f"could not start {Path(argv[0]).name}: {exc.strerror or exc}")
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                _kill(proc)
                out, trunc = _tail(out_p)
                return Outcome("timeout", None, out, _tail(err_p)[0], trunc, f"stopped after {timeout}s; output is partial")
        out, t1 = _tail(out_p)
        err, t2 = _tail(err_p)
    return Outcome("ok" if code == 0 else "nonzero", code, out, err, t1 or t2)


def git(root: Path, *args: str) -> str | None:
    """Read-only git query (rev-parse or status); None when git is unavailable, times out or fails."""
    if not args or args[0] not in ALLOWED_GIT:
        raise ValueError(f"git subcommand not allowed: {args[:1]}")
    o = run_fixed(["git", *args], root, 20)
    return o.stdout.strip() if o.ok else None


def node_probe(page: Path, viewports: str) -> tuple[int, str] | None:
    """Run the repository's layout probe on a local page.

    None when node is missing or the probe could not be started; (-1, "") when it timed out (the page is
    left untested, never treated as passing).
    """
    node = shutil.which("node")
    if not node:
        return None
    o = run_fixed([node, str(ROOT / "skills" / "titan-design" / "scripts" / "layout_probe.mjs"), str(page), "--viewports", viewports],
                  ROOT, 120, NODE_ENV)
    if o.status == "timeout":
        return -1, ""
    if o.status in ("missing", "error"):
        return None
    return o.returncode, o.stdout


def timed_tool(argv: list[str], root: Path) -> Outcome:
    """Run one of this repository's own tools with the isolated interpreter flag and report how it ended."""
    return run_fixed([sys.executable, "-I", *argv], root, 300)


CONTRAST_PARITY = ROOT / "website" / "tests" / "contrast_parity.mjs"


def node_contrast_parity(fixtures: Path) -> tuple[int, str] | None:
    """Run the website's contrast parity check (a fixed repository script) on a fixtures file.

    Same return convention as node_probe: None when node is missing, (-1, "") on timeout.
    """
    node = shutil.which("node")
    if not node:
        return None
    o = run_fixed([node, str(CONTRAST_PARITY), str(fixtures)], ROOT, 60)
    if o.status == "timeout":
        return -1, ""
    if o.status in ("missing", "error"):
        return None
    return o.returncode, o.stdout


INTERACTION_PROBE = ROOT / "skills" / "titan-design" / "scripts" / "interaction_probe.mjs"


def node_interaction(page: Path, spec: Path) -> tuple[int, str] | None:
    """Run the repository's interaction probe with a spec file, on a local page (trusted maintainer fixtures).

    Same return convention as node_probe: None when node is missing, (-1, "") on timeout.
    """
    node = shutil.which("node")
    if not node:
        return None
    o = run_fixed([node, str(INTERACTION_PROBE), str(page), str(spec)], ROOT, 120, NODE_ENV)
    if o.status == "timeout":
        return -1, ""
    if o.status in ("missing", "error"):
        return None
    return o.returncode, o.stdout
