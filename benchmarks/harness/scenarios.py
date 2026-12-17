"""Synthetic scenario runner (evidence category C).

Each scenario file holds a valid `base` document and cases that patch it (JSON merge
patch: a null value deletes a key; lists are replaced). A case states whether the
shipped validator should accept or reject the document and which message fragments
must appear. A case with `known_gap` documents something the validator cannot detect:
it must be ACCEPTED, and the gap is reported rather than hidden.

These scenarios evaluate deterministic validators. They say nothing about how a live
model behaves.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
ROOT = BENCH.parent
SCENARIOS = BENCH / "suites" / "scenarios"
for sub in ("tools", "skills/titan-verify/scripts", "skills/titan-memory/scripts", "skills/titan-workflow/scripts"):
    sys.path.insert(0, str(ROOT / sub))


def merge(base, patch):
    if not isinstance(patch, dict) or not isinstance(base, dict):
        return copy.deepcopy(patch)
    out = copy.deepcopy(base)
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = merge(out.get(k), v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def _validator(area: str):
    import artifacts
    import memory
    import workflow
    if area in ("evidence", "acceptance", "research", "product-brief", "adr", "debug", "task-plan", "requirements",
                "handoff", "strategy-change", "state-model", "evidence-freshness"):
        return lambda doc, baseline=None: (artifacts.validate(area, doc, baseline), [])
    if area == "memory":
        return lambda doc, baseline=None: memory.validate(doc, dt.date(2026, 12, 16))
    if area == "workflow":
        return lambda doc, baseline=None: workflow.validate(doc)
    raise ValueError(f"unknown area {area}")


def load_files(directory: Path = SCENARIOS) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(directory.glob("*.json"))]


def run_file(spec: dict) -> list[dict]:
    validate = _validator(spec["area"])
    results = []
    for case in spec["cases"]:
        doc = merge(spec["base"], case.get("patch", {})) if case.get("patch") is not None else spec["base"]
        if case.get("replace") is not None:
            doc = case["replace"]
        baseline = merge(spec["base"], case["baseline_patch"]) if "baseline_patch" in case else None
        errs, warns = validate(doc, baseline)
        want = case["expect"]
        problems = []
        if want == "valid" and errs:
            problems.append(f"expected valid, got errors {errs[:2]}")
        if want == "invalid":
            if not errs:
                problems.append("expected invalid, but the validator accepted it")
            for frag in case.get("contains", []):
                if not any(frag in e for e in errs):
                    problems.append(f"no error contains {frag!r}")
        for frag in case.get("contains_warning", []):
            if not any(frag in w for w in warns):
                problems.append(f"no warning contains {frag!r}")
        results.append({"area": spec["area"], "name": case["name"], "expect": want,
                        "known_gap": case.get("known_gap"), "ok": not problems, "problems": problems,
                        "errors": errs, "warnings": warns})
    return results


def run_all(directory: Path = SCENARIOS) -> list[dict]:
    out = []
    for spec in load_files(directory):
        out += run_file(spec)
    return out


def summarize(results: list[dict]) -> dict:
    by_area: dict[str, dict] = {}
    for r in results:
        a = by_area.setdefault(r["area"], {"cases": 0, "ok": 0, "rejected_as_expected": 0, "known_gaps": 0})
        a["cases"] += 1
        a["ok"] += r["ok"]
        a["rejected_as_expected"] += r["ok"] and r["expect"] == "invalid"
        a["known_gaps"] += bool(r["known_gap"])
    return by_area
