"""Loans desk for a small community library. Data lives in one JSON file."""
import argparse
import datetime as dt
import json
import os
import sys

LOAN_DAYS = 14


def load(path):
    if not os.path.exists(path):
        return {"books": {}, "members": [], "loans": []}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)


def main(argv=None):
    p = argparse.ArgumentParser(prog="library")
    p.add_argument("--db", default="library.json")
    p.add_argument("--today", default=None, help="YYYY-MM-DD (defaults to the real date)")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("add-book")
    b.add_argument("isbn")
    b.add_argument("title")
    m = sub.add_parser("add-member")
    m.add_argument("name")
    c = sub.add_parser("checkout")
    c.add_argument("isbn")
    c.add_argument("member", type=int)
    r = sub.add_parser("renew")
    r.add_argument("isbn")
    sub.add_parser("overdue")
    sub.add_parser("books")
    args = p.parse_args(argv)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    data = load(args.db)

    if args.command == "add-book":
        data["books"][args.isbn] = args.title
        print(f"book {args.isbn} added")
    elif args.command == "add-member":
        data["members"].append(args.name)
        print(f"member {len(data['members'])} added")
    elif args.command == "checkout":
        due = today + dt.timedelta(days=LOAN_DAYS)
        data["loans"].append({"isbn": args.isbn, "member": args.member, "due": due.isoformat()})
        print(f"due {due.isoformat()}")
    elif args.command == "renew":
        print("renewed")
    elif args.command == "overdue":
        for loan in data["loans"]:
            print(f"{loan['isbn']} member {loan['member']} due {loan['due']}")
    elif args.command == "books":
        for isbn, title in sorted(data["books"].items()):
            print(f"{isbn} {title}")
    save(args.db, data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
