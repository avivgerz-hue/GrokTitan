#!/usr/bin/env python3
"""Titan Design helper: selective lookups and validators (standard library only).

Subcommands:
  refs         references to load for a mode, facets and profile, with sizes
  archetypes   matching design archetypes (compact), by product category or id
  typography   matching typography strategies
  antipatterns contextual anti-patterns, by category or id
  brief FILE   check a design brief (Markdown "- **Field:** value" lines or JSON)
  issues FILE  check a critique issue list (JSON)
  tokens PATH  heuristic: raw color/size literals outside token definitions in CSS
  check-data   validate the skill's data files

No network access, no writes. Exit code: 0 OK, 1 findings/invalid, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
DATA = SKILL / "data"
PROFILES = ("eco", "balanced", "apex")
ARCHETYPE_FIELDS = ("id", "name", "suits", "audience", "principles", "typography", "layout", "color", "density",
                    "components", "imagery", "motion", "accessibility", "failure_modes", "unsuitable_for")
ANTIPATTERN_FIELDS = ("id", "category", "name", "what", "why", "appropriate_when", "detect", "alternatives")
TYPE_FIELDS = ("id", "name", "use_for", "roles", "system_stack", "open_examples", "scale", "notes")
DENSITIES = ("low", "medium", "high")
BRIEF_FIELDS = ("product purpose", "primary audience", "key journey", "visual thesis", "archetype", "typography",
                "color strategy", "layout strategy", "imagery", "interaction", "accessibility", "design risks",
                "acceptance criteria")
BRIEF_REQUIRED = ("product purpose", "primary audience", "visual thesis", "typography", "color strategy",
                  "layout strategy", "accessibility", "acceptance criteria")
VAGUE_WORDS = {"modern", "clean", "premium", "sleek", "innovative", "minimal", "minimalist", "elegant", "beautiful",
               "stunning", "fresh", "bold", "simple", "professional", "nice", "cool", "polished", "luxurious",
               "cutting-edge", "trendy", "stylish", "sophisticated", "intuitive", "seamless", "vibrant", "dynamic",
               "a", "an", "and", "the", "with", "feel", "look", "design", "aesthetic", "style", "vibe", "very", "yet",
               "but", "of", "in", "for", "to", "that", "is", "it", "and/or", "highly", "ultra", "super", "experience"}
ISSUE_FIELDS = ("id", "location", "observation", "evidence", "evidence_type", "impact", "severity", "correction",
                "verification")
OPTIONAL_ISSUE_FIELDS = ("class", "category", "brief_link")
ISSUE_CLASSES = ("objective", "judgment", "preference")
# Approximate order in which to fix things (earlier problems make later ones moot).
ISSUE_CATEGORIES = ("functionality", "requirement", "accessibility", "responsive", "usability", "hierarchy",
                    "consistency", "art-direction", "polish")
SEVERITIES = ("blocking", "high", "polish", "preference")
EVIDENCE_TYPES = ("rendered", "measured", "source", "artifact", "judgment")
VAGUE_ISSUE = re.compile(r"^\s*(make it|improve|enhance|add more|more)\b.*\b(premium|better|modern|personality|pop|"
                         r"polish(ed)?|clean(er)?|layout|design|look|feel)\b", re.I)
COLOR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)")
PX_LITERAL = re.compile(r"(?<![\w.-])(\d+(?:\.\d+)?)px\b")


class InputError(ValueError):
    """Raised for unreadable or malformed input."""


# ------------------------------------------------------------------ data access
def load_json(name: str) -> dict:
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read data/{name}: {exc}") from exc


def words(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").split())


def select_refs(mode: str, facets: list[str], profile: str, index: dict | None = None) -> list[str]:
    """Return the ordered, de-duplicated reference list for a task."""
    index = index or load_json("reference-index.json")
    if mode not in index["modes"]:
        raise InputError(f"unknown mode '{mode}'; choose from {sorted(index['modes'])}")
    if profile not in PROFILES:
        raise InputError(f"unknown profile '{profile}'")
    unknown = [f for f in facets if f not in index["facets"]]
    if unknown:
        raise InputError(f"unknown facets {unknown}; choose from {sorted(index['facets'])}")
    refs = list(index["modes"][mode]["core"])
    if profile in ("balanced", "apex"):
        for f in facets:
            refs += index["facets"][f]["add"]
    return list(dict.fromkeys(refs))


def deep_refs(mode: str, index: dict | None = None) -> list[str]:
    """The mode's deep references: on demand at every profile, read when their decision comes up."""
    index = index or load_json("reference-index.json")
    return list(index["modes"][mode].get("deep", []))


def match_by(items: list[dict], key: str, value: str | None) -> list[dict]:
    if not value:
        return items
    value = value.lower()
    return [i for i in items if any(value in s.lower() for s in i[key])]


# ------------------------------------------------------------------ validators
def validate_data() -> list[str]:
    errs: list[str] = []
    arch = load_json("archetypes.json").get("archetypes", [])
    if len(arch) < 12:
        errs.append(f"archetypes: {len(arch)} entries, expected at least 12")
    seen = set()
    for a in arch:
        missing = [f for f in ARCHETYPE_FIELDS if not a.get(f)]
        if missing:
            errs.append(f"archetype {a.get('id')}: missing {missing}")
        if a.get("id") in seen:
            errs.append(f"archetype {a.get('id')}: duplicate id")
        seen.add(a.get("id"))
        if a.get("density") not in DENSITIES:
            errs.append(f"archetype {a.get('id')}: density must be one of {DENSITIES}")
        for f in ("suits", "principles", "failure_modes", "unsuitable_for"):
            if not isinstance(a.get(f), list):
                errs.append(f"archetype {a.get('id')}: {f} must be a list")
    ap = load_json("anti-patterns.json")
    entries, cats = ap.get("entries", []), set(ap.get("categories", []))
    if len(entries) < 25:
        errs.append(f"anti-patterns: {len(entries)} entries, expected at least 25")
    seen = set()
    for e in entries:
        missing = [f for f in ANTIPATTERN_FIELDS if not str(e.get(f, "")).strip()]
        if missing:
            errs.append(f"anti-pattern {e.get('id')}: missing {missing}")
        if e.get("category") not in cats:
            errs.append(f"anti-pattern {e.get('id')}: unknown category {e.get('category')}")
        if e.get("id") in seen:
            errs.append(f"anti-pattern {e.get('id')}: duplicate id")
        seen.add(e.get("id"))
    for s in load_json("typography.json").get("strategies", []):
        missing = [f for f in TYPE_FIELDS if f not in s]
        if missing:
            errs.append(f"typography {s.get('id')}: missing {missing}")
        scale = s.get("scale", {})
        if not (1.0 < scale.get("ratio", 0) <= 1.618 and 12 <= scale.get("base_px", 0) <= 20):
            errs.append(f"typography {s.get('id')}: scale ratio or base size out of range")
    index = load_json("reference-index.json")
    for name, mode in index.get("modes", {}).items():
        for ref in mode.get("core", []) + mode.get("deep", []):
            if not (SKILL / ref).is_file():
                errs.append(f"reference-index mode {name}: missing {ref}")
    for name, facet in index.get("facets", {}).items():
        for ref in facet.get("add", []):
            if not (SKILL / ref).is_file():
                errs.append(f"reference-index facet {name}: missing {ref}")
    listed = {r for m in index.get("modes", {}).values() for r in m["core"] + m["deep"]}
    listed |= {r for f in index.get("facets", {}).values() for r in f["add"]}
    for p in sorted((SKILL / "references").glob("*.md")):
        if f"references/{p.name}" not in listed:
            errs.append(f"references/{p.name} is not reachable from reference-index.json")
    return errs


def parse_brief(text: str) -> dict[str, str]:
    stripped = text.strip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise InputError(f"brief JSON invalid: {exc}") from exc
        return {str(k).lower().replace("_", " "): str(v) for k, v in data.items()}
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\s*[-*]?\s*\**([A-Za-z /]+?)\**\s*:\s*\**\s*(.+)$", line)
        if m and m.group(1).strip().lower() in BRIEF_FIELDS:
            out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


def check_brief(text: str) -> list[str]:
    brief = parse_brief(text)
    findings = [f"missing field: {f}" for f in BRIEF_REQUIRED if not brief.get(f) or brief[f].strip("<> .") == ""]
    thesis = brief.get("visual thesis", "")
    if thesis:
        tokens = [t for t in re.findall(r"[a-z][a-z/-]*", thesis.lower())]
        concrete = [t for t in tokens if t not in VAGUE_WORDS]
        if len(concrete) < 6:
            findings.append("visual thesis is generic: name concrete decisions in type, layout, color, imagery or "
                            "interaction (e.g. 'condensed sans headings set like specimen labels')")
        if len(thesis.split()) > 70:
            findings.append("visual thesis is longer than about two sentences; tighten it")
    criteria = brief.get("acceptance criteria", "")
    if criteria and not re.search(r"\d|render|overflow|contrast|keyboard|visible|test|pass|viewport|focus", criteria, re.I):
        findings.append("acceptance criteria should be observable checks (viewports, contrast, tests, visible states)")
    access = brief.get("accessibility", "")
    if access and not re.search(r"wcag|aa|contrast|keyboard|focus|label|screen", access, re.I):
        findings.append("accessibility should name a target (e.g. WCAG 2.2 AA) or specific requirements")
    return findings


def check_issues(data) -> list[str]:
    if isinstance(data, dict):
        data = data.get("issues")
    if not isinstance(data, list):
        return ["issues must be a JSON list (or an object with an 'issues' list)"]
    errs, seen = [], set()
    for i, issue in enumerate(data):
        where = f"issues[{i}]"
        if not isinstance(issue, dict):
            errs.append(f"{where}: must be an object")
            continue
        missing = [f for f in ISSUE_FIELDS if not isinstance(issue.get(f), str) or not issue[f].strip()]
        if missing:
            errs.append(f"{where}: missing or empty {missing}")
        extra = set(issue) - set(ISSUE_FIELDS) - set(OPTIONAL_ISSUE_FIELDS)
        if extra:
            errs.append(f"{where}: unknown fields {sorted(extra)}")
        errs += _check_issue_class(where, issue)
        if issue.get("id") in seen:
            errs.append(f"{where}: duplicate id {issue.get('id')}")
        seen.add(issue.get("id"))
        sev, ev = issue.get("severity"), issue.get("evidence_type")
        if sev not in SEVERITIES:
            errs.append(f"{where}: severity must be one of {SEVERITIES}")
        if ev not in EVIDENCE_TYPES:
            errs.append(f"{where}: evidence_type must be one of {EVIDENCE_TYPES}")
        if sev == "blocking" and ev not in ("rendered", "measured", "source", "artifact"):
            errs.append(f"{where}: blocking issues need rendered, measured, source or artifact evidence")
        if sev == "preference" and ev in ("measured",):
            errs.append(f"{where}: a measured defect is not a preference; classify it by impact")
        obs = str(issue.get("observation", ""))
        if VAGUE_ISSUE.search(obs) or len(obs.split()) < 4:
            errs.append(f"{where}: observation is vague; name the element, what is wrong and where")
        if len(str(issue.get("location", "")).split()) < 2:
            errs.append(f"{where}: location should identify the element and context (e.g. 'Header nav at 390px')")
    return errs


def _check_issue_class(where: str, issue: dict) -> list[str]:
    """Optional classification: objective defect, design judgment or personal preference."""
    errs = []
    cls, sev, ev = issue.get("class"), issue.get("severity"), issue.get("evidence_type")
    if "class" in issue and cls not in ISSUE_CLASSES:
        errs.append(f"{where}: class must be one of {ISSUE_CLASSES}")
    if "category" in issue and issue["category"] not in ISSUE_CATEGORIES:
        errs.append(f"{where}: category must be one of {ISSUE_CATEGORIES}")
    if cls == "objective" and ev == "judgment":
        errs.append(f"{where}: an objective defect needs rendered, measured, source or artifact evidence, not judgment")
    if cls == "judgment":
        if sev == "blocking":
            errs.append(f"{where}: a design judgment cannot be blocking; blocking issues are reproducible defects")
        if not (isinstance(issue.get("brief_link"), str) and len(issue["brief_link"].split()) >= 3):
            errs.append(f"{where}: a design judgment must say how it follows from the brief (brief_link)")
    if cls == "preference" and sev not in ("preference", "polish"):
        errs.append(f"{where}: a personal preference cannot be {sev}; it has no demonstrated advantage")
    if sev == "preference" and "class" in issue and cls != "preference":
        errs.append(f"{where}: severity preference means class preference")
    return errs


def refinement_queue(issues: list[dict], limit: int = 5) -> dict:
    """Order issues by fix priority and cap the batch; preferences are listed last and never queued."""
    sev_rank = {s: i for i, s in enumerate(SEVERITIES)}
    cat_rank = {c: i for i, c in enumerate(ISSUE_CATEGORIES)}
    ranked = sorted(issues, key=lambda x: (x.get("class") == "preference" or x.get("severity") == "preference",
                                           cat_rank.get(x.get("category"), len(cat_rank)),
                                           sev_rank.get(x.get("severity"), 9), str(x.get("id"))))
    queue = [x for x in ranked if x.get("severity") != "preference" and x.get("class") != "preference"][:max(0, limit)]
    return {"queue": [x.get("id") for x in queue], "deferred": [x.get("id") for x in ranked if x not in queue],
            "note": "Fix the queued issues, then re-check. Do not redesign what already works; preferences are not queued."}


def scan_tokens(paths: list[Path]) -> dict:
    """Count raw color and px literals outside custom-property definitions."""
    raw_colors: dict[str, int] = {}
    raw_px: dict[str, int] = {}
    token_defs = 0
    font_sizes: dict[str, int] = {}
    radii: dict[str, int] = {}
    files = []
    for p in paths:
        files += [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.suffix in (".css", ".scss", ".less"))
    for f in files:
        text = re.sub(r"/\*.*?\*/", "", f.read_text(encoding="utf-8", errors="replace"), flags=re.S)
        for decl in re.split(r"[;{}]", text):
            decl = decl.strip()
            if not decl or ":" not in decl:
                continue
            prop, value = decl.split(":", 1)
            if prop.strip().startswith("--"):
                token_defs += 1
                continue
            pname = prop.strip().lower()
            if pname == "font-size":
                font_sizes[value.strip().lower()] = font_sizes.get(value.strip().lower(), 0) + 1
            if pname.startswith("border") and pname.endswith("radius"):
                radii[value.strip().lower()] = radii.get(value.strip().lower(), 0) + 1
            for c in COLOR_LITERAL.findall(value):
                raw_colors[c.lower()] = raw_colors.get(c.lower(), 0) + 1
            for n in PX_LITERAL.findall(value):
                if n not in ("0", "1"):
                    raw_px[n + "px"] = raw_px.get(n + "px", 0) + 1
    return {"files": [str(f) for f in files], "token_definitions": token_defs,
            "raw_colors": dict(sorted(raw_colors.items(), key=lambda x: -x[1])),
            "distinct_raw_colors": len(raw_colors),
            "raw_px_values": dict(sorted(raw_px.items(), key=lambda x: -x[1])),
            "distinct_raw_px_values": len(raw_px),
            "off_grid_px_values": sorted((k for k in raw_px if float(k[:-2]) % 4 != 0), key=lambda k: float(k[:-2])),
            "distinct_font_sizes": len(font_sizes), "distinct_radii": len(radii),
            "font_sizes": dict(sorted(font_sizes.items(), key=lambda x: -x[1])[:12]),
            "radii": dict(sorted(radii.items(), key=lambda x: -x[1])[:12]),
            "note": "Heuristic. Literals outside custom-property definitions; 0/1px ignored; off-grid means not a multiple "
                    "of 4px, which is only a prompt to check whether a scale is intended. Deliberate exceptions are fine."}


# ------------------------------------------------------------------ CLI
def _compact(item: dict, fields: list[str] | None) -> dict:
    return {k: item[k] for k in (fields or item.keys()) if k in item}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Titan Design lookups and validators.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("refs")
    p.add_argument("--mode", required=True)
    p.add_argument("--facets", default="")
    p.add_argument("--profile", default="balanced")
    p = sub.add_parser("archetypes")
    p.add_argument("--product")
    p.add_argument("--id")
    p.add_argument("--fields", help="comma-separated fields to show")
    p = sub.add_parser("typography")
    p.add_argument("--product")
    p.add_argument("--id")
    p = sub.add_parser("antipatterns")
    p.add_argument("--category")
    p.add_argument("--id")
    p = sub.add_parser("brief")
    p.add_argument("file")
    p = sub.add_parser("issues")
    p.add_argument("file")
    p.add_argument("--queue", type=int, metavar="N", help="also print the N highest-priority issues to fix next")
    p = sub.add_parser("tokens")
    p.add_argument("paths", nargs="+")
    sub.add_parser("check-data")
    for sp in sub.choices.values():
        sp.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (InputError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def emit(obj, as_json: bool) -> None:
    if as_json or not isinstance(obj, (list, str)):
        print(json.dumps(obj, indent=2, ensure_ascii=False))
    elif isinstance(obj, list):
        print("\n".join(str(x) for x in obj) if obj else "OK")
    else:
        print(obj)


def run(args) -> int:
    if args.cmd == "refs":
        facets = [f for f in args.facets.split(",") if f]
        refs = select_refs(args.mode, facets, args.profile)
        sizes = {r: words(SKILL / r) for r in refs}
        out = {"mode": args.mode, "facets": facets, "profile": args.profile, "load": refs,
               "on_demand": [r for r in deep_refs(args.mode) if r not in refs],
               "words": sizes, "total_words": sum(sizes.values()),
               "est_tokens": round(sum(len((SKILL / r).read_text(encoding="utf-8")) for r in refs) / 4),
               "note": "est_tokens = characters/4, an estimate"}
        emit(out, True)
        return 0
    if args.cmd == "archetypes":
        items = load_json("archetypes.json")["archetypes"]
        items = [a for a in items if a["id"] == args.id] if args.id else match_by(items, "suits", args.product)
        fields = args.fields.split(",") if args.fields else None
        if not args.id and not fields:
            fields = ["id", "name", "suits", "density", "principles", "unsuitable_for"]
        emit([_compact(a, fields) for a in items], True)
        return 0 if items else 1
    if args.cmd == "typography":
        items = load_json("typography.json")["strategies"]
        items = [s for s in items if s["id"] == args.id] if args.id else match_by(items, "use_for", args.product)
        emit(items, True)
        return 0 if items else 1
    if args.cmd == "antipatterns":
        items = load_json("anti-patterns.json")["entries"]
        if args.id:
            items = [e for e in items if e["id"] == args.id]
        elif args.category:
            items = [e for e in items if e["category"] == args.category]
        else:
            items = [{"id": e["id"], "category": e["category"], "name": e["name"]} for e in items]
        emit(items, True)
        return 0 if items else 1
    if args.cmd == "brief":
        findings = check_brief(Path(args.file).read_text(encoding="utf-8"))
        emit(findings, args.json)
        return 1 if findings else 0
    if args.cmd == "issues":
        try:
            data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise InputError(f"issues JSON invalid: {exc}") from exc
        errs = check_issues(data)
        emit(errs, args.json)
        if not errs and args.queue is not None:
            items = data.get("issues") if isinstance(data, dict) else data
            emit(refinement_queue(items, args.queue), True)
        return 1 if errs else 0
    if args.cmd == "tokens":
        emit(scan_tokens([Path(p) for p in args.paths]), True)
        return 0
    if args.cmd == "check-data":
        errs = validate_data()
        emit(errs, args.json)
        return 1 if errs else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
