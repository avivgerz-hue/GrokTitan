#!/usr/bin/env python3
"""Render distribution/compat.json as the table in docs/compatibility-matrix.md.

    compat_matrix.py            print the table
    compat_matrix.py --check    exit 1 if docs/compatibility-matrix.md is out of date
    compat_matrix.py --write    update the table between the markers in that file

The data file is the single source of the matrix; the doc is generated so the
two cannot drift. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "distribution" / "compat.json"
DOC = ROOT / "docs" / "compatibility-matrix.md"
BEGIN, END = "<!-- matrix:begin -->", "<!-- matrix:end -->"
COLS = (("terminal", "Terminal UI"), ("agents_window", "Agents Window"), ("cloud", "Cloud Agents"), ("bot", "Grok Bot"))


def render(compat: dict) -> str:
    names = compat["statuses"]
    lines = ["| Capability | GrokTitan provides | " + " | ".join(c[1] for c in COLS) + " |",
             "|---|---|" + "---|" * len(COLS)]
    for r in compat["rows"]:
        cells = [f"**{names[r[k]['status']]}**<br>{r[k]['note']} [{r[k]['source']}]" for k, _ in COLS]
        lines.append(f"| {r['label']} | {r['titan']} | " + " | ".join(cells) + " |")
    lines += ["", "Sources (inspected " + compat["inspected"] + "):", ""]
    lines += [f"- `{k}`: {v}" for k, v in sorted(compat["sources"].items())]
    return "\n".join(lines)


def current_block(text: str) -> str | None:
    if BEGIN not in text or END not in text:
        return None
    return text.split(BEGIN, 1)[1].split(END, 1)[0].strip("\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    table = render(json.loads(DATA.read_text(encoding="utf-8")))
    if not (a.check or a.write):
        print(table)
        return 0
    text = DOC.read_text(encoding="utf-8")
    if a.check:
        ok = current_block(text) == table
        print("compatibility matrix is up to date" if ok else "compatibility matrix is out of date: run compat_matrix.py --write")
        return 0 if ok else 1
    if current_block(text) is None:
        print("markers not found in the document", file=sys.stderr)
        return 1
    head, rest = text.split(BEGIN, 1)
    tail = rest.split(END, 1)[1]
    DOC.write_text(f"{head}{BEGIN}\n{table}\n{END}{tail}", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
