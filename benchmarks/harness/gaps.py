"""Known-gap review: every documented scenario gap must have a classified, evidence-linked review entry."""
from __future__ import annotations

import json
from pathlib import Path

import scenarios

REVIEW = Path(__file__).resolve().parent.parent / "suites" / "gap-review.json"
CLASSES = ("software-defect", "unsupported-capability", "evaluation-limitation", "design-decision")
STATUSES = ("open", "mitigated", "accepted-limit", "fixed")


def load(path: Path = REVIEW) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def scenario_gaps() -> dict[str, str]:
    return {f"{r['area']}/{r['name']}": r["known_gap"] for r in scenarios.run_all() if r["known_gap"]}


def errors(doc: dict | None = None, gaps: dict[str, str] | None = None) -> list[str]:
    doc = doc or load()
    gaps = scenario_gaps() if gaps is None else gaps
    errs, seen = [], set()
    for g in doc.get("gaps", []):
        k = g.get("key", "?")
        if k in seen:
            errs.append(f"{k}: duplicate review entry")
        seen.add(k)
        if g.get("classification") not in CLASSES:
            errs.append(f"{k}: classification must be one of {CLASSES}")
        if g.get("status") not in STATUSES:
            errs.append(f"{k}: status must be one of {STATUSES}")
        for f in ("user_impact", "verification_procedure", "note"):
            if not g.get(f):
                errs.append(f"{k}: missing '{f}'")
        if k not in gaps and g.get("status") != "fixed":
            errs.append(f"{k}: reviewed but no such known_gap scenario (a fixed gap must say status 'fixed')")
    for k in sorted(set(gaps) - seen):
        errs.append(f"{k}: documented gap has no review entry")
    return errs


def summary(doc: dict | None = None) -> dict:
    doc = doc or load()
    by_class, by_status = {}, {}
    for g in doc["gaps"]:
        by_class[g["classification"]] = by_class.get(g["classification"], 0) + 1
        by_status[g["status"]] = by_status.get(g["status"], 0) + 1
    return {"total": len(doc["gaps"]), "by_classification": dict(sorted(by_class.items())),
            "by_status": dict(sorted(by_status.items()))}
