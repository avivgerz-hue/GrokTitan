"""Deterministic comparison, statistics and Markdown reports for result records.

Never invents numbers: a missing measurement stays missing, a zero denominator gives no
percentage, and records are only compared when benchmark, version, fixture and model agree.
Reports contain no timestamps, so identical inputs give byte-identical output.
"""
from __future__ import annotations

import statistics

from evidence import CATEGORIES, LIVE, is_number, validate_manifest, validate_result

SMALL_SAMPLE = 5


def pct_change(base, new):
    """Percentage change from base to new, or None when it is not defined."""
    if not (is_number(base) and is_number(new)) or base == 0:
        return None
    return round((new - base) / abs(base) * 100, 2)


def describe(values: list, *, total_runs: int | None = None, failed_runs: int = 0) -> dict:
    """Descriptive statistics over the numeric values; missing values are counted, never filled."""
    nums = [v for v in values if is_number(v)]
    n = len(nums)
    out = {"n": n, "missing": len(values) - n, "failed_runs": failed_runs,
           "total_runs": total_runs if total_runs is not None else len(values)}
    if n:
        out.update(min=min(nums), max=max(nums), median=statistics.median(nums),
                   mean=round(statistics.fmean(nums), 6))
        if n >= 2:
            out["stdev"] = round(statistics.stdev(nums), 6)
    out["note"] = ("preliminary: fewer than %d observations; no confidence statement is made" % SMALL_SAMPLE
                   if n < SMALL_SAMPLE else "descriptive only; no significance test is run")
    return out


def pair_problems(ma: dict, mb: dict, ra: dict, rb: dict) -> list[str]:
    """Reasons two experiments are not comparable (empty list = comparable)."""
    probs = []
    for label, m, r in (("A", ma, ra), ("B", mb, rb)):
        for e in validate_manifest(m):
            probs.append(f"manifest {label}: {e}")
        for e in validate_result(r):
            probs.append(f"result {label}: {e}")
        if r.get("experiment_id") != m.get("experiment_id"):
            probs.append(f"result {label} experiment_id does not match its manifest")
    for k, text in (("benchmark_id", "benchmark"), ("benchmark_version", "benchmark version"),
                    ("fixture_sha256", "starting fixture checksum"), ("prompt_sha256", "prompt checksum"),
                    ("acceptance_version", "acceptance suite version"), ("rubric_version", "rubric version")):
        if ma.get(k) != mb.get(k):
            probs.append(f"different {text}: {ma.get(k)!r} vs {mb.get(k)!r}")
    if ma.get("arm") == mb.get("arm"):
        probs.append("both records are the same arm")
    for k in ("model", "host_surface", "runtime_version"):
        a, b = ma.get(k), mb.get(k)
        if a in (None, "unknown") or b in (None, "unknown"):
            probs.append(f"{k} unknown for at least one arm: not a controlled comparison")
        elif a != b:
            probs.append(f"different {k}: {a!r} vs {b!r}")
    if ma.get("evidence_category") != mb.get("evidence_category") or ma.get("synthetic") != mb.get("synthetic"):
        probs.append("records mix evidence categories or synthetic and non-synthetic evidence")
    return probs


def compare(ma: dict, mb: dict, ra: dict, rb: dict) -> dict:
    """Compare arm A (baseline) with arm B. Differences are B minus A."""
    problems = pair_problems(ma, mb, ra, rb)
    # Missing model/host/runtime makes the pair "not controlled" but numbers can still be listed.
    blocking = [p for p in problems if not p.endswith("not a controlled comparison")]
    names = sorted(set(ra.get("measurements") or {}) | set(rb.get("measurements") or {}))
    rows = []
    for n in names:
        a, b = (ra.get("measurements") or {}).get(n), (rb.get("measurements") or {}).get(n)
        if blocking:
            rows.append({"name": n, "a": a, "b": b, "difference": None, "percent": None,
                         "note": "not computed: records are not comparable"})
            continue
        if not (is_number(a) and is_number(b)):
            rows.append({"name": n, "a": a, "b": b, "difference": None, "percent": None,
                         "note": "unavailable in at least one arm"})
            continue
        pc = pct_change(a, b)
        rows.append({"name": n, "a": a, "b": b, "difference": round(b - a, 6), "percent": pc,
                     "note": "" if pc is not None else "percentage undefined: baseline is zero"})
    return {"comparable": not blocking, "controlled": not problems, "problems": problems, "rows": rows,
            "status": {"a": ra.get("status"), "b": rb.get("status")},
            "acceptance": {"a": ra.get("acceptance"), "b": rb.get("acceptance")}}


def _fmt(v) -> str:
    return "unavailable" if v is None else (f"{v:g}" if isinstance(v, float) else str(v))


def report(ma: dict, mb: dict, ra: dict, rb: dict) -> str:
    """Reproducible Markdown comparison report that carries its limitations."""
    c = compare(ma, mb, ra, rb)
    cat = ra.get("evidence_category")
    lines = [f"# Comparison: {ma.get('benchmark_id')} v{ma.get('benchmark_version')}", ""]
    if ra.get("synthetic") or rb.get("synthetic"):
        lines += ["> **SYNTHETIC DEMONSTRATION.** These records are invented to test the analysis tool. "
                  "They are not Grok results and say nothing about model performance.", ""]
    lines += [f"- Evidence category: {cat} ({CATEGORIES.get(cat, 'invalid')})",
              f"- Arm A (baseline): `{ma.get('arm')}`, model {_fmt(ma.get('model'))}, status `{ra.get('status')}`",
              f"- Arm B: `{mb.get('arm')}`, model {_fmt(mb.get('model'))}, status `{rb.get('status')}`",
              f"- Comparable: {'yes' if c['comparable'] else 'NO'}; controlled: {'yes' if c['controlled'] else 'NO'}", ""]
    if c["problems"]:
        lines += ["## Problems", *[f"- {p}" for p in c["problems"]], ""]
    lines += ["## Acceptance"]
    for k in ("a", "b"):
        a = c["acceptance"][k]
        lines.append(f"- Arm {k.upper()}: " + (f"ran {_fmt(a.get('ran'))}, passed {_fmt(a.get('passed'))}, "
                                              f"failed {_fmt(a.get('failed'))}" if a else "not recorded"))
    lines += ["", "## Measurements (difference = B minus A)", "",
              "| Measurement | A | B | Difference | Percent | Note |", "|---|---|---|---|---|---|"]
    for r in c["rows"]:
        lines.append(f"| {r['name']} | {_fmt(r['a'])} | {_fmt(r['b'])} | {_fmt(r['difference'])} | "
                     f"{_fmt(r['percent'])} | {r['note']} |")
    if not c["rows"]:
        lines.append("| (none recorded) | | | | | |")
    limits = sorted(set((ma.get("limitations") or []) + (mb.get("limitations") or []) +
                        (ra.get("limitations") or []) + (rb.get("limitations") or [])))
    lines += ["", "## Limitations", *([f"- {x}" for x in limits] or ["- none recorded"]),
              "- A single comparison is preliminary evidence. No significance test or composite score is computed.",
              "- Structural validation does not show that the supplied records are truthful.", ""]
    if cat in LIVE:
        lines.insert(2, "> Imported live evidence: supplied by the evaluator, not independently observed by GrokTitan.")
    return "\n".join(lines)
