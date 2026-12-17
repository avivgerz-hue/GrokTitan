"""Cross-capability routing scenarios (synthetic, deterministic).

Runs tools/route.py and tools/context_plan.py on structured task metadata and checks stated expectations:
profile, strategy, included and excluded capabilities, planning artifact, planned context. They test the
router and planner. They do not show how a host or model behaves.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
ROOT = BENCH.parent
SPEC = BENCH / "suites" / "routing" / "cross-capability.json"
sys.path.insert(0, str(ROOT / "tools"))

import context_plan  # noqa: E402
import titan_registry as tr  # noqa: E402


def run(path: Path = SPEC) -> list[dict]:
    reg = tr.load(tr.DEFAULT_REGISTRY)
    out = []
    for s in json.loads(path.read_text(encoding="utf-8"))["scenarios"]:
        plan = context_plan.plan({"id": s["id"], "task": s["task"], "modes": s.get("modes", {})}, reg, ROOT / "skills")
        import route
        r = route.route(s["task"], reg)
        e, problems = s["expect"], []
        caps = r["capabilities"]["primary"] + r["capabilities"]["supporting"]
        if "profile" in e and r["profile"] != e["profile"]:
            problems.append(f"profile {r['profile']} != {e['profile']}")
        if "strategy" in e and r["strategy"]["primary"] != e["strategy"]:
            problems.append(f"strategy {r['strategy']['primary']} != {e['strategy']}")
        if "planning_artifact" in e and r["strategy"]["planning_artifact"] != e["planning_artifact"]:
            problems.append(f"planning_artifact {r['strategy']['planning_artifact']} != {e['planning_artifact']}")
        if "independent_verification" in e and r["strategy"]["independent_verification"] != e["independent_verification"]:
            problems.append("independent_verification differs")
        for c in e.get("include", []):
            if c not in caps:
                problems.append(f"missing capability {c}")
        for c in e.get("exclude", []):
            if c in caps:
                problems.append(f"unneeded capability {c}")
        if "also_includes" in e and e["also_includes"] not in r["strategy"]["also"]:
            problems.append(f"strategy also should include {e['also_includes']}")
        ctx = plan["context"]["initial"]["est_tokens"]
        ph = plan["attribution"]["phases"]
        if "max_initial" in e and ctx > e["max_initial"]:
            problems.append(f"initial {ctx} > {e['max_initial']}")
        if "first_phase" in e and ph["first_phase"] != e["first_phase"]:
            problems.append(f"first phase {ph['first_phase']} != {e['first_phase']}")
        if e.get("first_phase_below_initial") and not ph["first_phase_initial_est_tokens"] < ctx:
            problems.append("first phase is not smaller than the all-required footprint")
        if "max_phases" in e and len([p for p in ph["phases"] if p["required"]]) > e["max_phases"]:
            problems.append("more phases than expected")
        out.append({"id": s["id"], "ok": not problems, "problems": problems, "initial": ctx,
                    "first_phase": ph["first_phase_initial_est_tokens"], "capabilities": caps})
    return out
