"""Render local measurement records and the improvement register as Markdown.

Output contains no timestamps and no machine paths, so the same measurements give the
same bytes. Every number comes from the record passed in; unavailable things are written
NOT MEASURED, never filled in.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys

REGISTER_FIELDS = ("id", "title", "type", "problem", "evidence", "capability", "proposal", "benefit", "complexity",
                   "context_overhead", "security", "verification", "dependencies", "priority", "uncertainty", "status")
REGISTER_TYPES = ("local-defect", "architecture-opportunity", "hypothesis-needs-live-validation")
PRIORITIES = ("P0", "P1", "P2")


def run_tests(pythons: list[str]) -> list[dict]:
    """Run this repository's own test suite with each interpreter (trusted local code)."""
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent.parent
    out = []
    for name in pythons:
        exe = shutil.which(name) if "/" not in name else name
        if not exe:
            out.append({"python": name, "available": False})
            continue
        v = subprocess.run([exe, "-c", "import sys;print('%d.%d.%d' % sys.version_info[:3])"], capture_output=True, text=True)
        proc = subprocess.run([exe, "-m", "unittest", "discover", "-s", "tests"], cwd=root, capture_output=True, text=True,
                              timeout=1800)
        ran = re.search(r"^Ran (\d+) tests?", proc.stderr, re.M)
        out.append({"python": name, "available": True, "version": v.stdout.strip(), "ran": int(ran.group(1)) if ran else 0,
                    "ok": proc.returncode == 0 and "\nOK" in proc.stderr[-200:], "tail": proc.stderr.strip().splitlines()[-1]})
    return out


def problems(rec: dict) -> list[str]:
    """Findings that make a local evaluation fail."""
    out = []
    for k, v in rec["validators"].items():
        if v["exit"] != 0:
            out.append(f"validator {k} exited {v['exit']}")
    if rec["context_regressions"]:
        out.append("context grew beyond tolerance on: " + ", ".join(g["route"] for g in rec["context_regressions"]))
    if rec["scenarios"]["unexpected"]:
        out.append("unexpected scenario outcomes: " + ", ".join(rec["scenarios"]["unexpected"]))
    bi = rec["benchmark_integrity"]
    out += bi["catalog_errors"] + bi["lock_errors"]
    for r in rec["compaction"]:
        if r["material_lines_preserved"] != r["material_lines_expected"]:
            out.append(f"compaction lost material lines in {r['case']}")
    for k, v in rec["efficiency_checks"].items():
        if v["passed"] != v["checks"]:
            out.append(f"{k}: {v['checks'] - v['passed']} checks failed")
    for dist, v in rec.get("packages", {}).items():
        if not v.get("reproducible") or v.get("validate1_exit") != 0:
            out.append(f"package {dist} invalid or not reproducible")
    inst = rec.get("install_fixture")
    if inst and (any(inst[k] != 0 for k in ("preview", "apply", "verify", "repeat", "uninstall")) or not inst["unrelated_skill_preserved"]
                 or inst["left_after_uninstall"] != ["unrelated-skill"]):
        out.append("install fixture cycle failed")
    for row in rec.get("engineering_selfcheck", []):
        if not (row["start_result"] == "failed" and row["reference_result"] == "passed" and row["failures_match_lock"]):
            out.append(f"{row['task']}: fixture/reference self-check failed")
    for t in rec.get("tests", []):
        if t["available"] and not t["ok"]:
            out.append(f"tests failed under {t['python']}")
    return out


def summary(rec: dict) -> str:
    inv = rec["inventory"]
    lines = [f"skills {inv['skill_count']}, registry capabilities {inv['registry_capabilities']}, "
             f"benchmark tasks design {inv['benchmark_tasks']['design']} / engineering {inv['benchmark_tasks']['engineering']}",
             f"scenarios {rec['scenarios']['cases']} cases, {len(rec['scenarios']['unexpected'])} unexpected, "
             f"{len(rec['scenarios']['known_gaps'])} documented validator gaps",
             f"context routes {len(rec['context_routes'])}, regressions {len(rec['context_regressions'])}",
             f"compaction cases {len(rec['compaction'])}"]
    if "packages" in rec:
        lines.append("packages " + ", ".join(f"{k}:{'ok' if v.get('reproducible') else 'NOT OK'}" for k, v in rec["packages"].items()))
    if "engineering_selfcheck" in rec:
        lines.append(f"engineering self-check {sum(1 for r in rec['engineering_selfcheck'] if r['failures_match_lock'])}"
                     f"/{len(rec['engineering_selfcheck'])} as expected")
    for t in rec.get("tests", []):
        lines.append(f"tests {t['python']}: " + (f"{t['ran']} ran, {'OK' if t['ok'] else 'FAILED'}" if t["available"] else "interpreter unavailable"))
    return "\n".join(lines)


def _table(headers: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out + [""]


def render(rec: dict) -> str:
    inv = rec["inventory"]
    L = ["# Local evaluation report", "",
         "Generated by `python3 tools/titan_eval.py run-local --json-out benchmarks/results/local-measurements/local-eval.json "
         "--report-out docs/local-evaluation-report.md --pythons python3.11,python3.12,python3.13`. Regenerate it rather than editing it.", "",
         "**Milestone 07 was completed with zero monetary expenditure and zero live model requests.** Everything below is a "
         "deterministic local measurement (evidence categories A, B) or a synthetic scenario (C). **Live Grok activation (E) and "
         "comparative model performance (F) remain unverified.** Nothing here shows that Grok becomes more capable.", "",
         f"Size units: characters, bytes, words, and `est_tokens` = characters / 4. {rec['note']}", ""]
    L += ["## A. Repository validation", ""]
    v = rec["validators"]
    L += _table(["Check", "Result"], [
        ["`validate_skills.py --strict-spec`", f"exit {v['validate_skills_strict_spec']['exit']}, {v['validate_skills_strict_spec']['skills_ok']} skills OK"],
        ["`titan_registry.py`", f"exit {v['registry']['exit']}"],
        ["`context_audit.py`", f"exit {v['context_audit']['exit']}; " + "; ".join(v["context_audit"]["summary"])],
        ["`compat_matrix.py --check`", f"exit {v['compatibility_matrix']['exit']}"]])
    L += ["Inventory: " + f"{inv['skill_count']} skills; registry {inv['registry_capabilities']} capabilities {inv['registry_status_counts']}; "
          f"{inv['routing_fixture_cases']} routing fixture cases; {inv['test_modules']} test modules; benchmark tasks: "
          f"{inv['benchmark_tasks']['design']} design, {inv['benchmark_tasks']['engineering']} engineering.", ""]
    if "tests" in rec:
        L += ["Test suite (this repository's own tests, run per interpreter):", ""]
        L += _table(["Interpreter", "Version", "Tests run", "Result"],
                    [[t["python"], t.get("version", "-"), t.get("ran", "-"), ("OK" if t["ok"] else "FAILED") if t["available"] else "interpreter not available"]
                     for t in rec["tests"]])
    L += ["## B. Skill structure and size", ""]
    L += _table(["Skill", "SKILL.md chars", "words", "est_tokens", "references", "reference chars", "scripts"],
                [[s["skill"], s["skill_md_chars"], s["skill_md_words"], s["skill_md_est_tokens"], s["references"],
                  s["reference_chars"], s["scripts"]] for s in inv["skills"]])
    if "packages" in rec:
        L += ["## C. Distribution validation", "", "Each distribution was built twice into temporary directories, validated, and compared byte for byte "
              "(SHA-256 over sorted paths and contents). This is local fixture validation, not installation into a real Grok environment.", ""]
        L += _table(["Distribution", "Files", "Bytes", "Validates", "Reproducible"],
                    [[k, v.get("files"), v.get("bytes"), "yes" if v.get("validate1_exit") == 0 else "NO", "yes" if v["reproducible"] else "NO"]
                     for k, v in rec["packages"].items()])
        i = rec["install_fixture"]
        L += ["## D. Installer fixture", "",
              "One cycle in a temporary project whose path contains a space and a non-ASCII letter, next to an unrelated skill: "
              f"preview exit {i['preview']}, apply {i['apply']}, verify {i['verify']}, repeat apply {i['repeat']}, uninstall {i['uninstall']}. "
              f"Unrelated skill preserved: {i['unrelated_skill_preserved']}. Left after uninstall: {i['left_after_uninstall']}. "
              "The full installer matrix (conflicts, rollback, interruption, symlinks, traversal) is in `tests/test_titan_connect.py`.", ""]
    L += ["## E. Context footprint and F. adaptive loading", "",
          "Planned context per representative route (`tools/context_plan.py`). `hypothetical eager` loads every SKILL.md and reference of "
          "every selected skill; it is a reference configuration, **not** measured stock-Grok behaviour. `M04` is the recorded baseline "
          "measured before the M05 optimisation (commit 4867e75); `recorded` is the M05 measurement the regression test enforces.", ""]
    L += _table(["Route", "Profile", "Initial files", "Initial chars", "Initial words", "Initial est_tokens", "Expanded est_tokens",
                 "Hypothetical eager", "M04 baseline", "Recorded", "Advisory target", "Dup. removed"],
                [[r["route"], r["profile"], r["unique_files_initial"], r["initial_chars"], r["initial_words"], r["initial_est_tokens"],
                  r["expanded_est_tokens"], r["hypothetical_eager_est_tokens"], r["m04_baseline_initial_est_tokens"],
                  r["recorded_m05_initial_est_tokens"], r["advisory_target_est_tokens"] or "none", r["duplicates_removed"]]
                 for r in rec["context_routes"]])
    over = [r["route"] for r in rec["context_routes"] if r["advisory_target_est_tokens"] and r["initial_est_tokens"] > r["advisory_target_est_tokens"]]
    L += [f"Routes above their advisory (unenforced) target: {', '.join(over) if over else 'none'}. "
          f"Routes beyond the regression tolerance versus the recorded measurement: "
          f"{', '.join(g['route'] for g in rec['context_regressions']) or 'none'}.",
          "", "Largest contributing files per route:", ""]
    L += _table(["Route", "Largest files (est_tokens)"],
                [[r["route"], "; ".join(f"{x['file']} ({x['est_tokens']})" for x in r["largest"])] for r in rec["context_routes"]])
    L += ["Provider-reported tokens: NOT MEASURED (unavailable). Subscription usage: NOT MEASURED. Real tokenizer counts: NOT MEASURED "
          "(no compatible local tokenizer is shipped).", ""]
    L += ["## G. Diagnostic compaction", "",
          "Titan Flux `compact_output.py` on 9 synthetic inputs. 'Material' lines are the exact strings a maintainer marked as "
          "must-survive in `benchmarks/efficiency/f2-compaction/expected.json` (failures, warnings, exit information). "
          "Reductions are of characters and bytes, **not** provider tokens.", ""]
    L += _table(["Case", "Format", "Original bytes", "Compacted bytes", "Reduction %", "Material kept", "Truncated", "Warnings"],
                [[r["case"], r["format"], r["original_bytes"], r["compacted_bytes"], r["byte_reduction_pct"],
                  f"{r['material_lines_preserved']}/{r['material_lines_expected']}", r["truncated"], r["warnings"]] for r in rec["compaction"]])
    e = rec["efficiency_checks"]
    L += ["## H. Deterministic helper correctness, I. memory, J. workflow", "",
          "Existing fixture benchmarks F4 (redundancy), F5 (memory freshness) and F6 (workflow), re-run: "
          + "; ".join(f"{k} {v['passed']}/{v['checks']} checks" for k, v in e.items()) + ".", ""]
    sc = rec["scenarios"]
    L += ["## K. Synthetic validator scenarios (category C) and L. verification consistency", "",
          f"{sc['cases']} scenarios across the shipped validators; {len(sc['unexpected'])} unexpected outcomes. "
          "A scenario passes when the validator behaves as the maintainer specified; a 'known gap' is a documented case the validator "
          "accepts because detecting it needs more than structural checks.", ""]
    L += _table(["Area", "Scenarios", "As expected", "Rejected as expected", "Documented gaps"],
                [[k, v["cases"], v["ok"], v["rejected_as_expected"], v["known_gaps"]] for k, v in sorted(sc["summary"].items())])
    L += ["Documented validator gaps (these are limits, not defects hidden by the tests):", ""]
    L += [f"- **{g['area']} / {g['case']}**: {g['gap']}" for g in sc["known_gaps"]] + [""]
    if "engineering_selfcheck" in rec:
        L += ["## M. Benchmark fixture integrity", "",
              "Trusted fixtures and maintainer reference solutions were run through the frozen acceptance suites (no candidate code, no model). "
              f"Catalog errors: {len(rec['benchmark_integrity']['catalog_errors'])}; lock errors: {len(rec['benchmark_integrity']['lock_errors'])}. "
              "The lock detects edits to benchmark materials; it is not tamper resistance.", ""]
        L += _table(["Task", "Starting fixture", "Reference solution", "Starting failures match the lock"],
                    [[r["task"], f"{r['start_result']} ({r['start_failed']} of {r['start_ran']} fail)",
                      f"{r['reference_result']} ({r['reference_ran']} of {r['reference_ran']} pass)", "yes" if r["failures_match_lock"] else "NO"]
                     for r in rec["engineering_selfcheck"]])
    L += ["## N. Security limitations", "",
          "Checksums detect accidental change only, not a malicious publisher. The acceptance harness is not a sandbox. Structural validation "
          "does not show that evidence is true. See `docs/benchmark-security.md` and `SECURITY.md`.", "",
          "## O. Runtime compatibility and unmeasured model-level performance", "",
          "- Live host discovery, skill activation, specialist reference access and helper invocation (category E): **NOT RUN** (smoke tests S1-S10 prepared).",
          "- Stock Grok versus GrokTitan comparisons, token or subscription savings, design-quality or task-success differences (category F): **NOT MEASURED**.",
          "- Effect of ECO, BALANCED and APEX on model quality: **NOT MEASURED**.", ""]
    return "\n".join(L)


def register_errors(doc: dict) -> list[str]:
    errs, seen = [], set()
    for e in doc.get("entries", []):
        eid = e.get("id", "?")
        for k in REGISTER_FIELDS:
            if e.get(k) in (None, ""):
                errs.append(f"{eid}: missing '{k}'")
        if eid in seen:
            errs.append(f"{eid}: duplicate id")
        seen.add(eid)
        if e.get("type") not in REGISTER_TYPES:
            errs.append(f"{eid}: type must be one of {REGISTER_TYPES}")
        if e.get("priority") not in PRIORITIES:
            errs.append(f"{eid}: priority must be one of {PRIORITIES}")
        if e.get("type") == "local-defect" and not e.get("evidence_ref"):
            errs.append(f"{eid}: a local defect needs evidence_ref (the test, scenario or measurement that shows it)")
    return errs


def render_register(doc: dict) -> str:
    L = ["# Improvement register", "", doc["_note"], ""]
    for t in REGISTER_TYPES:
        items = [e for e in doc["entries"] if e["type"] == t]
        L += [f"## {t.replace('-', ' ').capitalize()} ({len(items)})", ""]
        for e in sorted(items, key=lambda x: (x["priority"], x["id"])):
            L += [f"### {e['id']} {e['title']} ({e['priority']}, {e['status']})", "",
                  f"- **Problem or need:** {e['problem']}", f"- **Evidence:** {e['evidence']}"
                  + (f" (`{e['evidence_ref']}`)" if e.get("evidence_ref") else ""),
                  f"- **Capability:** {e['capability']}", f"- **Proposal:** {e['proposal']}",
                  f"- **Expected benefit:** {e['benefit']}", f"- **Complexity:** {e['complexity']}",
                  f"- **Context overhead:** {e['context_overhead']}", f"- **Security:** {e['security']}",
                  f"- **Verification:** {e['verification']}", f"- **Dependencies:** {e['dependencies']}",
                  f"- **Remaining uncertainty:** {e['uncertainty']}", ""]
    return "\n".join(L)
