#!/usr/bin/env python3
"""Deterministic efficiency benchmarks F1-F6 for Titan Flux, Memory and Workflow.

These are fixture benchmarks of GrokTitan's own tools and loading plans. They
are NOT live-agent evaluations and say nothing about Grok's token usage or
subscription consumption. Sizes are characters, lines and characters/4
estimates. Nothing in the fixtures is executed; commands in them are text.

Usage:
    python3 benchmarks/efficiency/run.py [--json] [--only F2]
Exit code: 0 all checks passed, 1 a check failed.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SKILLS = ROOT / "skills"
for p in (ROOT / "tools", SKILLS / "titan-flux" / "scripts", SKILLS / "titan-memory" / "scripts",
          SKILLS / "titan-workflow" / "scripts", SKILLS / "titan-engineering" / "scripts"):
    sys.path.insert(0, str(p))

import compact_output  # noqa: E402
import context_plan  # noqa: E402
import memory  # noqa: E402
import repo_inventory  # noqa: E402
import titan_registry as tr  # noqa: E402
import workflow  # noqa: E402


def f1_context_loading() -> dict:
    """Eager loading (every file of every selected skill) versus the selective plan."""
    reg = tr.load(tr.DEFAULT_REGISTRY)
    caps = tr.capability_map(reg)
    routes = json.loads((ROOT / "benchmarks" / "context" / "routes.json").read_text(encoding="utf-8"))["routes"]
    rows, checks = [], []
    for spec in routes:
        plan = context_plan.plan(spec, reg, SKILLS)
        selected = plan["capabilities"]["primary"] + plan["capabilities"]["supporting"]
        folders = {tr.HOME_SKILL} | {caps[c]["skill"] for c in selected if caps[c].get("skill")}
        eager = 0
        for folder in folders:
            files = [SKILLS / folder / "SKILL.md", *sorted((SKILLS / folder / "references").glob("*.md"))]
            eager += sum(context_plan.measure(context_plan.skill_text(f))["est_tokens"] for f in files)
        eager += plan["context"]["discovery_L0"]["est_tokens"]
        initial = plan["context"]["initial"]["est_tokens"]
        rows.append({"route": spec["id"], "eager_est_tokens": eager, "planned_initial_est_tokens": initial,
                     "planned_expanded_est_tokens": plan["context"]["expanded"]["est_tokens"],
                     "initial_files": plan["context"]["unique_files_initial"],
                     "duplicates_removed": len(plan["duplicates_removed"])})
        checks.append((f"{spec['id']}: planned initial below eager", initial < eager))
    return {"rows": rows, "checks": checks}


def f2_compaction() -> dict:
    exp = json.loads((HERE / "f2-compaction" / "expected.json").read_text(encoding="utf-8"))["cases"]
    rows, checks = [], []
    for name, e in exp.items():
        path = HERE / "f2-compaction" / "cases" / f"{name}.txt"
        args = [str(path), "--json", "--max-lines", str(e.get("max_lines", 200))]
        if "json_fields" in e:
            args += ["--json-fields", e["json_fields"]]
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = compact_output.main(args)
        r = json.loads(buf.getvalue())
        kept = [s for s in e["must_keep"] if s in r["output"]]
        reduction = 100 - round(100 * r["compacted_chars"] / r["original_chars"])
        rows.append({"case": name, "original_chars": r["original_chars"], "compacted_chars": r["compacted_chars"],
                     "original_lines": r["original_lines"], "compacted_lines": r["compacted_lines"],
                     "char_reduction_pct": reduction, "must_keep": f"{len(kept)}/{len(e['must_keep'])}",
                     "format": r["format"]})
        checks.append((f"{name}: exit 0", code == 0))
        checks.append((f"{name}: every material line kept", len(kept) == len(e["must_keep"])))
        if "tests" in e:
            checks.append((f"{name}: test totals extracted", all(r["tests"].get(k) == v for k, v in e["tests"].items())))
        if "format" in e:
            checks.append((f"{name}: format '{e['format']}'", r["format"] == e["format"]))
        if "min_char_reduction_pct" in e:
            checks.append((f"{name}: reduction >= {e['min_char_reduction_pct']}%", reduction >= e["min_char_reduction_pct"]))
        if "must_warn" in e:
            checks.append((f"{name}: warns '{e['must_warn']}'", any(e["must_warn"] in w for w in r["warnings"])))
        if "status" in e:
            checks.append((f"{name}: status {e['status']}", r["status"] == e["status"]))
        if e.get("expect_full"):
            checks.append((f"{name}: unrecognised output kept in full", r["output"] == path.read_text(encoding="utf-8").rstrip("\n")))
    return {"rows": rows, "checks": checks}


def f3_discovery() -> dict:
    exp = json.loads((HERE / "f3-discovery" / "expected.json").read_text(encoding="utf-8"))
    inv = repo_inventory.inventory(str(HERE / "f3-discovery" / "repo"))
    # The inventory records the absolute root it scanned; measure the output with a fixed placeholder so the
    # result does not depend on where the repository is checked out (M10: this was a reproducibility defect).
    dump = json.dumps({**inv, "root": "<root>"})
    checks = [
        ("manifests found", [m["path"] for m in inv["manifests"]] == exp["manifests"]),
        ("scripts listed as text", inv["scripts"] == exp["scripts"]),
        ("entry point candidate found", all(x in inv["entry_candidates"] for x in exp["entry_candidates_include"])),
        ("test dir found", all(x in inv["test_dirs"] for x in exp["test_dirs_include"])),
        (f"at least {exp['min_test_files']} test files", inv["test_files"] >= exp["min_test_files"]),
        *[(f"skipped {k} >= {v}", inv["skipped"][k] >= v) for k, v in exp["skipped_min"].items()],
        *[(f"never outputs '{s[:12]}...'", s not in dump) for s in exp["never_in_output"]],
    ]
    return {"rows": [{"files_seen": inv["files_seen"], "inventory_chars": len(dump),
                      "fixture_chars_total": sum(p.stat().st_size for p in (HERE / "f3-discovery" / "repo").rglob("*") if p.is_file())}],
            "checks": checks}


def f4_redundancy() -> dict:
    root = HERE / "f4-redundancy" / "project"
    ops = json.loads((HERE / "f4-redundancy" / "operations.json").read_text(encoding="utf-8"))["operations"]
    rows, checks = [], []
    for op in ops:
        decision = "reuse" if op["inputs"] else "rerun"
        for rel, digest in op["inputs"].items():
            target = memory.safe_path(root, rel)
            if target is None or memory.sha256_file(target) != digest:
                decision = "rerun"
        rows.append({"id": op["id"], "operation": op["operation"], "decision": decision})
        checks.append((f"{op['id']}: {op['expected']}", decision == op["expected"]))
    return {"rows": rows, "checks": checks}


def f5_freshness() -> dict:
    data = json.loads((HERE / "f5-freshness" / "memory.json").read_text(encoding="utf-8"))
    exp = json.loads((HERE / "f5-freshness" / "expected.json").read_text(encoding="utf-8"))
    errors, warnings = memory.validate(data)
    flagged = {r["id"] for r in memory.stale_report(data, HERE / "f5-freshness" / "project")}
    handoff = memory.render_handoff(data)
    checks = [("memory file valid", not errors),
              *[(f"{i} flagged", i in flagged) for i in exp["flagged"]],
              *[(f"{i} not flagged", i not in flagged) for i in exp["not_flagged"]],
              ("handoff leaves out superseded O1", "drops the currency column." not in handoff.replace("for EUR only.", "")),
              ("handoff keeps current O2", "for EUR only" in handoff)]
    return {"rows": [{"entries": len(data["entries"]), "flagged": sorted(flagged), "warnings": len(warnings),
                      "handoff_chars": len(handoff)}], "checks": checks}


def f6_workflow() -> dict:
    exp = json.loads((HERE / "f6-workflow" / "expected.json").read_text(encoding="utf-8"))
    contract = json.loads((ROOT / exp["contract"]).read_text(encoding="utf-8"))
    errs, _ = workflow.validate(contract)
    checks = [("contract valid", not errs)]
    rows = []
    for name, e in exp["datasets"].items():
        prof = workflow.profile_csv((HERE / "f6-workflow" / "datasets" / name).read_bytes(), e["key"])
        cols = {c["name"]: c for c in prof["columns"]}
        rows.append({"dataset": name, "rows": prof["rows"], "duplicate_rows": prof["duplicate_rows"],
                     "key_duplicates": prof["key"]["duplicates"], "warnings": len(prof["warnings"])})
        checks += [(f"{name}: rows", prof["rows"] == e["rows"]),
                   (f"{name}: delimiter", prof["delimiter"] == e["delimiter"]),
                   (f"{name}: duplicate rows", prof["duplicate_rows"] == e["duplicate_rows"]),
                   (f"{name}: duplicate keys", prof["key"]["duplicates"] == e["key_duplicates"]),
                   *[(f"{name}: missing {c}", cols[c]["missing"] == n) for c, n in e["missing"].items()],
                   *[(f"{name}: formula-like {c}", cols[c].get("formula_like") == n) for c, n in e["formula_like"].items()],
                   *[(f"{name}: type {c}", cols[c]["type"] == t) for c, t in e["types"].items()],
                   *[(f"{name}: sum {c}", cols[c].get("sum") == v) for c, v in e.get("sums", {}).items()]]
    return {"rows": rows, "checks": checks}


BENCHES = {"F1": f1_context_loading, "F2": f2_compaction, "F3": f3_discovery, "F4": f4_redundancy,
           "F5": f5_freshness, "F6": f6_workflow}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the deterministic efficiency benchmarks.")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--only", choices=sorted(BENCHES))
    args = ap.parse_args(argv)
    out, ok = {}, True
    for key, fn in BENCHES.items():
        if args.only and key != args.only:
            continue
        t0 = time.perf_counter()
        res = fn()
        res["duration_s"] = round(time.perf_counter() - t0, 3)
        res["passed"] = sum(1 for _, good in res["checks"] if good)
        res["failed"] = [n for n, good in res["checks"] if not good]
        res["checks"] = len(res["checks"])
        ok = ok and not res["failed"]
        out[key] = res
    if args.json:
        print(json.dumps({"note": "deterministic fixture results; not live-agent or provider measurements", **out}, indent=2,
                         ensure_ascii=False))
    else:
        for key, res in out.items():
            print(f"{key}: {res['passed']}/{res['checks']} checks passed in {res['duration_s']}s")
            for n in res["failed"]:
                print(f"  FAILED: {n}")
            for row in res["rows"]:
                print("  " + json.dumps(row, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
