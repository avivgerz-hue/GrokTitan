#!/usr/bin/env python3
"""Evidence freshness: which earlier verification results may still be trusted (local, read-only).

A fingerprint manifest records, for each verification result, the files it depended on (sha256), the
commit and acceptance-contract version it was run against, and its method. `check` compares those with
the current tree. A changed fingerprint says the result NEEDS REVIEW; it does not prove the result is
wrong. An unchanged one does not prove it is still right: scope, method and environment must still apply.

    python3 freshness.py record --root DIR PATH [PATH ...]      print sha256 fingerprints (to paste into a manifest)
    python3 freshness.py check FILE --root DIR [--commit C] [--acceptance-version V] [--json]

Manifest (kind "evidence-freshness"):
  {"kind": "evidence-freshness", "recorded_at": "2026-12-17", "commit": "abc1234", "acceptance_version": "v2",
   "entries": [{"id": "E1", "criterion": "AC1", "method": "pytest tests/test_tasks.py", "status": "passed",
                "scope": "task list journey", "inputs": [{"path": "src/tasks.py", "sha256": "..."}],
                "superseded_by": "E2"}]}

Classes: current | potentially_stale | superseded | unsupported | unknown_freshness.
The original record is never modified. No network, no execution, symlinks and paths outside --root are
refused, files over 2 MiB are not read. Exit: 0 ok (class list printed), 1 invalid manifest, 2 usage or I/O.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

MAX_ENTRIES = 100
MAX_INPUTS = 50
MAX_FILE = 2 * 1024 * 1024
CLASSES = ("current", "potentially_stale", "superseded", "unsupported", "unknown_freshness")
ENTRY_FIELDS = {"id", "criterion", "method", "status", "scope", "inputs", "superseded_by", "recorded_at"}
DOC_FIELDS = {"kind", "recorded_at", "commit", "acceptance_version", "entries", "notes"}
SHA = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,39}$")


class FreshnessError(ValueError):
    pass


def _t(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def validate_manifest(doc) -> list[str]:
    if not isinstance(doc, dict):
        return ["manifest must be a JSON object"]
    errs = []
    if doc.get("kind") != "evidence-freshness":
        errs.append("kind must be 'evidence-freshness'")
    unknown = set(doc) - DOC_FIELDS
    if unknown:
        errs.append(f"unknown fields {sorted(unknown)}")
    entries = doc.get("entries")
    if not isinstance(entries, list) or not entries:
        return errs + ["entries must be a non-empty list"]
    if len(entries) > MAX_ENTRIES:
        errs.append(f"too many entries (max {MAX_ENTRIES})")
    ids: dict[str, dict] = {}
    for i, e in enumerate(entries[:MAX_ENTRIES]):
        w = f"entries[{i}]"
        if not isinstance(e, dict):
            errs.append(f"{w}: must be an object")
            continue
        extra = set(e) - ENTRY_FIELDS
        if extra:
            errs.append(f"{w}: unknown fields {sorted(extra)}")
        if not (isinstance(e.get("id"), str) and ID_RE.match(e["id"])):
            errs.append(f"{w}: id must match {ID_RE.pattern}")
        elif e["id"] in ids:
            errs.append(f"{w}: duplicate id {e['id']}")
        else:
            ids[e["id"]] = e
        for f in ("criterion", "status"):
            if not _t(e.get(f)):
                errs.append(f"{w}: missing '{f}'")
        inputs = e.get("inputs", [])
        if not isinstance(inputs, list) or len(inputs) > MAX_INPUTS:
            errs.append(f"{w}: inputs must be a list of at most {MAX_INPUTS} {{path, sha256}} objects")
            continue
        for j, inp in enumerate(inputs):
            if not (isinstance(inp, dict) and set(inp) <= {"path", "sha256"} and _t(inp.get("path"))
                    and isinstance(inp.get("sha256"), str) and SHA.match(inp["sha256"])):
                errs.append(f"{w}.inputs[{j}]: needs 'path' and a 64-hex 'sha256'")
            elif Path(inp["path"]).is_absolute() or ".." in Path(inp["path"]).parts:
                errs.append(f"{w}.inputs[{j}]: path must be relative and stay inside the project")
    for e in entries[:MAX_ENTRIES]:
        if isinstance(e, dict) and e.get("superseded_by") is not None:
            if e["superseded_by"] not in ids or ids[e["superseded_by"]] is e:
                errs.append(f"entry '{e.get('id')}': superseded_by must name another entry in this manifest")
    return errs


def fingerprint(root: Path, rel: str) -> str:
    """sha256 of a file inside root, or raise FreshnessError (missing, symlink, escaping, too large)."""
    base = root.resolve()
    target = base / rel
    if target.is_symlink():
        raise FreshnessError(f"{rel}: symlinks are not followed")
    real = target.resolve()
    try:
        real.relative_to(base)
    except ValueError as exc:
        raise FreshnessError(f"{rel}: outside the project root") from exc
    if not real.is_file():
        raise FreshnessError(f"{rel}: file not found")
    if real.stat().st_size > MAX_FILE:
        raise FreshnessError(f"{rel}: larger than {MAX_FILE} bytes; not read")
    h = hashlib.sha256()
    with real.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def classify(doc: dict, root: Path, commit: str | None = None, acceptance_version: str | None = None) -> list[dict]:
    """One result per entry: class, reasons and the advice to review or re-verify. Preserves entry ids."""
    out = []
    for e in doc["entries"]:
        reasons: list[str] = []
        if e.get("superseded_by"):
            cls = "superseded"
            reasons.append(f"replaced by {e['superseded_by']}")
        elif e.get("status") != "passed" or not _t(e.get("method")):
            cls = "unsupported"
            reasons.append("only a passed result with a recorded method can be reused")
        elif not e.get("inputs"):
            cls = "unknown_freshness"
            reasons.append("no input fingerprints recorded; scope cannot be compared")
        else:
            changed = []
            for inp in e["inputs"]:
                try:
                    now = fingerprint(root, inp["path"])
                except FreshnessError as exc:
                    changed.append(str(exc))
                    continue
                if now != inp["sha256"]:
                    changed.append(f"{inp['path']}: content changed")
            reasons += changed
            if commit and doc.get("commit") and commit != doc["commit"]:
                reasons.append(f"commit differs ({doc['commit']} -> {commit})")
            if acceptance_version and doc.get("acceptance_version") and acceptance_version != doc["acceptance_version"]:
                reasons.append(f"acceptance contract version differs ({doc['acceptance_version']} -> {acceptance_version})")
            cls = "potentially_stale" if reasons else "current"
            if cls == "current":
                reasons.append("recorded inputs unchanged; confirm the method and environment still apply")
        out.append({"id": e["id"], "criterion": e["criterion"], "class": cls, "reasons": reasons,
                    "advice": "may reuse" if cls == "current" else
                    "ignore (replaced)" if cls == "superseded" else "re-verify or review before relying on it"})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Evidence freshness (read-only, local).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("record")
    rec.add_argument("--root", required=True)
    rec.add_argument("paths", nargs="+")
    chk = sub.add_parser("check")
    chk.add_argument("file")
    chk.add_argument("--root", required=True)
    chk.add_argument("--commit")
    chk.add_argument("--acceptance-version")
    chk.add_argument("--json", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    root = Path(a.root)
    if not root.is_dir() or root.resolve() in (Path("/"), Path.home().resolve()):
        print("error: --root must be an existing project directory (not / or your home)", file=sys.stderr)
        return 2
    if a.cmd == "record":
        try:
            res = [{"path": p, "sha256": fingerprint(root, p)} for p in a.paths[:MAX_INPUTS]]
        except FreshnessError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(res, indent=2))
        return 0
    try:
        doc = json.loads(Path(a.file).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"error: cannot read manifest: {exc}", file=sys.stderr)
        return 2
    errs = validate_manifest(doc)
    if errs:
        print("INVALID evidence-freshness: " + a.file)
        for e in errs:
            print(f"  - {e}")
        return 1
    res = classify(doc, root, a.commit, a.acceptance_version)
    if a.json:
        print(json.dumps({"results": res, "note": NOTE}, indent=2))
    else:
        for r in res:
            print(f"{r['id']} ({r['criterion']}): {r['class']}: {'; '.join(r['reasons'])} -> {r['advice']}")
        print(NOTE)
    return 0


NOTE = ("A changed fingerprint means review is needed, not that the result is wrong; an unchanged one does not "
        "prove it still holds. The original record is not modified.")

if __name__ == "__main__":
    sys.exit(main())
