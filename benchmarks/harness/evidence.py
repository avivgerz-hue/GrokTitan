"""Evidence categories, statuses and record validation for the GrokTitan evaluation framework.

Standard library only. Nothing here runs commands, reads credentials or uses the
network. Validators check structure and internal consistency; they cannot establish
that a record is truthful (docs/evaluation-framework.md#what-validation-cannot-show).
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

MANIFEST_SCHEMA = "groktitan-experiment/1"
RESULT_SCHEMA = "groktitan-result/1"

# Evidence categories (docs/evaluation-framework.md). A-D exist today; E and F are pending
# until genuine, authorised live runs are imported.
CATEGORIES = {
    "A": "static", "B": "deterministic", "C": "synthetic-scenario",
    "D": "documentation-supported", "E": "live-runtime", "F": "live-comparative",
}
LIVE = ("E", "F")

# Execution statuses: the M02 vocabulary of Titan Core records plus the two states an
# evaluation needs that a finished task does not (not_run, inconclusive).
STATUSES = ("not_run", "completed_verified", "completed_limited_verification",
            "partial", "blocked", "failed", "inconclusive")
PROVENANCE = ("local-measurement", "synthetic", "imported")
ARMS = ("stock", "titan", "titan-core-only", "titan-specialist-only", "titan-core-specialist",
        "titan-variant")  # titan-variant: any modified copy; record its checksum and the change in the manifest notes
FAILURE_CATEGORIES = (
    "package", "installation", "reference", "routing", "context-overhead", "diagnostic-loss",
    "memory", "verification", "workflow", "host-limitation", "evaluation",
    "future-live-activation", "future-model-quality")
FUTURE_FAILURES = ("future-live-activation", "future-model-quality")
AVAILABILITY = ("available", "unavailable", "not_measured")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
UNKNOWN = (None, "unknown")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def sha256_tree(root: Path) -> str:
    """Deterministic digest of a directory: sorted relative paths and contents.

    __pycache__ is skipped and symlinks are recorded by target (never followed); the digest does not depend on mtimes or modes.
    """
    h = hashlib.sha256()
    root = Path(root)
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if "__pycache__" in rel.parts:
            continue
        if p.is_symlink():
            # A link is part of the tree: adding one changes the digest (trees without links hash as before).
            h.update(rel.as_posix().encode() + b"\0symlink:" + str(os.readlink(p)).encode() + b"\n")
            continue
        if not p.is_file():
            continue
        h.update(rel.as_posix().encode() + b"\0" + sha256_bytes(p.read_bytes()).encode() + b"\n")
    return h.hexdigest()


def safe_relative(path: str) -> bool:
    """True when path is a plain relative path with no traversal, drive or absolute root."""
    if not isinstance(path, str) or not path or "\0" in path or "\\" in path:
        return False
    p = Path(path)
    return not p.is_absolute() and ".." not in p.parts and not re.match(r"^[A-Za-z]:", path)


def is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")


def _check_fields(rec: dict, required: set, optional: set, errs: list[str]) -> None:
    for k in sorted(required - set(rec)):
        errs.append(f"missing required field '{k}'")
    for k in sorted(set(rec) - required - optional):
        errs.append(f"unknown field '{k}'")


def _common(rec: dict, errs: list[str]) -> None:
    if rec.get("evidence_category") not in CATEGORIES:
        errs.append(f"evidence_category must be one of {sorted(CATEGORIES)}")
    for k in ("experiment_id", "benchmark_id"):
        if k in rec and not (isinstance(rec[k], str) and ID_RE.match(rec[k])):
            errs.append(f"{k} must match {ID_RE.pattern}")
    if "benchmark_version" in rec and not (isinstance(rec["benchmark_version"], str)
                                           and re.fullmatch(r"\d+(\.\d+){0,2}", rec["benchmark_version"])):
        errs.append("benchmark_version must look like 1 or 1.2 or 1.2.3")
    if "arm" in rec and rec["arm"] not in ARMS:
        errs.append(f"arm must be one of {ARMS}")
    if "synthetic" in rec and not isinstance(rec["synthetic"], bool):
        errs.append("synthetic must be true or false")
    cat, syn = rec.get("evidence_category"), rec.get("synthetic")
    if cat == "C" and syn is not True:
        errs.append("evidence_category C (synthetic scenario) requires synthetic: true")
    if syn is True and cat in LIVE:
        errs.append("a synthetic record cannot be live evidence (category E or F)")
    if cat in LIVE and rec.get("provenance") == "local-measurement":
        errs.append("live evidence cannot be a local measurement; it must be imported (provenance: imported)")


def validate_manifest(rec) -> list[str]:
    """Validate an experiment manifest. Unknown values must be null or "unknown", never 0."""
    if not isinstance(rec, dict):
        return ["manifest must be a JSON object"]
    errs: list[str] = []
    required = {"schema", "experiment_id", "benchmark_id", "benchmark_version", "arm", "evidence_category",
                "synthetic", "fixture_sha256", "prompt_sha256"}
    optional = {"category", "model", "host_surface", "runtime_version", "groktitan_version", "groktitan_commit",
                "profile", "tools", "permissions", "resource_budget", "rubric_version", "acceptance_version",
                "measurement_availability", "limitations", "provenance", "notes"}
    _check_fields(rec, required, optional, errs)
    if rec.get("schema") != MANIFEST_SCHEMA:
        errs.append(f"schema must be '{MANIFEST_SCHEMA}'")
    _common(rec, errs)
    for k in ("fixture_sha256", "prompt_sha256"):
        v = rec.get(k)
        if k in rec and v is not None and not (isinstance(v, str) and SHA_RE.match(v)):
            errs.append(f"{k} must be a lowercase SHA-256 hex digest or null")
    for k in ("model", "host_surface", "runtime_version", "groktitan_version", "groktitan_commit", "profile",
              "rubric_version", "acceptance_version"):
        v = rec.get(k)
        if k in rec and v is not None and not (isinstance(v, str) and v.strip()):
            errs.append(f"{k} must be a non-empty string, null or 'unknown'")
        if v == 0:
            errs.append(f"{k}: use null or 'unknown' for unknown values, not 0")
    if rec.get("profile") not in (None, "unknown", "eco", "balanced", "apex"):
        errs.append("profile must be eco, balanced, apex, null or 'unknown'")
    budget = rec.get("resource_budget")
    if budget is not None:
        if not isinstance(budget, dict):
            errs.append("resource_budget must be an object or null")
        else:
            for k, v in budget.items():
                if v is not None and not is_number(v):
                    errs.append(f"resource_budget.{k} must be a number or null")
                elif v is not None and v < 0:
                    errs.append(f"resource_budget.{k} must not be negative")
    avail = rec.get("measurement_availability", {})
    if not isinstance(avail, dict) or any(v not in AVAILABILITY for v in avail.values()):
        errs.append(f"measurement_availability values must be one of {AVAILABILITY}")
    for k in ("tools", "permissions", "limitations"):
        v = rec.get(k)
        if v is not None and not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
            errs.append(f"{k} must be a list of strings")
    if rec.get("evidence_category") in LIVE and rec.get("model") in UNKNOWN and not rec.get("limitations"):
        errs.append("live evidence (E/F) must record the model identifier, or say in limitations why it is unavailable")
    return errs


def validate_result(rec) -> list[str]:
    """Validate a result record: structure plus contradictions the schema can detect."""
    if not isinstance(rec, dict):
        return ["result must be a JSON object"]
    errs: list[str] = []
    required = {"schema", "experiment_id", "benchmark_id", "benchmark_version", "arm", "evidence_category",
                "synthetic", "status"}
    optional = {"provenance", "acceptance", "observed_outcomes", "verification_evidence", "artifacts",
                "measurements", "human_evaluation", "limitations", "failure_category", "failure_details", "notes"}
    _check_fields(rec, required, optional, errs)
    if rec.get("schema") != RESULT_SCHEMA:
        errs.append(f"schema must be '{RESULT_SCHEMA}'")
    _common(rec, errs)
    if "provenance" in rec and rec["provenance"] not in PROVENANCE:
        errs.append(f"provenance must be one of {PROVENANCE}")
    status = rec.get("status")
    if status not in STATUSES:
        errs.append(f"status must be one of {STATUSES}")
    if rec.get("synthetic") is True and rec.get("provenance") not in (None, "synthetic"):
        errs.append("a synthetic record must have provenance 'synthetic'")
    if rec.get("provenance") == "synthetic" and rec.get("synthetic") is not True:
        errs.append("provenance 'synthetic' requires synthetic: true")
    acc = rec.get("acceptance")
    if acc is not None:
        if not isinstance(acc, dict):
            errs.append("acceptance must be an object")
        else:
            counts = {k: acc.get(k) for k in ("ran", "passed", "failed")}
            if any(v is not None and not (isinstance(v, int) and not isinstance(v, bool) and v >= 0)
                   for v in counts.values()):
                errs.append("acceptance ran/passed/failed must be non-negative integers or absent")
            elif all(v is not None for v in counts.values()):
                if counts["passed"] + counts["failed"] != counts["ran"]:
                    errs.append("acceptance: passed + failed must equal ran")
                if status == "completed_verified" and (counts["failed"] or not counts["ran"]):
                    errs.append("status completed_verified contradicts acceptance: "
                                f"{counts['failed']} failed of {counts['ran']} ran")
            elif status == "completed_verified":
                errs.append("status completed_verified needs complete acceptance counts (ran, passed, failed)")
    elif status == "completed_verified":
        errs.append("status completed_verified needs acceptance results")
    if status == "not_run":
        if acc or rec.get("measurements"):
            errs.append("status not_run cannot carry acceptance results or measurements")
    if status in ("completed_limited_verification", "partial", "blocked", "failed", "inconclusive") \
            and not (rec.get("limitations") or rec.get("failure_details")):
        errs.append(f"status {status} needs limitations or failure_details saying what remains")
    meas = rec.get("measurements") or {}
    if not isinstance(meas, dict):
        errs.append("measurements must be an object")
    else:
        for k, v in meas.items():
            if v is not None and not is_number(v):
                errs.append(f"measurements.{k} must be a finite number or null (null = unavailable)")
            elif is_number(v) and v < 0:
                errs.append(f"measurements.{k} must not be negative")
    for p in rec.get("artifacts", []) or []:
        if not safe_relative(p):
            errs.append(f"artifact path '{p}' must be relative with no traversal")
    fc = rec.get("failure_category")
    if fc is not None and fc not in FAILURE_CATEGORIES:
        errs.append(f"failure_category must be one of {FAILURE_CATEGORIES}")
    if fc in FUTURE_FAILURES and rec.get("evidence_category") not in LIVE:
        errs.append(f"failure_category '{fc}' is a future live category; it cannot appear in category "
                    f"{rec.get('evidence_category')} evidence")
    he = rec.get("human_evaluation")
    if he is not None:
        errs += _validate_human(he, rec)
    if rec.get("evidence_category") in LIVE and rec.get("provenance") != "imported":
        errs.append("live evidence (E/F) must have provenance 'imported'")
    return errs


def _validate_human(he, rec) -> list[str]:
    errs: list[str] = []
    if not isinstance(he, dict) or not isinstance(he.get("reviewers"), list):
        return ["human_evaluation must be an object with a reviewers list"]
    if rec.get("synthetic") is not True and rec.get("provenance") != "imported":
        errs.append("human_evaluation in a non-synthetic record must come from an imported record")
    seen = set()
    for r in he["reviewers"]:
        rid = r.get("reviewer_id") if isinstance(r, dict) else None
        if not (isinstance(rid, str) and ID_RE.match(rid)):
            errs.append("each reviewer needs a reviewer_id")
            continue
        if rid in seen:
            errs.append(f"duplicate reviewer_id '{rid}'")
        seen.add(rid)
        for dim, s in (r.get("scores") or {}).items():
            if s is not None and not (isinstance(s, int) and not isinstance(s, bool) and 1 <= s <= 5):
                errs.append(f"{rid}.{dim}: score must be an integer 1-5 or null (not rated)")
    return errs
