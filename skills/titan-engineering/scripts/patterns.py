#!/usr/bin/env python3
"""Select engineering pattern cards and failure modes, transparently.

Reads `data/patterns.json` and `data/failure-modes.json` (small, original
reference knowledge). It never loads the whole library for you: a card is
returned only when at least one explicit TAG matches, so a task with no tags
gets nothing. Every result says why it was selected. It is a lookup, not
judgment: the host agent decides whether a card applies.

Commands
    select --tag T [--tag T ...] [--category C] [--app-type A] [--risk low|medium|high]
           [--stage plan|implement|verify] [--max-patterns N] [--max-failure-modes N] [--json]
    show ID [--json]
    tags                      list every tag with the number of entries
    check                     validate both data files (ids, fields, cross-references)

Stages trim the output: plan shows conditions and prevention, implement shows the
approach and mistakes, verify shows how to check. No stage shows a compact summary.
No network, no writes, no execution. Exit code: 0 ok, 1 invalid data, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
RISK = {"low": 0, "medium": 1, "high": 2}
STAGES = ("plan", "implement", "verify")
ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
PATTERN_FIELDS = ("id", "title", "problem", "context", "preconditions", "approach", "constraints", "common_mistakes",
                  "alternatives", "verification", "security", "not_when", "related_failure_modes")
FAILURE_FIELDS = ("id", "category", "condition", "symptom", "cause", "evidence_needed", "prevention", "verification",
                  "unnecessary_when", "task_categories", "tags", "min_risk", "related_patterns")
MAX_CARD_WORDS = 260


class DataError(ValueError):
    pass


def load(data_dir: Path = DATA) -> tuple[list[dict], list[dict]]:
    try:
        pats = json.loads((data_dir / "patterns.json").read_text(encoding="utf-8"))["patterns"]
        fms = json.loads((data_dir / "failure-modes.json").read_text(encoding="utf-8"))["failure_modes"]
    except (OSError, ValueError, KeyError) as exc:
        raise DataError(f"cannot read pattern data: {exc}") from exc
    return pats, fms


def check(pats: list[dict], fms: list[dict]) -> list[str]:
    errs: list[str] = []
    for label, items, fields in (("pattern", pats, PATTERN_FIELDS), ("failure mode", fms, FAILURE_FIELDS)):
        seen: set[str] = set()
        for i, it in enumerate(items):
            where = f"{label}[{i}]"
            if not isinstance(it, dict):
                errs.append(f"{where}: must be an object")
                continue
            miss = [f for f in fields if f not in it]
            extra = sorted(set(it) - set(fields))
            if miss:
                errs.append(f"{where} {it.get('id')}: missing fields {miss}")
            if extra:
                errs.append(f"{where} {it.get('id')}: unknown fields {extra}")
            iid = it.get("id")
            if not (isinstance(iid, str) and ID_RE.match(iid)):
                errs.append(f"{where}: invalid id {iid!r}")
            elif iid in seen:
                errs.append(f"duplicate {label} id '{iid}'")
            seen.add(iid)
            words = len(json.dumps(it).split())
            if words > MAX_CARD_WORDS * 2:
                errs.append(f"{iid}: card is {words} words; keep cards compact")
            for f in ("verification",):
                if f in it and not (isinstance(it[f], str) and it[f].strip()):
                    errs.append(f"{iid}: {f} must be non-empty (every card says how to check it)")
    pid, fid = {p.get("id") for p in pats}, {f.get("id") for f in fms}
    for p in pats:
        ctx = p.get("context", {})
        if not (isinstance(ctx, dict) and ctx.get("categories") and ctx.get("tags") and ctx.get("app_types")):
            errs.append(f"{p.get('id')}: context needs categories, tags and app_types")
        for r in p.get("related_failure_modes", []):
            if r not in fid:
                errs.append(f"{p.get('id')}: related failure mode '{r}' does not exist")
    for f in fms:
        if f.get("min_risk") not in RISK:
            errs.append(f"{f.get('id')}: min_risk must be one of {sorted(RISK)}")
        for r in f.get("related_patterns", []):
            if r not in pid:
                errs.append(f"{f.get('id')}: related pattern '{r}' does not exist")
            elif f.get("id") not in next(p for p in pats if p["id"] == r)["related_failure_modes"]:
                errs.append(f"{f.get('id')}: lists pattern '{r}' which does not list it back")
        if not f.get("tags") or not f.get("task_categories"):
            errs.append(f"{f.get('id')}: needs tags and task_categories")
    return errs


def _match(item_tags: list[str], item_cats: list[str], tags: list[str], category: str | None) -> tuple[int, list[str]]:
    hit = sorted(set(item_tags) & set(tags))
    why = []
    score = 0
    if hit:
        why.append("tag match: " + ", ".join(hit))
        score += 2 * len(hit)
        if category and category in item_cats:
            why.append(f"category match: {category}")
            score += 1
    return score, why


def select(pats: list[dict], fms: list[dict], tags: list[str], category: str | None = None,
           app_type: str | None = None, risk: str = "medium", max_patterns: int = 3, max_fm: int = 4) -> dict:
    tags = [t.lower() for t in tags]
    pr, fr = [], []
    for p in pats:
        ctx = p["context"]
        score, why = _match(ctx["tags"], ctx["categories"], tags, category)
        if not score:
            continue
        if app_type and "any" not in ctx["app_types"] and app_type not in ctx["app_types"]:
            continue
        if app_type:
            why.append(f"app type: {app_type}")
        pr.append((score, p["id"], why, p))
    for f in fms:
        if RISK[risk] < RISK[f["min_risk"]]:
            continue
        score, why = _match(f["tags"], f["task_categories"], tags, category)
        if not score:
            continue
        why.append(f"risk {risk} >= {f['min_risk']}")
        fr.append((score, f["id"], why, f))
    order = lambda rows: sorted(rows, key=lambda r: (-r[0], r[1]))
    return {"criteria": {"tags": tags, "category": category, "app_type": app_type, "risk": risk},
            "patterns": [{"id": i, "why": w, "item": it} for _s, i, w, it in order(pr)[:max_patterns]],
            "failure_modes": [{"id": i, "why": w, "item": it} for _s, i, w, it in order(fr)[:max_fm]],
            "omitted": {"patterns": max(0, len(pr) - max_patterns), "failure_modes": max(0, len(fr) - max_fm)},
            "note": "Reference reasoning, not guaranteed solutions. Check the project's existing conventions first."}


def compact(kind: str, item: dict, stage: str | None) -> list[str]:
    if kind == "pattern":
        head = f"[{item['id']}] {item['title']}: {item['problem']}"
        if stage == "plan":
            return [head, "  when: " + "; ".join(item["preconditions"]), "  not when: " + item["not_when"]]
        if stage == "implement":
            return [head, "  approach: " + item["approach"], "  constraints: " + "; ".join(item["constraints"]),
                    "  mistakes: " + "; ".join(item["common_mistakes"]), "  security: " + item["security"]]
        if stage == "verify":
            return [f"[{item['id']}] verify: " + item["verification"]]
        return [head, "  approach: " + item["approach"], "  verify: " + item["verification"]]
    head = f"[{item['id']}] {item['condition']} ({item['category']})"
    if stage == "plan":
        return [head, "  prevention: " + item["prevention"], "  skip when: " + item["unnecessary_when"]]
    if stage == "implement":
        return [head, "  cause: " + item["cause"], "  prevention: " + item["prevention"]]
    if stage == "verify":
        return [f"[{item['id']}] verify: " + item["verification"], "  evidence needed: " + item["evidence_needed"]]
    return [head, "  symptom: " + item["symptom"], "  prevention: " + item["prevention"], "  verify: " + item["verification"]]


def render(res: dict, stage: str | None) -> str:
    c = res["criteria"]
    lines = [f"Selected for tags {c['tags']} (category {c['category'] or '-'}, risk {c['risk']}):"]
    if not res["patterns"] and not res["failure_modes"]:
        lines.append("  nothing matched; no guidance loaded. Run `tags` to see what is available.")
    for kind, key in (("pattern", "patterns"), ("failure mode", "failure_modes")):
        for r in res[key]:
            lines += compact("pattern" if kind == "pattern" else "fm", r["item"], stage)
            lines.append("  why: " + "; ".join(r["why"]))
    if any(res["omitted"].values()):
        lines.append(f"  omitted by limits: {res['omitted']}")
    lines.append(res["note"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Select pattern cards and failure modes (transparent, bounded).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--tag", action="append", default=[])
    s.add_argument("--category")
    s.add_argument("--app-type")
    s.add_argument("--risk", choices=sorted(RISK), default="medium")
    s.add_argument("--stage", choices=STAGES)
    s.add_argument("--max-patterns", type=int, default=3)
    s.add_argument("--max-failure-modes", type=int, default=4)
    s.add_argument("--json", action="store_true")
    sh = sub.add_parser("show")
    sh.add_argument("id")
    sh.add_argument("--json", action="store_true")
    sub.add_parser("tags")
    sub.add_parser("check")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        pats, fms = load()
    except DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.cmd == "check":
        errs = check(pats, fms)
        print("pattern data OK" if not errs else "INVALID\n" + "\n".join("  - " + e for e in errs),
              f"({len(pats)} patterns, {len(fms)} failure modes)" if not errs else "")
        return 0 if not errs else 1
    if args.cmd == "tags":
        counts: dict[str, int] = {}
        for it in pats:
            for t in it["context"]["tags"]:
                counts[t] = counts.get(t, 0) + 1
        for it in fms:
            for t in it["tags"]:
                counts[t] = counts.get(t, 0) + 1
        print(", ".join(f"{k} ({v})" for k, v in sorted(counts.items())))
        return 0
    if args.cmd == "show":
        hit = next((x for x in pats + fms if x["id"] == args.id), None)
        if not hit:
            print(f"error: no pattern or failure mode '{args.id}'", file=sys.stderr)
            return 2
        print(json.dumps(hit, indent=2, ensure_ascii=False))
        return 0
    if args.max_patterns < 0 or args.max_failure_modes < 0:
        print("error: limits must be >= 0", file=sys.stderr)
        return 2
    res = select(pats, fms, args.tag, args.category, args.app_type, args.risk, args.max_patterns, args.max_failure_modes)
    print(json.dumps({k: v for k, v in res.items()}, indent=2, ensure_ascii=False) if args.json else render(res, args.stage))
    return 0


if __name__ == "__main__":
    sys.exit(main())
