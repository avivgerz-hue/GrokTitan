#!/usr/bin/env python3
"""Titan Flux context planner: the planned, estimated context of a route.

Turns a route (tools/route.py) plus the specialist modes the host picked into a
deterministic loading plan: which files to read now and why, which to keep
on demand, which capabilities are unavailable, and what the plan costs.

Everything here is PLANNED and ESTIMATED. Sizes count characters, words and
estimated tokens (characters / 4). They are not tokenizer counts and not
provider usage, and a plan does not prove that a host loaded these files.

Context levels (docs/titan-flux.md):
  L0 discovery   name + description of every installed skill (host skill list)
  L1 essentials  Core SKILL.md body
  L2 specialist  entry points and references the route loads for the profile
  L3 on demand   references kept for a concrete decision (expanded estimate)
  L4 tools       scripts that are run, not read (not counted)

Input: one spec or a list. A spec is a route task (see tools/route.py) with two
optional planner fields, or {"id": ..., "task": {...}, "modes": ..., "facets": ...}:
  modes   {capability id: mode name from that skill's data/reference-index.json}
  facets  {capability id: [facet names]}

Usage:
    python3 tools/context_plan.py spec.json [--root DIR] [--budget N] [--json]
Exit code: 0 ok (advisory warnings allowed), 1 invalid spec, 2 unreadable input.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import route as router  # noqa: E402
import titan_registry as tr  # noqa: E402
from validate_skills import FrontmatterError, parse_frontmatter  # noqa: E402

LEVEL = {p: i for i, p in enumerate(tr.PROFILES)}
NOTE = "planned context; est_tokens = characters/4, an estimate, not a tokenizer count or provider usage"


class SpecError(ValueError):
    """Raised for an invalid planner spec."""


def measure(text: str) -> dict:
    return {"chars": len(text), "bytes": len(text.encode("utf-8")), "words": len(text.split()),
            "est_tokens": round(len(text) / 4)}


def _sum(items: list[dict]) -> dict:
    return {k: sum(i[k] for i in items) for k in ("chars", "bytes", "words", "est_tokens")}


def skill_text(path: Path) -> str:
    """A SKILL.md body without frontmatter (frontmatter is counted at L0); other files whole."""
    text = path.read_text(encoding="utf-8")
    if path.name == "SKILL.md":
        try:
            return parse_frontmatter(text)[1]
        except FrontmatterError:
            return text
    return text


def discovery(skills_dir: Path) -> tuple[dict, list[str]]:
    """L0: name + description of every installed skill folder."""
    names, texts = [], []
    for entry in sorted(skills_dir.glob("*/SKILL.md")):
        try:
            meta, _ = parse_frontmatter(entry.read_text(encoding="utf-8"))
        except FrontmatterError:
            continue
        names.append(entry.parent.name)
        texts.append(f"{meta.get('name', '')}: {meta.get('description', '')}")
    return measure("\n".join(texts)), names


def resolve(shown: str, skills_dir: Path) -> tuple[str, Path]:
    """Map a route path ('references/x.md' or 'titan-x/path') to (skill, file)."""
    head, _, rest = shown.partition("/")
    if rest and head != "references" and (skills_dir / head / "SKILL.md").is_file():
        return head, skills_dir / head / rest
    return tr.HOME_SKILL, skills_dir / tr.HOME_SKILL / shown


def read_index(skill_path: Path) -> dict | None:
    path = skill_path / "data" / "reference-index.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def split_spec(spec: dict) -> tuple[str | None, dict, dict, dict]:
    if not isinstance(spec, dict):
        raise SpecError("spec must be a JSON object")
    if "task" in spec:
        unknown = set(spec) - {"id", "label", "task", "modes", "facets", "advisory_budget"}
        if unknown:
            raise SpecError(f"unknown spec fields: {sorted(unknown)}")
        task = dict(spec["task"])
        modes, facets = spec.get("modes", {}), spec.get("facets", {})
    else:
        task = {k: v for k, v in spec.items() if k not in ("modes", "facets")}
        modes, facets = spec.get("modes", {}), spec.get("facets", {})
    if not isinstance(modes, dict) or not all(isinstance(v, str) for v in modes.values()):
        raise SpecError("modes must map capability id -> mode name")
    if not isinstance(facets, dict) or not all(
            isinstance(v, list) and all(isinstance(x, str) for x in v) for v in facets.values()):
        raise SpecError("facets must map capability id -> list of facet names")
    return spec.get("id") or task.get("id"), task, modes, facets


class Plan:
    """Ordered, de-duplicated file list with a reason per file."""

    def __init__(self, skills_dir: Path) -> None:
        self.root = skills_dir.resolve()
        self.files: dict[str, dict] = {}
        self.duplicates: list[dict] = []

    def add(self, path: Path, reason: str, tier: str) -> None:
        real = path.resolve()
        try:
            key = real.relative_to(self.root).as_posix()
        except ValueError as exc:
            raise SpecError(f"reference escapes the skills folder: {path}") from exc
        if not real.is_file():
            raise SpecError(f"broken reference: {key}")
        if key in self.files:
            self.duplicates.append({"file": key, "reason": reason})
            if tier == "initial" and self.files[key]["tier"] != "initial":
                self.files[key]["tier"] = "initial"
            return
        self.files[key] = {"file": key, "tier": tier, "reason": reason, **measure(skill_text(real))}

    def tier(self, name: str) -> list[dict]:
        return [f for f in self.files.values() if f["tier"] == name]


def plan(spec: dict, reg: dict, skills_dir: Path, budget: int | None = None) -> dict:
    spec_id, task, modes, facets = split_spec(spec)
    try:
        r = router.route(task, reg)
    except router.TaskError as exc:
        raise SpecError(str(exc)) from exc
    caps = tr.capability_map(reg)
    profile = r["profile"]
    p = Plan(skills_dir)
    notes: list[str] = []

    p.add(skills_dir / tr.HOME_SKILL / "SKILL.md", "Core entry point (always loaded on activation)", "initial")
    for shown in r["load"]:
        skill, path = resolve(shown, skills_dir)
        what = "entry point" if path.name == "SKILL.md" else "reference"
        p.add(path, f"route loads this {what} at {profile}", "initial")
    for shown in r["on_demand"]:
        skill, path = resolve(shown, skills_dir)
        p.add(path, "route offers this on demand", "on_demand")

    loaded_skills = {resolve(s, skills_dir)[0] for s in r["load"] if s.endswith("SKILL.md")}
    unknown_modes = set(modes) - set(caps)
    if unknown_modes:
        raise SpecError(f"modes: unknown capabilities {sorted(unknown_modes)}")
    for cid in sorted(set(modes) | set(facets)):
        if cid not in caps:
            raise SpecError(f"facets: unknown capability '{cid}'")
        skill = caps[cid].get("skill")
        if not skill or skill not in loaded_skills:
            if cid in modes:
                notes.append(f"{cid}: mode '{modes[cid]}' ignored; its entry point is not loaded up front at {profile}")
            continue
        index = read_index(skills_dir / skill)
        if index is None:
            raise SpecError(f"{cid}: skill {skill} has no data/reference-index.json")
        if cid in modes:
            mode = index["modes"].get(modes[cid])
            if mode is None:
                raise SpecError(f"{cid}: unknown mode '{modes[cid]}' (have {sorted(index['modes'])})")
            for ref in mode.get("core", []):
                p.add(skills_dir / skill / ref, f"{skill} mode {modes[cid]}: core", "initial")
            for ref in mode.get("deep", mode.get("apex", [])):
                # 'apex' is the pre-M05 key (loaded up front at APEX), kept so older trees can be measured.
                tier = "initial" if profile == "apex" and "deep" not in mode else "on_demand"
                p.add(skills_dir / skill / ref, f"{skill} mode {modes[cid]}: deep", tier)
        for fname in facets.get(cid, []):
            facet = index.get("facets", {}).get(fname)
            if facet is None:
                raise SpecError(f"{cid}: unknown facet '{fname}'")
            tier = "on_demand" if profile == "eco" else "initial"
            for ref in facet.get("add", []):
                p.add(skills_dir / skill / ref, f"{skill} facet {fname}", tier)
    for cid in [c for c in r["capabilities"]["primary"] + r["capabilities"]["supporting"]]:
        skill = caps[cid].get("skill")
        if skill in loaded_skills and cid not in modes and read_index(skills_dir / skill):
            notes.append(f"{cid}: no mode given; only its entry point is counted")

    disc, installed = discovery(skills_dir)
    initial = p.tier("initial")
    deferred = p.tier("on_demand")
    activation = _sum(initial)
    total_initial = {k: disc[k] + activation[k] for k in activation}
    expanded = {k: total_initial[k] + _sum(deferred)[k] for k in activation}
    by_skill = {c.get("skill"): cid for cid, c in caps.items() if c.get("skill")}
    dup_tokens = sum(p.files[d["file"]]["est_tokens"] for d in p.duplicates if d["file"] in p.files)
    out = {
        "id": spec_id,
        "note": NOTE,
        "profile": profile,
        "category": r["category"],
        "capabilities": r["capabilities"],
        "skills_installed": installed,
        "required": [{k: f[k] for k in ("file", "reason", "est_tokens")} for f in initial],
        "deferred": [{k: f[k] for k in ("file", "reason", "est_tokens")} for f in deferred],
        "duplicates_removed": p.duplicates,
        "unavailable": r["capabilities"]["unavailable"],
        "largest": [{"file": f["file"], "est_tokens": f["est_tokens"]}
                    for f in sorted(initial, key=lambda f: -f["chars"])[:5]],
        "context": {
            "discovery_L0": disc,
            "activation": activation,
            "initial": total_initial,
            "expanded": expanded,
            "unique_files_initial": len(initial),
            "unique_files_expanded": len(initial) + len(deferred),
        },
        "attribution": {
            "initial": attribute(initial, by_skill),
            "deferred": attribute(deferred, by_skill),
            "phases": phase_footprints(initial, deferred, by_skill, disc),
            "repeated_load_exposure": {"duplicate_requests_removed": len(p.duplicates),
                                       "est_tokens_not_loaded_twice": dup_tokens},
            "shared_artifact_footprint": None,
            "provider_context": None,
            "unmeasured": "shared artifacts depend on the task; provider context is host-managed and not measured here",
        },
        "notes": notes + r["notes"],
        "advisories": [],
    }
    limit = budget if budget is not None else spec.get("advisory_budget") if "task" in spec else None
    if limit is not None and total_initial["est_tokens"] > limit:
        out["advisories"].append(
            f"planned initial context ~{total_initial['est_tokens']} est. tokens exceeds advisory budget {limit}; "
            "review whether every required file earns its place (advisory, not a limit)")
    return out


def _owner(file: str, by_skill: dict[str, str]) -> str:
    """Capability id that owns a planned file (Core for the home skill)."""
    return by_skill.get(file.split("/", 1)[0], "core")


def _phase_of(owner: str) -> str:
    return router.PHASE_OF.get(owner, "all")


def attribute(files: list[dict], by_skill: dict[str, str]) -> dict:
    """Context 3.0 breakdown of a file set: totals, per capability and largest contributors."""
    per: dict[str, dict] = {}
    for f in files:
        row = per.setdefault(_owner(f["file"], by_skill), {"files": 0, "est_tokens": 0, "words": 0, "chars": 0, "bytes": 0})
        row["files"] += 1
        for k in ("est_tokens", "words", "chars", "bytes"):
            row[k] += f[k]
    return {"unique_files": len(files), **_sum(files), "by_capability": dict(sorted(per.items())),
            "largest": [{"file": f["file"], "est_tokens": f["est_tokens"]}
                        for f in sorted(files, key=lambda f: (-f["chars"], f["file"]))[:3]]}


def phase_footprints(initial: list[dict], deferred: list[dict], by_skill: dict[str, str], disc: dict) -> dict:
    """Planned footprint by task phase. Core and Flux are phase 'all'.

    first_phase is the smallest set that supports the next decision (Core plus the earliest phase that has
    required files). It says WHEN files are needed, not that anything is unloaded later: a host that read an
    earlier phase still holds it, so the cumulative footprint reaches `initial` by the last phase."""
    order = [p for p in router.PHASES if p != "refinement"]
    rows = []
    core = [f for f in initial if _phase_of(_owner(f["file"], by_skill)) == "all"]
    seen_tokens = _sum(core)["est_tokens"]
    for ph in order:
        mine = [f for f in initial if _phase_of(_owner(f["file"], by_skill)) == ph]
        later = [f for f in deferred if _phase_of(_owner(f["file"], by_skill)) == ph]
        if not (mine or later):
            continue
        seen_tokens += _sum(mine)["est_tokens"]
        rows.append({"phase": ph, "required": [f["file"] for f in mine], "required_est_tokens": _sum(mine)["est_tokens"],
                     "conditional_est_tokens": _sum(later)["est_tokens"], "cumulative_required_est_tokens": seen_tokens})
    first = next((r for r in rows if r["required"]), None)
    first_tokens = disc["est_tokens"] + _sum(core)["est_tokens"] + (first["required_est_tokens"] if first else 0)
    return {"phases": rows, "core_est_tokens": _sum(core)["est_tokens"], "first_phase": first["phase"] if first else None,
            "first_phase_initial_est_tokens": first_tokens,
            "note": "Framework planning only. Hosts do not unload earlier phases; the cumulative total is the real footprint."}


def render(o: dict) -> str:
    c = o["context"]
    lines = [f"Plan {o['id'] or ''} [{o['category']}, {o['profile']}]  ({o['note']})",
             f"  initial  ~{c['initial']['est_tokens']} est. tokens, {c['unique_files_initial']} files "
             f"(L0 discovery ~{c['discovery_L0']['est_tokens']} + activation ~{c['activation']['est_tokens']})",
             f"  expanded ~{c['expanded']['est_tokens']} est. tokens, {c['unique_files_expanded']} files"]
    ph = o["attribution"]["phases"]
    if ph["first_phase"]:
        lines.append(f"  first phase ({ph['first_phase']}) ~{ph['first_phase_initial_est_tokens']} est. tokens "
                     "(when files are needed, not unloading)")
    lines += ["  load now:"] + [f"    {f['file']} (~{f['est_tokens']}): {f['reason']}" for f in o["required"]]
    if o["deferred"]:
        lines += ["  on demand:"] + [f"    {f['file']} (~{f['est_tokens']}): {f['reason']}" for f in o["deferred"]]
    if o["duplicates_removed"]:
        lines.append("  duplicates removed: " + ", ".join(sorted({d['file'] for d in o['duplicates_removed']})))
    for u in o["unavailable"]:
        lines.append(f"  unavailable: {u['id']} ({u['reason']})")
    lines += [f"  note: {n}" for n in o["notes"]] + [f"  ADVISORY: {a}" for a in o["advisories"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Plan and estimate the context a route loads.")
    ap.add_argument("spec", help="JSON spec or list of specs, or '-' for stdin")
    ap.add_argument("--root", default=str(tr.ROOT), help="repository root (default: this checkout)")
    ap.add_argument("--budget", type=int, help="advisory initial budget in est. tokens (warns, never fails)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    skills_dir = Path(args.root) / "skills"
    try:
        reg = tr.load(skills_dir / tr.HOME_SKILL / "registry.json")
        raw = sys.stdin.read() if args.spec == "-" else Path(args.spec).read_text(encoding="utf-8")
        data = json.loads(raw)
    except (tr.RegistryError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if tr.validate(reg, skills_dir / tr.HOME_SKILL):
        print("error: registry is invalid; run tools/titan_registry.py", file=sys.stderr)
        return 2
    specs = data if isinstance(data, list) else data.get("routes", [data]) if isinstance(data, dict) else []
    try:
        out = [plan(s, reg, skills_dir, args.budget) for s in specs]
    except SpecError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(out if len(out) != 1 or isinstance(data, list) else out[0], indent=2))
    else:
        print("\n\n".join(render(o) for o in out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
