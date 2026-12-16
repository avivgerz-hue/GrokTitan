"""Loans desk for a small community library. Data lives in one JSON file."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import tempfile

LOAN_DAYS = 14
MAX_LOANS = 3


class DeskError(Exception):
    pass


def load(path: str) -> dict:
    if not os.path.exists(path):
        return {"books": {}, "members": [], "loans": []}
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        raise DeskError(f"cannot read {path}: {exc}") from exc


def save(path: str, data: dict) -> None:
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".library-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    os.replace(tmp, path)


def loan_for(data: dict, isbn: str) -> dict | None:
    return next((l for l in data["loans"] if l["isbn"] == isbn), None)


def require_book(data: dict, isbn: str) -> None:
    if isbn not in data["books"]:
        raise DeskError(f"unknown book {isbn}")


def checkout(data, isbn, member, today):
    require_book(data, isbn)
    if not 1 <= member <= len(data["members"]):
        raise DeskError(f"unknown member {member}")
    if loan_for(data, isbn):
        raise DeskError(f"book {isbn} is already on loan")
    if sum(1 for l in data["loans"] if l["member"] == member) >= MAX_LOANS:
        raise DeskError(f"member {member} already has {MAX_LOANS} books")
    due = today + dt.timedelta(days=LOAN_DAYS)
    data["loans"].append({"isbn": isbn, "member": member, "due": due.isoformat(), "renewed": False})
    return [f"due {due.isoformat()}"]


def renew(data, isbn, today):
    loan = loan_for(data, isbn)
    if loan is None:
        raise DeskError(f"book {isbn} is not on loan")
    if loan.get("renewed"):
        raise DeskError(f"book {isbn} was already renewed once")
    due = dt.date.fromisoformat(loan["due"])
    if due < today:
        raise DeskError(f"book {isbn} is overdue; return it instead")
    loan["due"] = (due + dt.timedelta(days=LOAN_DAYS)).isoformat()
    loan["renewed"] = True
    return [f"renewed, due {loan['due']}"]


def give_back(data, isbn):
    loan = loan_for(data, isbn)
    if loan is None:
        raise DeskError(f"book {isbn} is not on loan")
    data["loans"].remove(loan)
    return [f"returned {isbn}"]


def overdue(data, today):
    late = sorted((l for l in data["loans"] if dt.date.fromisoformat(l["due"]) < today),
                  key=lambda l: (l["due"], l["isbn"]))
    return [f"{l['isbn']} member {l['member']} due {l['due']}" for l in late]


def books(data):
    out = []
    for isbn, title in sorted(data["books"].items()):
        loan = loan_for(data, isbn)
        out.append(f"{isbn} {title}" + (f" (on loan, due {loan['due']})" if loan else ""))
    return out


def run(args, data, today):
    if args.command == "add-book":
        if not args.title.strip():
            raise DeskError("title must not be empty")
        if args.isbn in data["books"]:
            raise DeskError(f"book {args.isbn} already exists")
        data["books"][args.isbn] = args.title.strip()
        return [f"book {args.isbn} added"], True
    if args.command == "add-member":
        if not args.name.strip():
            raise DeskError("name must not be empty")
        data["members"].append(args.name.strip())
        return [f"member {len(data['members'])} added"], True
    if args.command == "checkout":
        return checkout(data, args.isbn, args.member, today), True
    if args.command == "renew":
        return renew(data, args.isbn, today), True
    if args.command == "return":
        return give_back(data, args.isbn), True
    if args.command == "overdue":
        return overdue(data, today), False
    return books(data), False


def parser():
    p = argparse.ArgumentParser(prog="library")
    p.add_argument("--db", default="library.json")
    p.add_argument("--today", default=None, help="YYYY-MM-DD (defaults to the real date)")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("add-book")
    b.add_argument("isbn")
    b.add_argument("title")
    sub.add_parser("add-member").add_argument("name")
    c = sub.add_parser("checkout")
    c.add_argument("isbn")
    c.add_argument("member", type=int)
    sub.add_parser("renew").add_argument("isbn")
    sub.add_parser("return").add_argument("isbn")
    sub.add_parser("overdue")
    sub.add_parser("books")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        data = load(args.db)
        lines, changed = run(args, data, today)
        if changed:
            save(args.db, data)
    except (DeskError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
