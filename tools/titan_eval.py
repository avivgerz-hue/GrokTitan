#!/usr/bin/env python3
"""GrokTitan evaluation: one offline command for local measurements, records and reports.

Usage: python3 tools/titan_eval.py COMMAND [options]

  run-local     deterministic local measurements (--json-out, --report-out, --fast, --with-tests)
  integrity     check benchmark catalog and lock (--write to refresh the lock, --selfcheck to run
                trusted fixtures and reference solutions through the frozen suites)
  scenarios     run the synthetic validator scenarios (evidence category C)
  context       compare planned context with the recorded measurement (--strict fails on growth)
  compaction    measure Titan Flux compaction on the synthetic fixtures
  manifest F    validate an experiment manifest
  result F      validate a result record
  import DIR    validate (and with --apply, copy) a manually supplied live result
  compare MA RA MB RB    compare two experiments (manifest and result for each arm)
  stats --metric NAME RESULT...   descriptive statistics for one measurement
  claims        validate the claims registry (--public-text FILE flags unverified claims)
  ablation SPECIALIST   list the skill sets for a future ablation study (nothing is run)
  blind LABEL... --seed S   neutral artifact ids for blinded human review
  reviews FILE...   aggregate reviewer records (per artifact and dimension, no composite score)
  register      validate the improvement register (--write refreshes docs/improvement-register.md)

Everything runs offline in the standard library. Nothing here calls a model, reads credentials
or uses the network. Exit codes: 0 ok, 1 findings or invalid input, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "benchmarks" / "harness"
sys.path.insert(0, str(HARNESS))
sys.path.insert(0, str(ROOT / "benchmarks"))

import ablation  # noqa: E402
import analysis  # noqa: E402
import claims  # noqa: E402
import evidence  # noqa: E402
import human_eval  # noqa: E402
import importer  # noqa: E402
import integrity  # noqa: E402
import local_eval  # noqa: E402
import reporting  # noqa: E402
import routing_scenarios  # noqa: E402
import scenarios  # noqa: E402

RESULTS = ROOT / "benchmarks" / "results"
CLAIMS = ROOT / "docs" / "claims-registry.json"
REGISTER_JSON = ROOT / "docs" / "improvement-register.json"
REGISTER_MD = ROOT / "docs" / "improvement-register.md"


def load_json(path: str):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")


def emit(obj, as_json: bool, text: str) -> None:
    print(json.dumps(obj, indent=1, sort_keys=True) if as_json else text)


def cmd_run_local(a) -> int:
    rec = local_eval.collect(include_slow=not a.fast)
    if a.with_tests or a.pythons:
        rec["tests"] = reporting.run_tests(a.pythons.split(",") if a.pythons else [sys.executable])
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if a.report_out:
        Path(a.report_out).write_text(reporting.render(rec), encoding="utf-8")
    print(reporting.summary(rec))
    problems = reporting.problems(rec)
    for p in problems:
        print(f"PROBLEM: {p}")
    return 1 if problems else 0


def cmd_integrity(a) -> int:
    catalog = integrity.load_catalog()
    errs = integrity.catalog_errors(catalog)
    if a.write:
        if errs:
            print("\n".join(errs))
            return 1
        import importlib.util
        spec = importlib.util.spec_from_file_location("eng_expect", ROOT / "tests" / "test_engineering_benchmarks.py")
        sys.path.insert(0, str(ROOT))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        lock = integrity.build_lock(catalog, expected_failures=mod.EXPECTED_INITIAL_FAILURES)
        integrity.LOCK.write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"wrote {integrity.LOCK.relative_to(ROOT)} ({len(lock['benchmarks'])} benchmarks). Review the diff: "
              "a changed benchmark needs a new version and a note in the commit.")
        return 0
    errs += integrity.verify_lock(catalog, json.loads(integrity.LOCK.read_text(encoding="utf-8")))
    if a.selfcheck:
        for row in local_eval.engineering_selfcheck():
            ok = row["start_result"] == "failed" and row["reference_result"] == "passed" and row["failures_match_lock"]
            print(f"{'ok  ' if ok else 'FAIL'} {row['task']}: start fails {row['start_failed']}/{row['start_ran']}, "
                  f"reference {row['reference_result']} {row['reference_ran']}/{row['reference_ran']}")
            if not ok:
                errs.append(f"{row['task']}: selfcheck failed")
    print("\n".join(errs) if errs else f"benchmark integrity OK ({len(catalog['benchmarks'])} benchmarks)")
    return 1 if errs else 0


def cmd_scenarios(a) -> int:
    res = scenarios.run_all()
    bad = [r for r in res if not r["ok"]]
    for r in bad:
        print(f"FAIL {r['area']}/{r['name']}: {'; '.join(r['problems'])}")
    summary = scenarios.summarize(res)
    emit({"summary": summary, "unexpected": [r["name"] for r in bad]}, a.json,
         "\n".join(f"{k}: {v['ok']}/{v['cases']} as expected ({v['known_gaps']} documented gaps)" for k, v in sorted(summary.items())))
    return 1 if bad else 0


def cmd_routing(a) -> int:
    res = routing_scenarios.run()
    for r in res:
        print(f"{'ok  ' if r['ok'] else 'FAIL'} {r['id']}: initial ~{r['initial']}, first phase ~{r['first_phase']} est. tokens "
              f"{'; '.join(r['problems'])}")
    print("Synthetic routing checks on structured metadata; not host or model behaviour.")
    return 0 if all(r["ok"] for r in res) else 1


def cmd_context(a) -> int:
    rows = local_eval.context_routes()
    reg = local_eval.context_regressions(rows)
    for r in rows:
        eager = r["hypothetical_eager_est_tokens"]
        print(f"{r['route']:<22} planned {r['initial_est_tokens']:>6}  recorded {r['recorded_m05_initial_est_tokens']:>6}  "
              f"M04 {r['m04_baseline_initial_est_tokens']:>6}  M08 {r['m08_baseline_initial_est_tokens']:>6}  "
              f"first-phase {r['first_phase_est_tokens']:>6}  hypothetical-eager {eager:>6}  (est. tokens, not provider usage)")
    for g in reg:
        print(f"GROWTH {g['route']}: {g['recorded']} -> {g['now']} (+{g['growth_pct']}%); files: {g['files_changed_old_new']}")
    print("Justify any growth in the commit and regenerate benchmarks/context/after-m05.json." if reg else "no route grew beyond tolerance")
    return 1 if (reg and a.strict) else 0


def cmd_compaction(a) -> int:
    rows = local_eval.compaction()
    for r in rows:
        print(f"{r['case']:<26} {r['original_bytes']:>7} -> {r['compacted_bytes']:>6} bytes ({r['byte_reduction_pct']:>5}%)  "
              f"material {r['material_lines_preserved']}/{r['material_lines_expected']}  truncated={r['truncated']}")
    lost = [r["case"] for r in rows if r["material_lines_preserved"] != r["material_lines_expected"]]
    print(("MATERIAL LINES LOST in: " + ", ".join(lost)) if lost else "all expected material lines preserved")
    return 1 if lost else 0


def _validate(path: str, fn, label: str) -> int:
    errs = fn(load_json(path))
    print("\n".join(f"error: {e}" for e in errs) if errs else f"{label} valid (structure only; truthfulness is not checked)")
    return 1 if errs else 0


def cmd_import(a) -> int:
    res = importer.import_result(Path(a.dir), RESULTS, apply=a.apply)
    for e in res["errors"]:
        print(f"error: {e}")
    if res["ok"]:
        print(("imported to " + res["destination"]) if res["applied"] else "valid; preview only (add --apply to copy)")
        print(res["label"])
    return 0 if res["ok"] else 1


def cmd_compare(a) -> int:
    ma, ra, mb, rb = (load_json(x) for x in (a.manifest_a, a.result_a, a.manifest_b, a.result_b))
    text = analysis.report(ma, mb, ra, rb)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    print(text)
    return 0 if analysis.compare(ma, mb, ra, rb)["comparable"] else 1


def cmd_stats(a) -> int:
    values, failed = [], 0
    for f in a.results:
        r = load_json(f)
        errs = evidence.validate_result(r)
        if errs:
            print(f"error: {f}: {errs[0]}")
            return 1
        values.append((r.get("measurements") or {}).get(a.metric))
        failed += r.get("status") in ("failed", "blocked")
    print(json.dumps(analysis.describe(values, total_runs=len(values), failed_runs=failed), indent=1, sort_keys=True))
    return 0


def cmd_claims(a) -> int:
    doc = claims.load(CLAIMS)
    errs = claims.errors(doc, ROOT)
    if a.public_text:
        errs += claims.public_text_problems(Path(a.public_text).read_text(encoding="utf-8"), doc)
    print("\n".join(errs) if errs else f"claims registry OK ({len(doc['claims'])} claims)")
    return 1 if errs else 0


def cmd_register(a) -> int:
    doc = json.loads(REGISTER_JSON.read_text(encoding="utf-8"))
    errs = reporting.register_errors(doc)
    if errs:
        print("\n".join(errs))
        return 1
    text = reporting.render_register(doc)
    if a.write:
        REGISTER_MD.write_text(text, encoding="utf-8")
        print(f"wrote {REGISTER_MD.relative_to(ROOT)}")
        return 0
    if not REGISTER_MD.is_file() or REGISTER_MD.read_text(encoding="utf-8") != text:
        print("docs/improvement-register.md is out of date: run `titan_eval.py register --write`")
        return 1
    print(f"improvement register OK ({len(doc['entries'])} entries)")
    return 0


def cmd_ablation(a) -> int:
    try:
        cfgs = ablation.configurations(a.specialist)
    except ValueError as exc:
        print(f"error: {exc}")
        return 2
    print(json.dumps(cfgs, indent=1))
    return 1 if any(c["reference_errors"] or c["missing"] for c in cfgs) else 0


def cmd_blind(a) -> int:
    print(json.dumps(human_eval.blind_assign(a.labels, a.seed), indent=1, sort_keys=True))
    return 0


def cmd_reviews(a) -> int:
    recs = [load_json(f) for f in a.files]
    for f, r in zip(a.files, recs):
        errs = human_eval.check_review(r)
        if errs:
            print(f"error: {f}: {errs[0]}")
            return 1
    print(json.dumps(human_eval.aggregate(recs), indent=1, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="\n".join(__doc__.splitlines()[2:]))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run-local"); p.set_defaults(fn=cmd_run_local)
    p.add_argument("--json-out"); p.add_argument("--report-out"); p.add_argument("--fast", action="store_true")
    p.add_argument("--with-tests", action="store_true"); p.add_argument("--pythons", help="comma list, e.g. python3.11,python3.12")
    p = sub.add_parser("integrity"); p.set_defaults(fn=cmd_integrity)
    p.add_argument("--write", action="store_true"); p.add_argument("--selfcheck", action="store_true")
    p = sub.add_parser("scenarios"); p.set_defaults(fn=cmd_scenarios); p.add_argument("--json", action="store_true")
    p = sub.add_parser("routing"); p.set_defaults(fn=cmd_routing)
    p = sub.add_parser("context"); p.set_defaults(fn=cmd_context); p.add_argument("--strict", action="store_true")
    p = sub.add_parser("compaction"); p.set_defaults(fn=cmd_compaction)
    p = sub.add_parser("manifest"); p.set_defaults(fn=lambda a: _validate(a.file, evidence.validate_manifest, "manifest")); p.add_argument("file")
    p = sub.add_parser("result"); p.set_defaults(fn=lambda a: _validate(a.file, evidence.validate_result, "result")); p.add_argument("file")
    p = sub.add_parser("import"); p.set_defaults(fn=cmd_import); p.add_argument("dir"); p.add_argument("--apply", action="store_true")
    p = sub.add_parser("compare"); p.set_defaults(fn=cmd_compare)
    for n in ("manifest_a", "result_a", "manifest_b", "result_b"):
        p.add_argument(n)
    p.add_argument("--out")
    p = sub.add_parser("stats"); p.set_defaults(fn=cmd_stats); p.add_argument("--metric", required=True); p.add_argument("results", nargs="+")
    p = sub.add_parser("claims"); p.set_defaults(fn=cmd_claims); p.add_argument("--public-text")
    p = sub.add_parser("ablation"); p.set_defaults(fn=cmd_ablation); p.add_argument("specialist")
    p = sub.add_parser("blind"); p.set_defaults(fn=cmd_blind); p.add_argument("labels", nargs="+"); p.add_argument("--seed", required=True)
    p = sub.add_parser("reviews"); p.set_defaults(fn=cmd_reviews); p.add_argument("files", nargs="+")
    p = sub.add_parser("register"); p.set_defaults(fn=cmd_register); p.add_argument("--write", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    try:
        return args.fn(args)
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
