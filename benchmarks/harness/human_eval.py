"""Blinded human evaluation helpers: neutral artifact ids, reviewer records, disagreement report.

No reviewer is recruited or simulated here. Scores are accepted only from supplied review
records; records marked synthetic are labelled in every report. The coding agent that built
GrokTitan is not a substitute for independent reviewers.
"""
from __future__ import annotations

import hashlib
import random
import statistics

from evidence import ID_RE

DIMENSIONS_DESIGN = ("art_direction_fit", "typography", "composition", "visual_hierarchy", "brand_suitability",
                     "visual_consistency", "originality", "interaction_quality", "craftsmanship")
DISAGREEMENT_RANGE = 2  # reviewers more than this far apart on one artifact and dimension are flagged


def blind_assign(artifact_labels: list[str], seed: str) -> dict:
    """Map real labels (for example 'run-12/stock') to neutral ids like 'A-3f9c'.

    Deterministic for a seed so the key can be regenerated; keep the key away from reviewers.
    """
    labels = sorted(set(artifact_labels))
    rng = random.Random(seed)
    order = labels[:]
    rng.shuffle(order)
    mapping = {}
    for i, label in enumerate(order, 1):
        tag = hashlib.sha256(f"{seed}:{label}".encode()).hexdigest()[:4]
        mapping[label] = f"A{i:02d}-{tag}"
    return {"seed_hash": hashlib.sha256(seed.encode()).hexdigest()[:12], "mapping": mapping,
            "note": "Reviewers see only the neutral ids. Store this key separately until scoring is complete."}


def check_review(rec: dict, known_ids: set[str] | None = None) -> list[str]:
    errs = []
    rid = rec.get("reviewer_id")
    if not (isinstance(rid, str) and ID_RE.match(rid)):
        errs.append("reviewer_id must be a short identifier (no real names or emails)")
    if not isinstance(rec.get("rubric_version"), str):
        errs.append("rubric_version is required")
    for a in rec.get("ratings", []):
        aid = a.get("artifact")
        if known_ids is not None and aid not in known_ids:
            errs.append(f"unknown artifact id {aid!r}")
        for dim, s in (a.get("scores") or {}).items():
            if s is not None and not (isinstance(s, int) and not isinstance(s, bool) and 1 <= s <= 5):
                errs.append(f"{aid}.{dim}: score must be an integer 1-5 or null")
    if not isinstance(rec.get("ratings"), list):
        errs.append("ratings must be a list")
    return errs


def aggregate(reviews: list[dict]) -> dict:
    """Per artifact and dimension: ratings, median, range, missing count, disagreement flag. No composite score."""
    table: dict[str, dict[str, list]] = {}
    reviewers = sorted({r["reviewer_id"] for r in reviews})
    for r in reviews:
        for a in r.get("ratings", []):
            for dim, s in (a.get("scores") or {}).items():
                table.setdefault(a["artifact"], {}).setdefault(dim, []).append((r["reviewer_id"], s))
    out = {}
    for art, dims in sorted(table.items()):
        out[art] = {}
        for dim, vals in sorted(dims.items()):
            nums = [s for _, s in vals if isinstance(s, int)]
            missing = len(reviewers) - len(nums)
            row = {"ratings": len(nums), "missing": missing}
            if nums:
                row.update(median=statistics.median(nums), min=min(nums), max=max(nums),
                           disagreement=(max(nums) - min(nums)) > DISAGREEMENT_RANGE)
            out[art][dim] = row
    return {"reviewers": reviewers, "artifacts": out,
            "note": "Descriptive only. With fewer than three reviewers no agreement statistic is meaningful. "
                    "Dimensions are never combined into an overall score."}
