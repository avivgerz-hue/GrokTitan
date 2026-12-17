"""Benchmark integrity: catalog contract checks and a hash lock of trusted materials.

The lock records SHA-256 digests of each benchmark's prompt, starting fixture,
acceptance suite and reference solution. It detects accidental or careless edits made
after results were collected. It is NOT tamper resistance: anything that can edit the
benchmark can also edit the lock. For the guarantee to mean anything the lock must live
where candidate code cannot write to it (see docs/benchmark-security.md).
"""
from __future__ import annotations

import json
from pathlib import Path

from evidence import ID_RE, sha256_file, sha256_tree

BENCH = Path(__file__).resolve().parent.parent
TASKS = BENCH / "tasks"
CATALOG = BENCH / "suites" / "catalog.json"
LOCK = BENCH / "suites" / "lock.json"
CHECKLISTS = BENCH / "rubrics" / "functional-checklists.json"

CATALOG_REQUIRED = ("id", "version", "category", "purpose", "starting_input", "expected_output", "preconditions",
                    "acceptance_criteria", "verification", "measurement", "known_limitations",
                    "required_environment", "failure_conditions", "rubric_version", "split", "evidence_status")
SPLITS = ("development", "validation", "holdout")


def load_catalog(path: Path = CATALOG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def catalog_errors(catalog: dict, tasks: Path = TASKS) -> list[str]:
    errs: list[str] = []
    seen: set[str] = set()
    for b in catalog.get("benchmarks", []):
        bid = b.get("id", "?")
        for k in CATALOG_REQUIRED:
            if k not in b or b[k] in ("", None, []):
                errs.append(f"{bid}: missing '{k}'")
        if not (isinstance(bid, str) and ID_RE.match(bid)):
            errs.append(f"{bid}: invalid id")
        if bid in seen:
            errs.append(f"{bid}: duplicate id")
        seen.add(bid)
        if b.get("split") not in SPLITS:
            errs.append(f"{bid}: split must be one of {SPLITS}")
        if not (tasks / bid / "task.md").is_file():
            errs.append(f"{bid}: no tasks/{bid}/task.md")
        if b.get("category") == "engineering":
            for part in ("fixture", "acceptance", "reference"):
                if not (tasks / bid / part).is_dir():
                    errs.append(f"{bid}: missing {part}/ (reference materials)")
    on_disk = {p.name for p in tasks.iterdir() if p.is_dir() and (p / "task.md").is_file()}
    for orphan in sorted(on_disk - seen):
        errs.append(f"{orphan}: task directory has no catalog entry")
    return errs


def digests(bid: str, tasks: Path = TASKS, checklists: Path = CHECKLISTS) -> dict:
    d = tasks / bid
    out = {"prompt_sha256": sha256_file(d / "task.md")}
    for key, part in (("fixture_sha256", "fixture"), ("acceptance_sha256", "acceptance"), ("reference_sha256", "reference")):
        if (d / part).is_dir():
            out[key] = sha256_tree(d / part)
    if bid.startswith("design-") and checklists.is_file():
        from evidence import sha256_bytes
        entry = json.loads(checklists.read_text(encoding="utf-8"))["tasks"].get(bid)
        if entry is not None:
            out["checklist_sha256"] = sha256_bytes(json.dumps(entry, sort_keys=True).encode())
    return out


def build_lock(catalog: dict, tasks: Path = TASKS, expected_failures: dict | None = None) -> dict:
    entries = {}
    for b in catalog["benchmarks"]:
        e = {"version": b["version"], **digests(b["id"], tasks)}
        if expected_failures and b["id"] in expected_failures:
            e["expected_starting_failures"] = sorted(expected_failures[b["id"]])
        entries[b["id"]] = e
    return {"schema": "groktitan-benchmark-lock/1",
            "note": "Detects edits to trusted benchmark materials. Not tamper resistance: see docs/benchmark-security.md.",
            "benchmarks": entries}


def verify_lock(catalog: dict, lock: dict, tasks: Path = TASKS) -> list[str]:
    errs: list[str] = []
    if lock.get("schema") != "groktitan-benchmark-lock/1":
        return ["lock has an unknown schema"]
    locked = lock.get("benchmarks", {})
    ids = {b["id"]: b for b in catalog.get("benchmarks", [])}
    for bid in sorted(set(ids) - set(locked)):
        errs.append(f"{bid}: not in the lock (new benchmark: regenerate the lock and review)")
    for bid in sorted(set(locked) - set(ids)):
        errs.append(f"{bid}: in the lock but not in the catalog")
    for bid in sorted(set(ids) & set(locked)):
        want, b = locked[bid], ids[bid]
        if want.get("version") != b["version"]:
            errs.append(f"{bid}: catalog version {b['version']} differs from locked version {want.get('version')} "
                        "(a changed benchmark needs a new version and the old one preserved)")
        links = [x.relative_to(tasks).as_posix() for part in ("fixture", "acceptance", "reference")
                 if (tasks / bid / part).is_dir() for x in sorted((tasks / bid / part).rglob("*")) if x.is_symlink()]
        for link in links:
            errs.append(f"{bid}: symlink in benchmark materials: {link} (links are not allowed there)")
        try:
            have = digests(bid, tasks)
        except OSError as exc:
            errs.append(f"{bid}: cannot read benchmark materials: {exc}")
            continue
        for key in sorted(set(want) | set(have)):
            if key in ("version", "expected_starting_failures"):
                continue
            if key not in have:
                errs.append(f"{bid}: {key.replace('_sha256', '')} is missing")
            elif key not in want:
                errs.append(f"{bid}: {key.replace('_sha256', '')} is not recorded in the lock")
            elif have[key] != want[key]:
                errs.append(f"{bid}: {key.replace('_sha256', '')} changed since the lock was written")
    return errs


def selfcheck_engineering(task_ids: list[str], workroot: Path) -> dict:
    """Run the trusted fixture and reference through the frozen suite (local, trusted code only).

    Returns {id: {"start": result, "reference": result}}. This executes the repository's own
    reference solutions and fixtures, never candidate code.
    """
    import sys
    sys.path.insert(0, str(BENCH))
    import make_workdir
    import run_acceptance
    out = {}
    for tid in task_ids:
        start = make_workdir.make(tid, workroot / f"{tid}-start")
        ref = make_workdir.make(tid, workroot / f"{tid}-ref", reference=True)
        out[tid] = {"start": run_acceptance.run(tid, start), "reference": run_acceptance.run(tid, ref)}
    return out
