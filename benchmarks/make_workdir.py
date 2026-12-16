#!/usr/bin/env python3
"""Create a candidate work directory for an engineering task (maintainers only).

Usage: python3 benchmarks/make_workdir.py TASK_ID DEST [--reference]

Copies the task's fixture/ into DEST (which must not exist). With --reference it
then overlays reference/ to produce the maintainer solution, used only to prove the
acceptance suite is satisfiable. Never give an agent the reference overlay.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

TASKS = Path(__file__).resolve().parent / "tasks"


def make(task: str, dest: Path, reference: bool = False) -> Path:
    src = TASKS / task
    if not (src / "fixture").is_dir():
        raise ValueError(f"unknown task: {task}")
    if dest.exists():
        raise ValueError(f"destination exists: {dest}")
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(src / "fixture", dest, ignore=ignore)
    if reference:
        shutil.copytree(src / "reference", dest, dirs_exist_ok=True, ignore=ignore)
    return dest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("task")
    ap.add_argument("dest")
    ap.add_argument("--reference", action="store_true")
    try:
        args = ap.parse_args(argv)
        make(args.task, Path(args.dest), args.reference)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(args.dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
