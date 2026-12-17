"""Negative controls: deliberately wrong trusted fixtures that the evaluation must reject.

A control tests the benchmark, not an agent. It runs only trusted files in this repository
(overlays under benchmarks/controls). If a control unexpectedly passes the evaluation has a
coverage gap: strengthen the check, never relax it. A "blind spot" control records something
the automated checks cannot see, so the limitation stays visible instead of being hidden.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
ROOT = BENCH.parent
CONTROLS = BENCH / "controls"
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import procs  # noqa: E402
sys.path.insert(0, str(ROOT / "skills" / "titan-design" / "scripts"))

KINDS = ("engineering", "static-design", "probe-design", "interaction-design", "blind-spot-design", "scenario")
DETECTED = "detected"            # the evaluation rejected the control, as it should
UNEXPECTED_PASS = "UNEXPECTED_PASS"   # coverage gap: investigate
BLIND_SPOT = "blind_spot_confirmed"   # documented limit of the automated checks
UNAVAILABLE = "unavailable"      # required tool missing here


def load() -> dict:
    return json.loads((CONTROLS / "controls.json").read_text(encoding="utf-8"))


def definition_errors(doc: dict | None = None) -> list[str]:
    doc = doc or load()
    errs, seen = [], set()
    for c in doc.get("controls", []):
        cid = c.get("id", "?")
        if cid in seen:
            errs.append(f"{cid}: duplicate id")
        seen.add(cid)
        if c.get("kind") not in KINDS:
            errs.append(f"{cid}: unknown kind {c.get('kind')!r}")
        if not c.get("deficiency"):
            errs.append(f"{cid}: needs a deficiency description")
        if c.get("kind") == "engineering":
            if not (CONTROLS / c.get("overlay", "-")).is_dir():
                errs.append(f"{cid}: overlay directory missing")
            if not c.get("must_fail"):
                errs.append(f"{cid}: must_fail is required")
            if not (BENCH / "tasks" / c.get("task", "-") / "acceptance").is_dir():
                errs.append(f"{cid}: unknown task")
        elif c.get("kind") in ("static-design", "probe-design", "blind-spot-design", "interaction-design"):
            if not (CONTROLS / c.get("path", "-")).exists():
                errs.append(f"{cid}: path missing")
        if c.get("kind") == "interaction-design":
            for d in (c.get("path", "-"), c.get("positive_path", "-")):
                if not ((CONTROLS / d / "spec.json").is_file() and (CONTROLS / d / "index.html").is_file()):
                    errs.append(f"{cid}: {d} needs index.html and spec.json")
        if c.get("kind") == "blind-spot-design" and not c.get("blind_spot"):
            errs.append(f"{cid}: blind_spot explanation is required")
    return errs


def _engineering(c: dict) -> dict:
    import make_workdir
    import run_acceptance
    with tempfile.TemporaryDirectory() as tmp:
        work = make_workdir.make(c["task"], Path(tmp) / "work")
        shutil.copytree(CONTROLS / c["overlay"], work, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        res = run_acceptance.run(c["task"], work)
    failed = set(res["failed_tests"])
    missing = [t for t in c["must_fail"] if t not in failed]
    wrongly_failing = [t for t in c.get("must_pass", []) if t in failed]
    ok = res["result"] == "failed" and not missing and not wrongly_failing
    return {"outcome": DETECTED if ok else UNEXPECTED_PASS, "failed": len(failed), "ran": res["ran"],
            "detail": ("rejected as expected" if ok else
                       f"control not rejected as designed: must_fail not failing {missing}; must_pass failing {wrongly_failing}")}


def _static(c: dict) -> dict:
    import static_check
    res = static_check.run(str(CONTROLS / c["path"]))
    found = {f["check"] for f in res["findings"]}
    missing = [x for x in c["expect_checks"] if x not in found]
    return {"outcome": DETECTED if not missing else UNEXPECTED_PASS, "findings": sorted(found),
            "detail": "flagged by the static check" if not missing else f"not flagged: {missing}"}


def _blind(c: dict) -> dict:
    import static_check
    res = static_check.run(str(CONTROLS / c["path"]))
    silent = res["total_findings"] == 0
    return {"outcome": BLIND_SPOT if silent else DETECTED, "findings": sorted({f["check"] for f in res["findings"]}),
            "detail": c["blind_spot"] if silent else "a static finding now exists; update the control"}


def _probe(c: dict) -> dict:
    page = CONTROLS / c["path"] / "index.html"
    got = procs.node_probe(page, f"{c['narrow']}x844,{c['wide']}x900")
    if got is None:
        return {"outcome": UNAVAILABLE, "detail": "node is not installed or the probe could not run; it was not run"}
    code, out = got
    if code == 3:
        return {"outcome": UNAVAILABLE, "detail": "Playwright or Chromium is not available; the probe was not run"}
    try:
        over = {r["viewport"]["width"]: r["pageOverflowX"] for r in json.loads(out)["results"]}
    except (ValueError, KeyError):
        return {"outcome": UNAVAILABLE, "detail": "probe output could not be read"}
    ok = over.get(c["narrow"], 0) > 0 and over.get(c["wide"], 1) == 0
    return {"outcome": DETECTED if ok else UNEXPECTED_PASS, "overflow_px": over,
            "detail": "overflow only at the narrow viewport, as designed" if ok else f"unexpected overflow pattern {over}"}


def _scenario(c: dict) -> dict:
    import scenarios
    for spec in scenarios.load_files():
        if spec["area"] != c["area"]:
            continue
        for r in scenarios.run_file(spec):
            if r["name"] == c["name"]:
                rejected = r["ok"] and r["expect"] == "invalid" and bool(r["errors"])
                return {"outcome": DETECTED if rejected else UNEXPECTED_PASS, "errors": r["errors"][:2],
                        "detail": "the validator rejected the record" if rejected else "the validator accepted it"}
    return {"outcome": UNEXPECTED_PASS, "detail": "scenario not found"}


def _interaction(c: dict) -> dict:
    """The probe must fail the page that does nothing AND pass the page that works, or it proves nothing."""
    results = {}
    for label, d in (("faulty", c["path"]), ("working", c["positive_path"])):
        got = procs.node_interaction(CONTROLS / d / "index.html", CONTROLS / d / "spec.json")
        if got is None or got[0] == 3:
            return {"outcome": UNAVAILABLE, "detail": "node or Playwright/Chromium is not available; the interaction probe was not run"}
        if got[0] not in (0, 1):
            return {"outcome": UNAVAILABLE, "detail": f"the probe did not complete (exit {got[0]}); not treated as a result"}
        results[label] = got[0]
    ok = results["faulty"] == 1 and results["working"] == 0
    return {"outcome": DETECTED if ok else UNEXPECTED_PASS, "exit_codes": results,
            "detail": "the stated expectation failed on the faulty page and held on the working page" if ok
            else f"unexpected probe results {results}: a probe that cannot tell the two apart proves nothing"}


RUNNERS = {"engineering": _engineering, "static-design": _static, "probe-design": _probe, "interaction-design": _interaction,
           "blind-spot-design": _blind, "scenario": _scenario}


def run_all(only: str | None = None, include_probe: bool = True) -> list[dict]:
    out = []
    for c in load()["controls"]:
        if only and c["id"] != only:
            continue
        if c["kind"] == "probe-design" and not include_probe:
            continue
        out.append({"id": c["id"], "kind": c["kind"], "deficiency": c["deficiency"], **RUNNERS[c["kind"]](c)})
    return out


def problems(results: list[dict]) -> list[str]:
    return [f"{r['id']}: {r['detail']}" for r in results if r["outcome"] == UNEXPECTED_PASS]
