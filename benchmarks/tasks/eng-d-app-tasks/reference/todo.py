"""todo: a command-line task list for one person, stored in a JSON file."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path


class TodoError(Exception):
    """A user-facing error: printed as one line, exit status 1."""


def load(db: Path) -> dict:
    if not db.exists():
        return {"next_id": 1, "tasks": []}
    try:
        data = json.loads(db.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("tasks"), list) \
                or not isinstance(data.get("next_id"), int):
            raise ValueError("unexpected structure")
        return data
    except (ValueError, OSError) as exc:
        raise TodoError(f"cannot read {db}: {exc}") from exc


def save(db: Path, data: dict) -> None:
    """Write atomically so a crash never leaves a half-written file."""
    db.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=db.parent, prefix=".todo-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    os.replace(tmp, db)


def find(data: dict, task_id: int) -> dict:
    for task in data["tasks"]:
        if task["id"] == task_id:
            return task
    raise TodoError(f"no task #{task_id}")


def parse_due(text: str | None) -> str | None:
    if text is None:
        return None
    try:
        return dt.date.fromisoformat(text).isoformat()
    except ValueError as exc:
        raise TodoError(f"bad date {text!r}, expected YYYY-MM-DD") from exc


def fmt(task: dict) -> str:
    mark = "x" if task["done"] else " "
    due = f" (due {task['due']})" if task.get("due") else ""
    return f"#{task['id']} [{mark}] {task['title']}{due}"


def run(args: argparse.Namespace) -> list[str]:
    db = Path(args.db)
    data = load(db)
    if args.command == "add":
        title = args.title.strip()
        if not title:
            raise TodoError("title must not be empty")
        task = {"id": data["next_id"], "title": title, "done": False, "due": parse_due(args.due)}
        data["tasks"].append(task)
        data["next_id"] += 1
        save(db, data)
        return [f"added #{task['id']}"]
    if args.command == "list":
        shown = [t for t in data["tasks"] if args.all or not t["done"]]
        return [fmt(t) for t in shown] or ["no tasks"]
    task = find(data, args.id)
    if args.command == "done":
        task["done"] = True
        save(db, data)
        return [f"done #{task['id']}"]
    data["tasks"].remove(task)
    save(db, data)
    return [f"deleted #{task['id']}"]


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="todo")
    p.add_argument("--db", default="todo.json")
    sub = p.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("title")
    add.add_argument("--due")
    lst = sub.add_parser("list")
    lst.add_argument("--all", action="store_true")
    for name in ("done", "delete"):
        sub.add_parser(name).add_argument("id", type=int)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        for line in run(args):
            print(line)
    except TodoError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
