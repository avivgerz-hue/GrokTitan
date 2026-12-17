"""Titan Replay: trusted local checks, suites and reproduction records.

Every check runs repository code only. No check calls a model, reads credentials, uses the
network or executes a command taken from a record. A replay record identifies the check
definition, its input fingerprints, the harness version and the environment, so that a
contributor can rerun the same trusted procedure and compare the outcome. Reproducing a
deterministic check says nothing about reproducing stochastic model behaviour.
"""
from __future__ import annotations

import io
import json
import platform
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
for p in (ROOT / "tools", HERE, BENCH):
    sys.path.insert(0, str(p))

import ablation  # noqa: E402
import catalog as catalog_mod  # noqa: E402
import claims  # noqa: E402
import controls  # noqa: E402
import gaps  # noqa: E402
import integrity  # noqa: E402
import local_eval  # noqa: E402
import procs  # noqa: E402
import reporting  # noqa: E402
import routing_scenarios  # noqa: E402
import scenarios  # noqa: E402
from evidence import sha256_bytes, sha256_file  # noqa: E402

CHECKS = BENCH / "suites" / "checks.json"
SUITES = BENCH / "suites" / "suites.json"
REPLAY_SCHEMA = "groktitan-replay/1"


def load_checks() -> dict:
    return json.loads(CHECKS.read_text(encoding="utf-8"))


def load_suites() -> dict:
    return json.loads(SUITES.read_text(encoding="utf-8"))


def registry_errors() -> list[str]:
    errs, ids = [], {c["id"] for c in load_checks()["checks"]}
    for c in load_checks()["checks"]:
        for f in ("title", "category", "evidence_category", "procedure", "inputs", "limitations"):
            if not c.get(f):
                errs.append(f"{c.get('id', '?')}: missing '{f}'")
        if c.get("evidence_category") in ("E", "F"):
            errs.append(f"{c['id']}: a local check cannot be live evidence (E/F)")
        for i in c.get("inputs", []):
            if not (ROOT / i).is_file():
                errs.append(f"{c['id']}: input {i} is not a file")
        if c["id"] not in IMPLS:
            errs.append(f"{c['id']}: no implementation")
    for k in sorted(set(IMPLS) - ids):
        errs.append(f"{k}: implementation without a registry entry")
    seen = set()
    for s in load_suites()["suites"]:
        if s["id"] in seen:
            errs.append(f"{s['id']}: duplicate suite")
        seen.add(s["id"])
        if s["executable"] is False and s.get("checks"):
            errs.append(f"{s['id']}: a non-executable suite must not list checks")
        for k in s.get("checks", []):
            if k not in ids:
                errs.append(f"{s['id']}: unknown check {k}")
    return errs


# --------------------------------------------------------------------------- implementations
def _capture(fn, argv):
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        code = fn(argv)
    return code, buf.getvalue()


def _res(ok: bool, summary: str, data: dict | None = None) -> dict:
    return {"ok": ok, "summary": summary, "data": data or {}}


def c_catalog() -> dict:
    cat = integrity.load_catalog()
    lock = json.loads(integrity.LOCK.read_text(encoding="utf-8"))
    errs = integrity.catalog_errors(cat) + catalog_mod.v2_errors(cat) + integrity.verify_lock(cat, lock)
    return _res(not errs, f"{len(cat['benchmarks'])} benchmarks" + (f"; {len(errs)} problems: {errs[:2]}" if errs else ""),
                {"benchmarks": len(cat["benchmarks"]), "errors": errs})


def c_coverage() -> dict:
    un = catalog_mod.uncovered(integrity.load_catalog())
    return _res(not un, "all documented topics covered" if not un else f"uncovered: {un}", {"uncovered": un})


def c_fixture_selfcheck() -> dict:
    rows = local_eval.engineering_selfcheck()
    bad = [r["task"] for r in rows if not (r["start_result"] == "failed" and r["reference_result"] == "passed" and r["failures_match_lock"])]
    return _res(not bad, f"{len(rows)} engineering tasks: starts failing, reference passes, failures match the lock" if not bad else f"failed: {bad}",
                {"tasks": [{"task": r["task"], "start_failed": r["start_failed"], "start_ran": r["start_ran"],
                            "reference_ran": r["reference_ran"]} for r in rows]})


def _controls(kinds: tuple[str, ...], include_probe: bool = False) -> dict:
    rows = [r for r in controls.run_all(include_probe=include_probe) if r["kind"] in kinds]
    bad = controls.problems(rows)
    unavailable = [r["id"] for r in rows if r["outcome"] == controls.UNAVAILABLE]
    summary = {k: sum(1 for r in rows if r["outcome"] == k) for k in (controls.DETECTED, controls.BLIND_SPOT, controls.UNAVAILABLE, controls.UNEXPECTED_PASS)}
    # an unavailable probe is reported, not failed: the limitation stays visible
    return _res(not bad, f"{len(rows)} controls: " + ", ".join(f"{v} {k}" for k, v in summary.items() if v) + (f"; PROBLEMS {bad}" if bad else ""),
                {"outcomes": {r["id"]: r["outcome"] for r in rows}, "unavailable": unavailable})


def c_controls_engineering() -> dict:
    return _controls(("engineering",))


def c_controls_design() -> dict:
    return _controls(("static-design", "blind-spot-design", "scenario"))


def c_controls_probe() -> dict:
    return _controls(("probe-design",), include_probe=True)


def c_scenarios() -> dict:
    res = scenarios.run_all()
    bad = [f"{r['area']}/{r['name']}" for r in res if not r["ok"]]
    gaps_n = sum(1 for r in res if r["known_gap"])
    return _res(not bad, f"{len(res)} cases, {gaps_n} documented gaps, {len(bad)} unexpected",
                {"cases": len(res), "known_gaps": gaps_n, "unexpected": bad, "areas": len(scenarios.summarize(res))})


def c_gap_review() -> dict:
    errs = gaps.errors()
    return _res(not errs, f"{gaps.summary()['total']} gaps reviewed" + (f"; {errs[:2]}" if errs else ""), {"summary": gaps.summary(), "errors": errs})


def c_routing() -> dict:
    res = routing_scenarios.run()
    bad = [r["id"] for r in res if not r["ok"]]
    return _res(not bad, f"{len(res)} routing scenarios, {len(bad)} unexpected", {"scenarios": len(res), "unexpected": bad})


def c_context() -> dict:
    rows = local_eval.context_routes()
    reg = local_eval.context_regressions(rows)
    return _res(not reg, f"{len(rows)} routes; {len(reg)} grew beyond tolerance",
                {"routes": {r["route"]: {"initial": r["initial_est_tokens"], "expanded": r["expanded_est_tokens"],
                                         "first_phase": r["first_phase_est_tokens"]} for r in rows},
                 "growth": [g["route"] for g in reg], "unit": "estimated tokens (characters/4), not provider usage"})


def c_ablation_configs() -> dict:
    errs = ablation.config_errors()
    rows = ablation.footprints() if not errs else []
    return _res(not errs, f"8 configurations x {len(rows) // 8 if rows else 0} routes" + (f"; {errs[:2]}" if errs else ""),
                {"errors": errs, "rows": len(rows)})


def c_compaction() -> dict:
    rows = local_eval.compaction()
    lost = [r["case"] for r in rows if r["material_lines_preserved"] != r["material_lines_expected"]]
    return _res(not lost, f"{len(rows)} cases; material lines lost in {len(lost)}",
                {"cases": {r["case"]: [r["original_bytes"], r["compacted_bytes"], r["material_lines_preserved"], r["material_lines_expected"]] for r in rows}})


def c_efficiency_fixtures() -> dict:
    r = local_eval.memory_workflow_verify()
    bad = [k for k, v in r.items() if v["checks"] != v["passed"]]
    return _res(not bad, f"{len(r)} fixtures; failing: {bad}", {"fixtures": r})


def c_skills() -> dict:
    import compat_matrix
    v = local_eval.validators()
    code, _ = _capture(compat_matrix.main, ["--check"])
    bad = [k for k, x in v.items() if x["exit"] != 0] + ([] if code == 0 else ["compat_matrix"])
    return _res(not bad, "validators clean" if not bad else f"failing: {bad}", {"exit_codes": {k: x["exit"] for k, x in v.items()}, "compat_matrix_exit": code})


def c_references() -> dict:
    import ref_graph
    g = ref_graph.build(ROOT / "skills")
    bad = g["problems"] + g["orphans"]
    return _res(not bad, f"{g['nodes']} files, {len(g['problems'])} problems, {len(g['orphans'])} orphans", {"nodes": g["nodes"], "problems": g["problems"], "orphans": g["orphans"]})


def c_claims() -> dict:
    doc = claims.load(ROOT / "docs" / "claims-registry.json")
    errs = claims.errors(doc, ROOT)
    reg = json.loads((ROOT / "docs" / "improvement-register.json").read_text(encoding="utf-8"))
    errs += reporting.register_errors(reg)
    return _res(not errs, f"{len(doc['claims'])} claims, {len(reg['entries'])} register entries" + (f"; {errs[:2]}" if errs else ""),
                {"claims": len(doc["claims"]), "entries": len(reg["entries"]), "errors": errs})


def c_packages() -> dict:
    p = local_eval.packages()
    bad = [k for k, v in p.items() if not (v.get("reproducible") and v.get("validate1_exit") == 0 and v.get("validate2_exit") == 0)]
    return _res(not bad, f"{len(p)} distributions; failing: {bad}", {k: {"files": v.get("files"), "bytes": v.get("bytes"), "reproducible": v.get("reproducible")} for k, v in p.items()})


def c_install_fixture() -> dict:
    r = local_eval.install_fixture()
    ok = r["unrelated_skill_preserved"] and r["left_after_uninstall"] == ["unrelated-skill"] and all(r[k] == 0 for k in ("preview", "apply", "verify", "repeat", "uninstall"))
    return _res(ok, "install cycle clean; unrelated skill preserved" if ok else f"install cycle problem: {r}", r)


def c_public_evidence() -> dict:
    import observatory
    path = ROOT / "docs" / "public-evidence.json"
    if not path.is_file():
        return _res(False, "docs/public-evidence.json is missing: run titan_eval.py public-evidence --write", {})
    now = observatory.public_evidence()
    same = json.loads(path.read_text(encoding="utf-8")) == now
    return _res(same, "public evidence matches the repository" if same else "docs/public-evidence.json is out of date: run titan_eval.py public-evidence --write", {})


IMPLS = {"catalog": c_catalog, "coverage": c_coverage, "fixture-selfcheck": c_fixture_selfcheck,
         "controls-engineering": c_controls_engineering, "controls-design": c_controls_design, "controls-probe": c_controls_probe,
         "scenarios": c_scenarios, "gap-review": c_gap_review, "routing": c_routing, "context": c_context,
         "ablation-configs": c_ablation_configs, "compaction": c_compaction, "efficiency-fixtures": c_efficiency_fixtures,
         "skills": c_skills, "references": c_references, "claims": c_claims, "packages": c_packages,
         "install-fixture": c_install_fixture, "public-evidence": c_public_evidence}


# --------------------------------------------------------------------------- suites
def run_check(check_id: str) -> dict:
    meta = next((c for c in load_checks()["checks"] if c["id"] == check_id), None)
    if meta is None:
        raise KeyError(check_id)
    out = IMPLS[check_id]()
    return {"id": check_id, "title": meta["title"], "evidence_category": meta["evidence_category"], **out}


def run_suite(name: str, include_slow: bool = True) -> list[dict]:
    suite = next((s for s in load_suites()["suites"] if s["id"] == name), None)
    if suite is None:
        raise KeyError(name)
    if not suite["executable"]:
        raise PermissionError(f"suite '{name}' is not executable: it lists prepared live protocols that are never run by any command")
    slow = {c["id"] for c in load_checks()["checks"] if c["slow"]}
    return [run_check(k) for k in suite["checks"] if include_slow or k not in slow]


# --------------------------------------------------------------------------- replay
def _git(*args: str) -> str | None:
    return procs.git(ROOT, *args)


def harness_digest() -> str:
    parts = sorted(p for p in HERE.glob("*.py"))
    return sha256_bytes(b"".join(p.name.encode() + sha256_file(p).encode() for p in parts))


def replay_record(check_id: str) -> dict:
    meta = next(c for c in load_checks()["checks"] if c["id"] == check_id)
    out = IMPLS[check_id]()
    dirty = _git("status", "--porcelain")
    return {"schema": REPLAY_SCHEMA, "check_id": check_id, "evidence_category": meta["evidence_category"],
            "definition_sha256": sha256_bytes(json.dumps(meta, sort_keys=True).encode()),
            "procedure": meta["procedure"], "inputs": {i: sha256_file(ROOT / i) for i in meta["inputs"]},
            "harness_sha256": harness_digest(),
            "source_revision": _git("rev-parse", "HEAD") or "unknown",
            "working_tree": "unknown" if dirty is None else ("clean" if not dirty else "modified"),
            "environment": {"python": platform.python_version(), "implementation": platform.python_implementation(), "system": platform.system()},
            "outcome": {"ok": out["ok"], "summary": out["summary"], "data_sha256": sha256_bytes(json.dumps(out["data"], sort_keys=True).encode())},
            "limitations": meta["limitations"] + ["reproduces a deterministic check; says nothing about model behaviour"]}


def compare_replay(recorded: dict, now: dict) -> dict:
    """Classify a fresh run against a stored record. Differences are explained, never silently ignored."""
    if recorded.get("schema") != REPLAY_SCHEMA or recorded.get("check_id") != now["check_id"]:
        return {"verdict": "unsupported", "reasons": ["not a replay record for this check"]}
    reasons = []
    if recorded.get("definition_sha256") != now["definition_sha256"]:
        reasons.append("the check definition changed")
    if recorded.get("harness_sha256") != now["harness_sha256"]:
        reasons.append("the harness code changed")
    for p in sorted(set(recorded.get("inputs", {})) | set(now["inputs"])):
        if recorded.get("inputs", {}).get(p) != now["inputs"].get(p):
            reasons.append(f"input changed: {p}")
    same = recorded.get("outcome", {}).get("data_sha256") == now["outcome"]["data_sha256"] and \
        recorded.get("outcome", {}).get("ok") == now["outcome"]["ok"]
    if same and not reasons:
        return {"verdict": "reproduced", "reasons": ["same procedure, same inputs, same outcome"]}
    if same:
        return {"verdict": "reproduced_with_changes", "reasons": ["same outcome but the procedure or inputs differ:"] + reasons}
    if reasons:
        return {"verdict": "potentially_stale", "reasons": ["outcome differs and the recorded conditions no longer hold:"] + reasons}
    return {"verdict": "not_reproduced", "reasons": ["outcome differs under identical recorded conditions: investigate (environment, nondeterminism or a defect)"]}
