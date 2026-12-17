"""Collect deterministic local measurements (evidence categories A and B, plus C for scenarios).

Everything here is computed from files in this repository. Sizes are characters, bytes
and words, plus the project's characters/4 estimate. They are not tokenizer counts, not
provider-reported tokens and not subscription usage. No network, no model, no
credentials. Subprocesses are used only to run this repository's own tests when asked.
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import time
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
SKILLS = ROOT / "skills"
for p in (ROOT / "tools", HERE, BENCH, BENCH / "efficiency", SKILLS / "titan-flux" / "scripts"):
    sys.path.insert(0, str(p))

import compact_output  # noqa: E402
import context_plan  # noqa: E402
import integrity  # noqa: E402
import scenarios  # noqa: E402
import titan_registry as tr  # noqa: E402

ROUTES = BENCH / "context" / "routes.json"
CONTEXT_DIR = BENCH / "context"
F2 = BENCH / "efficiency" / "f2-compaction"
NOTE = ("est_tokens = characters/4. It is an estimate, not a tokenizer count, not provider-reported "
        "tokens and not subscription usage.")


def _capture(fn, argv) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        code = fn(argv)
    return code, buf.getvalue()


def inventory() -> dict:
    reg = tr.load(tr.DEFAULT_REGISTRY)
    skills = []
    for d in sorted(p for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()):
        text = (d / "SKILL.md").read_text(encoding="utf-8")
        refs = sorted((d / "references").glob("*.md")) if (d / "references").is_dir() else []
        scripts = sorted((d / "scripts").glob("*")) if (d / "scripts").is_dir() else []
        skills.append({"skill": d.name, "skill_md_chars": len(text), "skill_md_bytes": len(text.encode("utf-8")),
                       "skill_md_words": len(text.split()), "skill_md_est_tokens": context_plan.measure(text)["est_tokens"],
                       "references": len(refs), "reference_chars": sum(len(r.read_text(encoding="utf-8")) for r in refs),
                       "scripts": len([s for s in scripts if s.is_file() and s.suffix in (".py", ".mjs")])})
    caps = reg["capabilities"]
    statuses: dict[str, int] = {}
    for c in caps:
        statuses[c["status"]] = statuses.get(c["status"], 0) + 1
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    return {"skills": skills, "skill_count": len(skills), "registry_capabilities": len(caps),
            "registry_status_counts": dict(sorted(statuses.items())),
            "benchmark_tasks": {"design": len(list((BENCH / "tasks").glob("design-*"))),
                                "engineering": len(list((BENCH / "tasks").glob("eng-*")))},
            "routing_fixture_cases": len(json.loads((ROOT / "tests" / "fixtures" / "routing.json").read_text(
                encoding="utf-8"))["cases"]),
            "test_modules": len(tests)}


def validators() -> dict:
    import compat_matrix
    import context_audit
    import validate_skills
    out = {}
    code, text = _capture(validate_skills.main, ["--strict-spec"])
    out["validate_skills_strict_spec"] = {"exit": code, "skills_ok": text.count("\nOK ") + text.startswith("OK ")}
    code, text = _capture(tr.main, [])
    out["registry"] = {"exit": code}
    code, text = _capture(context_audit.main, [])
    out["context_audit"] = {"exit": code, "summary": [l for l in text.splitlines() if l.startswith("RESULT")]}
    code, text = _capture(compat_matrix.main, ["--check"])
    out["compatibility_matrix"] = {"exit": code}
    return out


def eager_tokens(spec: dict, reg: dict, plan: dict) -> int:
    """HYPOTHETICAL: every SKILL.md and reference file of every selected skill plus L0 discovery."""
    caps = tr.capability_map(reg)
    selected = plan["capabilities"]["primary"] + plan["capabilities"]["supporting"]
    folders = {tr.HOME_SKILL} | {caps[c]["skill"] for c in selected if caps[c].get("skill")}
    total = plan["context"]["discovery_L0"]["est_tokens"]
    for folder in folders:
        files = [SKILLS / folder / "SKILL.md", *sorted((SKILLS / folder / "references").glob("*.md"))]
        total += sum(context_plan.measure(context_plan.skill_text(f))["est_tokens"] for f in files)
    return total


def context_routes() -> list[dict]:
    reg = tr.load(tr.DEFAULT_REGISTRY)
    specs = json.loads(ROUTES.read_text(encoding="utf-8"))["routes"]
    baseline = {o["id"]: o for o in json.loads((CONTEXT_DIR / "baseline-4867e75.json").read_text(encoding="utf-8"))}
    after = {o["id"]: o for o in json.loads((CONTEXT_DIR / "after-m05.json").read_text(encoding="utf-8"))}
    m08 = {o["id"]: o for o in json.loads((CONTEXT_DIR / "baseline-m08.json").read_text(encoding="utf-8"))}
    thresholds = json.loads((CONTEXT_DIR / "thresholds.json").read_text(encoding="utf-8"))
    rows = []
    for spec in specs:
        pl = context_plan.plan(spec, reg, SKILLS)
        c = pl["context"]
        now = c["initial"]["est_tokens"]
        rows.append({
            "route": spec["id"], "profile": pl["profile"],
            "selected": pl["capabilities"]["primary"] + pl["capabilities"]["supporting"],
            "required_files": [r["file"] for r in pl["required"]],
            "deferred_files": [r["file"] for r in pl["deferred"]],
            "unique_files_initial": c["unique_files_initial"], "unique_files_expanded": c["unique_files_expanded"],
            "initial_chars": c["initial"]["chars"], "initial_words": c["initial"]["words"],
            "initial_est_tokens": now, "expanded_est_tokens": c["expanded"]["est_tokens"],
            "duplicates_removed": len(pl["duplicates_removed"]),
            "largest": pl["largest"][:3],
            "hypothetical_eager_est_tokens": eager_tokens(spec, reg, pl),
            "m04_baseline_initial_est_tokens": baseline[spec["id"]]["context"]["initial"]["est_tokens"],
            "recorded_m05_initial_est_tokens": after[spec["id"]]["context"]["initial"]["est_tokens"],
            "m08_baseline_initial_est_tokens": m08[spec["id"]]["context"]["initial"]["est_tokens"],
            "m08_baseline_expanded_est_tokens": m08[spec["id"]]["context"]["expanded"]["est_tokens"],
            "expanded_est_tokens_now": c["expanded"]["est_tokens"],
            "first_phase": pl["attribution"]["phases"]["first_phase"],
            "first_phase_est_tokens": pl["attribution"]["phases"]["first_phase_initial_est_tokens"],
            "file_est_tokens": {x["file"]: x["est_tokens"] for x in pl["required"] + pl["deferred"]},
            "recorded_file_est_tokens": {x["file"]: x["est_tokens"] for x in after[spec["id"]]["required"] + after[spec["id"]]["deferred"]},
            "advisory_target_est_tokens": thresholds["targets"].get(spec["id"]),
            "regression_tolerance": thresholds["regression_tolerance"]})
    return rows


def context_regressions(rows: list[dict] | None = None) -> list[dict]:
    """Routes whose planned initial context grew beyond the tolerance versus the recorded measurement."""
    out = []
    for r in rows or context_routes():
        rec, now, tol = r["recorded_m05_initial_est_tokens"], r["initial_est_tokens"], r["regression_tolerance"]
        if now > rec * (1 + tol):
            cur, old = r["file_est_tokens"], r["recorded_file_est_tokens"]
            changed = {f: [old.get(f), cur.get(f)] for f in sorted(set(cur) | set(old)) if cur.get(f) != old.get(f)}
            out.append({"route": r["route"], "recorded": rec, "now": now, "growth_pct": round((now - rec) / rec * 100, 2),
                        "files_changed_old_new": changed})
    return out


def compaction() -> list[dict]:
    exp = json.loads((F2 / "expected.json").read_text(encoding="utf-8"))["cases"]
    rows = []
    for name, e in exp.items():
        path = F2 / "cases" / f"{name}.txt"
        raw = path.read_text(encoding="utf-8")
        args = [str(path), "--json", "--max-lines", str(e.get("max_lines", 200))]
        if "json_fields" in e:
            args += ["--json-fields", e["json_fields"]]
        code, text = _capture(compact_output.main, args)
        r = json.loads(text)
        kept = [s for s in e["must_keep"] if s in r["output"]]
        out_bytes = len(r["output"].encode("utf-8"))
        rows.append({"case": name, "format": r["format"], "original_chars": len(raw), "original_bytes": len(raw.encode("utf-8")),
                     "compacted_chars": len(r["output"]), "compacted_bytes": out_bytes,
                     "byte_reduction_pct": round(100 - 100 * out_bytes / max(1, len(raw.encode("utf-8"))), 1),
                     "material_lines_expected": len(e["must_keep"]), "material_lines_preserved": len(kept),
                     "truncated": bool(r.get("truncated")), "warnings": len(r.get("warnings", [])), "exit": code})
    return rows


def packages() -> dict:
    """Build every distribution twice in temp directories: validity and byte-reproducibility."""
    import package
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for dist in ("agent-plugin", "native-plugin", "marketplace", "skills", "bot-kit"):
            res = {}
            digests = []
            for i in (1, 2):
                dest = Path(tmp) / f"{dist}-{i}"
                code, text = _capture(package.main, ["build", dist, "--out", str(dest)])
                res[f"build{i}_exit"] = code
                if code == 0:
                    files = sorted(p for p in dest.rglob("*") if p.is_file())
                    res["files"] = len(files)
                    res["bytes"] = sum(p.stat().st_size for p in files)
                    from evidence import sha256_tree
                    digests.append(sha256_tree(dest))
                    vcode, _ = _capture(package.main, ["validate", str(dest)])
                    res[f"validate{i}_exit"] = vcode
            res["reproducible"] = len(digests) == 2 and digests[0] == digests[1]
            out[dist] = res
    return out


def install_fixture() -> dict:
    """One full install cycle in a temp project: preview, apply, verify, repeat, uninstall."""
    import install
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp) / "projet é with space"
        proj.mkdir()
        (proj / ".agents" / "skills" / "unrelated-skill").mkdir(parents=True)
        (proj / ".agents" / "skills" / "unrelated-skill" / "SKILL.md").write_text("---\nname: unrelated-skill\ndescription: x\n---\n", encoding="utf-8")
        base = ["--scope", "agents-project", "--project", str(proj)]
        steps = [("preview", ["plan", *base]), ("apply", ["install", *base, "--apply"]),
                 ("verify", ["verify", *base]), ("repeat", ["install", *base, "--apply"]),
                 ("uninstall", ["uninstall", *base, "--apply"])]
        for label, argv in steps:
            code, text = _capture(install.main, argv)
            out[label] = code
        out["unrelated_skill_preserved"] = (proj / ".agents" / "skills" / "unrelated-skill" / "SKILL.md").is_file()
        left = [p.name for p in (proj / ".agents" / "skills").iterdir()]
        out["left_after_uninstall"] = sorted(left)
    return out


def engineering_selfcheck() -> list[dict]:
    lock = json.loads((BENCH / "suites" / "lock.json").read_text(encoding="utf-8"))["benchmarks"]
    ids = sorted(b for b in lock if b.startswith("eng-"))
    with tempfile.TemporaryDirectory() as tmp:
        res = integrity.selfcheck_engineering(ids, Path(tmp))
    rows = []
    for tid in ids:
        s, r = res[tid]["start"], res[tid]["reference"]
        rows.append({"task": tid, "start_result": s["result"], "start_ran": s.get("ran", 0),
                     "start_failed": len(s.get("failed_tests", [])), "reference_result": r["result"],
                     "reference_ran": r.get("ran", 0), "expected_starting_failures": len(lock[tid].get("expected_starting_failures", [])),
                     "failures_match_lock": sorted(s.get("failed_tests", [])) == lock[tid].get("expected_starting_failures")})
    return rows


def memory_workflow_verify() -> dict:
    import run as eff
    out = {}
    for name in ("f4_redundancy", "f5_freshness", "f6_workflow"):
        r = getattr(eff, name)()
        out[name] = {"checks": len(r["checks"]), "passed": sum(1 for _, ok in r["checks"] if ok)}
    return out


def scenario_results() -> dict:
    res = scenarios.run_all()
    return {"summary": scenarios.summarize(res), "cases": len(res), "unexpected": [r["name"] for r in res if not r["ok"]],
            "known_gaps": [{"area": r["area"], "case": r["name"], "gap": r["known_gap"]} for r in res if r["known_gap"]]}


def collect(include_slow: bool = True) -> dict:
    rows = context_routes()
    rec = {"schema": "groktitan-local-measurements/1", "note": NOTE,
           "evidence": {"A": "static validation", "B": "deterministic measurement", "C": "synthetic scenarios"},
           "live_model_requests": 0, "monetary_cost_usd": 0,
           "inventory": inventory(), "validators": validators(), "context_routes": rows,
           "context_regressions": context_regressions(rows), "compaction": compaction(),
           "scenarios": scenario_results(), "efficiency_checks": memory_workflow_verify(),
           "benchmark_integrity": {"catalog_errors": integrity.catalog_errors(integrity.load_catalog()),
                                   "lock_errors": integrity.verify_lock(integrity.load_catalog(), json.loads(
                                       integrity.LOCK.read_text(encoding="utf-8")))}}
    if include_slow:
        rec["packages"] = packages()
        rec["install_fixture"] = install_fixture()
        rec["engineering_selfcheck"] = engineering_selfcheck()
    return rec
