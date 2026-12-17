"""The only place (besides the test runner in reporting.py) where the harness starts a process.

Every call uses a fixed argument vector written in this repository: git (read-only queries), node (the
layout probe) or the current Python interpreter (this repository's own tools). Nothing here takes a
command, an argument or a path from a record, an import or a contributor's file. This is a narrow trusted
launcher, not a sandbox.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ALLOWED_GIT = {"rev-parse", "status"}


def _run(argv: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout, check=False, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None


def git(root: Path, *args: str) -> str | None:
    """Read-only git query (rev-parse or status); None when git is unavailable or fails."""
    if not args or args[0] not in ALLOWED_GIT:
        raise ValueError(f"git subcommand not allowed: {args[:1]}")
    p = _run(["git", *args], root, 20)
    return p.stdout.strip() if p is not None and p.returncode == 0 else None


def node_probe(page: Path, viewports: str) -> tuple[int, str] | None:
    """Run the repository's layout probe on a local page. None when node is missing."""
    node = shutil.which("node")
    if not node:
        return None
    p = _run([node, str(ROOT / "skills" / "titan-design" / "scripts" / "layout_probe.mjs"), str(page), "--viewports", viewports], ROOT, 120)
    return None if p is None else (p.returncode, p.stdout)


def timed_tool(argv: list[str], root: Path) -> bool:
    """Run one of this repository's own tools with the isolated interpreter flag; True when it started."""
    return _run([sys.executable, "-I", *argv], root, 300) is not None
