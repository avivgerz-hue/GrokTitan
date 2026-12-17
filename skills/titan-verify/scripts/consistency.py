#!/usr/bin/env python3
"""Cross-record completion integrity (structure only, read-only).

Finds contradictions between a task plan, a requirements record, an acceptance/evidence record and a handoff:

    python3 consistency.py [--plan P] [--requirements R] [--evidence E] [--handoff H] [--json]

Examples of what it reports: a done task whose requirement is not verified; a requirement marked verified
whose criterion has no passed evidence; a handoff that says "complete" while a MUST requirement is open or a
task is unfinished; an evidence record that claims completed_verified with a required criterion not passed.
Consistent records do NOT prove the work is correct; they only show the records agree.
Each input is validated first (artifacts.py rules). Exit: 0 consistent, 1 contradictions or invalid input, 2 I/O.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    sys.modules[name] = mod
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


A = _load("artifacts")


def check(plan=None, reqs=None, evidence=None, handoff=None) -> list[str]:
    errs: list[str] = []
    rlist = {r["id"]: r for r in (reqs or {}).get("requirements", [])}
    passed: set[str] = set()
    failed_required: set[str] = set()
    if evidence:
        res = A.summarize(evidence) if isinstance(evidence.get("criteria"), list) else {}
        passed = {k for k, v in res.items() if v == "passed"}
        crit = {c["id"]: c for c in evidence.get("criteria", []) if isinstance(c, dict) and "id" in c}
        failed_required = {k for k, v in res.items() if v != "passed" and crit.get(k, {}).get("level", "required") == "required"}
        if evidence.get("claimed_status") == "completed_verified" and failed_required:
            errs.append(f"evidence claims completed_verified but required criteria are not passed: {sorted(failed_required)}")
    if reqs and evidence:
        for rid, r in rlist.items():
            if r.get("status") == "verified":
                missing = [c for c in r.get("criteria", []) if c not in passed]
                if missing:
                    errs.append(f"requirement {rid} is verified but criteria {missing} have no passed evidence")
    unfinished = []
    if plan:
        for t in plan.get("tasks", []):
            st = t.get("status")
            if st not in ("done", "dropped"):
                unfinished.append(t["id"])
            if st == "done":
                for rid in t.get("requirements", []):
                    if reqs and rid not in rlist:
                        errs.append(f"task {t['id']} names unknown requirement {rid}")
                    elif reqs and rlist[rid].get("status") not in ("implemented", "verified"):
                        errs.append(f"task {t['id']} is done but requirement {rid} is {rlist[rid].get('status')}")
    if handoff:
        for rid in handoff.get("requirements", []):
            if reqs and rid not in rlist:
                errs.append(f"handoff names unknown requirement {rid}")
        if handoff.get("status") == "complete":
            open_must = [rid for rid, r in rlist.items()
                         if r.get("priority") == "MUST" and r.get("status") not in ("verified", "removed")]
            if open_must:
                errs.append(f"handoff says complete but MUST requirements are not verified: {sorted(open_must)}")
            if unfinished:
                errs.append(f"handoff says complete but tasks are unfinished: {sorted(unfinished)}")
            blocking = [q["question"] for q in handoff.get("open_questions", []) if q.get("blocking")]
            if blocking:
                errs.append("handoff says complete but blocking questions remain")
        if handoff.get("status") == "blocked" and not any(q.get("blocking") for q in handoff.get("open_questions", [])) \
                and not (plan and any(t.get("status") == "blocked" for t in plan.get("tasks", []))):
            errs.append("handoff says blocked but names no blocking question or blocked task")
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Cross-record completion integrity (structure only).")
    for k in ("plan", "requirements", "evidence", "handoff"):
        ap.add_argument(f"--{k}")
    ap.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    kinds = {"plan": "task-plan", "requirements": "requirements", "evidence": "evidence", "handoff": "handoff"}
    docs, errs = {}, []
    if not any(getattr(a, k) for k in kinds):
        print("error: give at least two of --plan --requirements --evidence --handoff", file=sys.stderr)
        return 2
    for k, kind in kinds.items():
        path = getattr(a, k)
        if not path:
            continue
        try:
            docs[k] = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            print(f"error: cannot read {path}: {exc}", file=sys.stderr)
            return 2
        errs += [f"{k}: {e}" for e in A.validate(kind, docs[k])]
    if len(docs) < 2:
        print("error: give at least two records to compare", file=sys.stderr)
        return 2
    if not errs:
        errs = check(docs.get("plan"), docs.get("requirements"), docs.get("evidence"), docs.get("handoff"))
    out = {"consistent": not errs, "problems": errs,
           "note": "Records that agree are not proof the work is correct."}
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print("CONSISTENT" if not errs else "CONTRADICTIONS")
        for e in errs:
            print(f"  - {e}")
        print(out["note"])
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
