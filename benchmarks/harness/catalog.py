"""Benchmark catalog v2: discovery, metadata validation and coverage reporting.

Extends integrity.py (which owns the contract checks and the hash lock). Scope levels are a
documented classification of task SCOPE, not a difficulty rating for any agent.
"""
from __future__ import annotations

from pathlib import Path

import integrity

V2_REQUIRED = ("title", "scope_level", "scope_basis", "covers", "required_inputs", "optional_environment",
               "security_assumptions", "evidence_when_run", "local_validation_category")
LEVELS = (1, 2, 3, 4, 5)


def v2_errors(catalog: dict) -> list[str]:
    errs = []
    if catalog.get("schema") != "groktitan-benchmark-catalog/2":
        errs.append("catalog schema must be groktitan-benchmark-catalog/2")
    method = catalog.get("scope_level_method") or {}
    for b in catalog.get("benchmarks", []):
        bid = b.get("id", "?")
        for k in V2_REQUIRED:
            if b.get(k) in (None, "", []):
                errs.append(f"{bid}: missing '{k}'")
        if b.get("scope_level") not in LEVELS:
            errs.append(f"{bid}: scope_level must be one of {LEVELS}")
        if b.get("category") not in method:
            errs.append(f"{bid}: no documented scope_level_method for category {b.get('category')!r}")
        if not isinstance(b.get("covers"), list) or not all(isinstance(x, str) for x in b.get("covers", [])):
            errs.append(f"{bid}: covers must be a list of tags")
        if b.get("local_validation_category") not in ("A", "B"):
            errs.append(f"{bid}: local_validation_category must be A or B")
        if "never" not in str(b.get("evidence_when_run", "")).lower() and b.get("evidence_status") == "never run against any agent":
            errs.append(f"{bid}: evidence_when_run must say the benchmark has never been run")
    return errs


def coverage(catalog: dict) -> dict:
    """Which documented topics are covered by which benchmarks (by tag). Gaps are reported, not hidden."""
    out = {}
    for category, topics in catalog.get("coverage_topics", {}).items():
        rows = {}
        for topic, tags in topics.items():
            rows[topic] = sorted(b["id"] for b in catalog["benchmarks"]
                                 if b["category"] == category and set(tags) & set(b.get("covers", [])))
        out[category] = rows
    return out


def uncovered(catalog: dict) -> list[str]:
    return [f"{cat}: {topic}" for cat, rows in coverage(catalog).items() for topic, ids in rows.items() if not ids]


def listing(catalog: dict, category: str | None = None, split: str | None = None) -> list[dict]:
    rows = []
    for b in catalog["benchmarks"]:
        if category and b["category"] != category:
            continue
        if split and b["split"] != split:
            continue
        rows.append({"id": b["id"], "version": b["version"], "category": b["category"], "level": b.get("scope_level"),
                     "split": b["split"], "title": b.get("title"), "purpose": b["purpose"]})
    return rows


def describe(catalog: dict, lock: dict, bid: str, tasks: Path = integrity.TASKS) -> dict | None:
    """One benchmark with its current validation status (lock match; no agent has run it)."""
    entry = next((b for b in catalog["benchmarks"] if b["id"] == bid), None)
    if entry is None:
        return None
    problems = [e for e in integrity.verify_lock(catalog, lock, tasks) if e.startswith(f"{bid}:")]
    locked = lock.get("benchmarks", {}).get(bid, {})
    status = {"materials_match_lock": not problems, "problems": problems,
              "expected_starting_failures": len(locked.get("expected_starting_failures", [])) or None,
              "agent_runs": 0, "evidence_category_if_run": "E or F (pending)"}
    return {**entry, "validation_status": status, "locked_digests": {k: v for k, v in locked.items() if k.endswith("sha256")}}
