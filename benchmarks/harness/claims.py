"""Claims registry validation: keep public wording inside the available evidence."""
from __future__ import annotations

import json
from pathlib import Path

from evidence import CATEGORIES, ID_RE, LIVE

STATUSES = ("SUPPORTED", "DOCUMENTED", "PRELIMINARY", "UNVERIFIED", "REJECTED")
REQUIRED = ("id", "claim", "evidence_category", "status", "version", "limitations")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def errors(doc: dict, repo_root: Path) -> list[str]:
    errs: list[str] = []
    seen = set()
    for c in doc.get("claims", []):
        cid = c.get("id", "?")
        for k in REQUIRED:
            if c.get(k) in (None, "", []):
                errs.append(f"{cid}: missing '{k}'")
        if not (isinstance(cid, str) and ID_RE.match(cid)):
            errs.append(f"{cid}: invalid id")
        if cid in seen:
            errs.append(f"{cid}: duplicate id")
        seen.add(cid)
        status, cat = c.get("status"), c.get("evidence_category")
        if status not in STATUSES:
            errs.append(f"{cid}: status must be one of {STATUSES}")
        cats = cat if isinstance(cat, list) else [cat]
        if any(x not in CATEGORIES and x != "none" for x in cats):
            errs.append(f"{cid}: unknown evidence category {cat!r}")
        artifacts = c.get("artifacts", [])
        for a in artifacts:
            if not (repo_root / a).exists():
                errs.append(f"{cid}: supporting artifact does not exist: {a}")
        if status in ("SUPPORTED", "PRELIMINARY", "DOCUMENTED") and not artifacts:
            errs.append(f"{cid}: status {status} needs at least one supporting artifact")
        if status == "SUPPORTED" and any(x in LIVE for x in cats):
            errs.append(f"{cid}: SUPPORTED cannot rest on live evidence (E/F), which is pending")
        if status == "SUPPORTED" and cats == ["D"]:
            errs.append(f"{cid}: documentation alone (D) gives DOCUMENTED, not SUPPORTED")
        if status == "DOCUMENTED" and "D" not in cats:
            errs.append(f"{cid}: DOCUMENTED requires evidence category D")
        if status == "SUPPORTED" and not (c.get("measurement_method") or "A" in cats):
            errs.append(f"{cid}: SUPPORTED needs a measurement_method (or static evidence A)")
    return errs


def public_text_problems(text: str, doc: dict) -> list[str]:
    """Flag README-style sentences that quote a claim that is UNVERIFIED or REJECTED as a plain statement."""
    probs = []
    lowered = text.lower()
    for c in doc.get("claims", []):
        if c.get("status") in ("UNVERIFIED", "REJECTED") and c.get("claim", "").lower() in lowered:
            probs.append(f"{c['id']}: {c['status']} claim appears verbatim in public text")
    return probs
