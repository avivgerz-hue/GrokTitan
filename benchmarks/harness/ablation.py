"""Deterministic configuration generator for future ablation studies (nothing is executed).

An ablation arm is a set of skill folders to install in a fresh environment. Generating the
sets is deterministic and checkable; running them needs authorised live access and is out of
scope for Milestone 07. Component-level switches (for example "design refinement off") would
need a modified copy of a skill: record such a copy as arm `titan-variant` with its checksum.
No configuration here removes the host's own safety, permission or approval rules, which
apply whatever is installed.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import connect_lib  # noqa: E402

CORE = "groktitan"
SPECIALIST_FOR = {"design": "titan-design", "engineering": "titan-engineering", "research": "titan-research",
                  "product": "titan-product", "workflow": "titan-workflow", "memory": "titan-memory",
                  "flux": "titan-flux", "verify": "titan-verify"}


def configurations(specialist: str, skills_root: Path = ROOT / "skills") -> list[dict]:
    if specialist not in SPECIALIST_FOR:
        raise ValueError(f"specialist must be one of {sorted(SPECIALIST_FOR)}")
    available = connect_lib.discover_skill_names(skills_root)
    spec = SPECIALIST_FOR[specialist]
    wanted = {"stock": [], "titan-core-only": [CORE], "titan-specialist-only": [spec],
              "titan-core-specialist": [CORE, spec], "titan": available}
    out = []
    cfg = connect_lib.load_config()
    for arm, names in wanted.items():
        missing = [n for n in names if n not in available]
        files = {n: connect_lib.collect_skill_files(skills_root / n, cfg) for n in names if n in available}
        errors, notes = connect_lib.check_sibling_references(files) if files else ([], [])
        entry = {"arm": arm, "skills": sorted(names), "excluded": sorted(set(available) - set(names)), "missing": missing,
                 "reference_errors": errors, "optional_helpers_unavailable": notes,
                 "notes": ["Fresh environment per arm; no GrokTitan files may be discoverable in the stock arm."
                           if arm == "stock" else "Host safety, permission and approval rules still apply."]}
        if arm == "titan-specialist-only":
            entry["notes"].append("Core's routing and its host-precedence statement are absent: this arm tests the specialist's value, not safety.")
        out.append(entry)
    return out
