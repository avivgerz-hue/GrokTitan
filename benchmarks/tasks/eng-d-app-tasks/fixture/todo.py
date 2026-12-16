"""todo: a command-line task list. Work in progress."""
import argparse
import json
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(prog="todo")
    parser.add_argument("--db", default="todo.json")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("title")
    sub.add_parser("list")
    args = parser.parse_args(argv)
    if args.command == "add":
        with open(args.db, "w") as fh:
            json.dump([{"title": args.title}], fh)
        print("added")
    elif args.command == "list":
        print("TODO: list tasks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
