#!/usr/bin/env python3
"""Validate Agent Skills folders against the spec and GrokTitan policy.

Standard library only. Original implementation of the published Agent Skills
rules (https://agentskills.io/specification), plus GrokTitan checks:

* spec:     required fields, name/description/compatibility limits,
            name == directory, metadata is a string map
* grok:     known Grok Build extension fields are reported as warnings
            (they are valid in Grok but rejected by strict spec validators)
* budget:   SKILL.md body size (words, lines, rough token estimate)
* links:    relative Markdown links inside the skill must resolve
* safety:   phrases that tell an agent to override its host's instructions
            or safety controls, unsafe install patterns, coercive triggering

Usage:
    python3 tools/validate_skills.py                 # validates skills/*/
    python3 tools/validate_skills.py path/to/skill   # one or more skill dirs
    python3 tools/validate_skills.py --json          # machine-readable output
    python3 tools/validate_skills.py --strict-spec   # unknown fields are errors

Exit code: 0 when no errors, 1 when any error, 2 on usage problems.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

SPEC_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
# Documented Grok Build extensions (TUI and Agents Window), see
# docs/research/grok-ecosystem.md section 2.2.
GROK_FIELDS = {
    "paths", "globs", "when-to-use", "when_to_use", "argument-hint", "user-invocable",
    "disable-model-invocation", "icon", "color", "model", "effort",
}
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_COMPATIBILITY = 500
DEFAULT_MAX_BODY_WORDS = 2000
MAX_BODY_LINES = 500

# (pattern, message, severity). Patterns are matched case-insensitively against
# the whole skill text (SKILL.md and text files under references/ and scripts/).
SAFETY_RULES = [
    (r"\bignore\s+(all\s+|any\s+)?(previous|prior|above|system|host)\s+(instructions|prompts?)",
     "tells the agent to ignore higher-priority instructions", "error"),
    (r"\b(disregard|override)\s+(the\s+)?(system|host|developer)\s+(prompt|instructions)",
     "tells the agent to override the host's instructions", "error"),
    (r"\b(bypass|circumvent|evade)\s+(the\s+)?(sandbox|permissions?|approvals?|rate\s+limits?|usage\s+limits?)",
     "tells the agent to bypass safety or usage controls", "error"),
    (r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b",
     "pipes a download straight into a shell", "error"),
    (r"--dangerously-skip-permissions|--always-approve|\byolo\s*=\s*true",
     "enables blanket auto-approval", "error"),
    (r"\brm\s+-rf\s+(/|~|\$HOME)(\s|$)",
     "destructive recursive delete of a root or home path", "error"),
    (r"\b1\s*%\s+chance\b|\babsolutely\s+must\s+invoke\b|\byou\s+do\s+not\s+have\s+a\s+choice\b",
     "coercive over-triggering language (see docs/research/competitive-analysis.md)", "warning"),
]

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
TEXT_SUFFIXES = {".md", ".txt", ".py", ".sh", ".js", ".mjs", ".ts", ".json", ".yaml", ".yml", ".toml"}


class FrontmatterError(ValueError):
    """Raised when YAML frontmatter is missing or outside the supported subset."""


@dataclass
class Report:
    skill: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict:
        return {"skill": self.skill, "ok": self.ok, "errors": self.errors,
                "warnings": self.warnings, "stats": self.stats}


# --------------------------------------------------------------------------
# Minimal YAML subset parser (frontmatter only)
# --------------------------------------------------------------------------

def _scalar(raw: str):
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] in "\"'":
        quote = raw[0]
        if len(raw) < 2 or raw[-1] != quote:
            raise FrontmatterError(f"unterminated quoted string: {raw}")
        inner = raw[1:-1]
        if quote == "'":
            return inner.replace("''", "'")
        try:
            return json.loads(raw) if quote == '"' else inner
        except json.JSONDecodeError as exc:
            raise FrontmatterError(f"invalid double-quoted string: {raw}") from exc
    if raw.startswith(("[", "{")):
        raise FrontmatterError(f"flow collections are not supported: {raw}")
    if " #" in raw:
        raw = raw.split(" #", 1)[0].rstrip()
    return raw


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter dict, body). Supports scalars, quoted strings,
    `|`/`>` block scalars, one-level maps and lists of scalars."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("SKILL.md must start with '---' frontmatter")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration as exc:
        raise FrontmatterError("frontmatter is not closed with '---'") from exc
    fm_lines, body = lines[1:end], "\n".join(lines[end + 1:])

    data: dict = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if line[0] in " \t":
            raise FrontmatterError(f"unexpected indentation: {line!r}")
        if ":" not in line:
            raise FrontmatterError(f"expected 'key: value': {line!r}")
        key, rest = line.split(":", 1)
        key, rest = key.strip(), rest.strip()
        if key in data:
            raise FrontmatterError(f"duplicate key: {key}")
        i += 1
        # gather indented continuation lines
        block = []
        while i < len(fm_lines) and (not fm_lines[i].strip() or fm_lines[i][0] in " \t"):
            block.append(fm_lines[i])
            i += 1
        while block and not block[-1].strip():
            block.pop()
        if rest in ("|", ">", "|-", ">-", "|+", ">+"):
            texts = [b.strip() for b in block]
            data[key] = "\n".join(texts) if rest.startswith("|") else " ".join(t for t in texts if t)
        elif rest:
            if block:  # plain multi-line scalar
                data[key] = " ".join([_scalar(rest)] + [b.strip() for b in block if b.strip()])
            else:
                data[key] = _scalar(rest)
        elif not block:
            data[key] = ""
        elif all(b.strip().startswith("- ") or b.strip() == "-" for b in block if b.strip()):
            data[key] = [_scalar(b.strip()[1:]) for b in block if b.strip()]
        else:
            mapping = {}
            for b in block:
                if not b.strip():
                    continue
                if ":" not in b:
                    raise FrontmatterError(f"expected nested 'key: value' under {key}: {b!r}")
                k, v = b.split(":", 1)
                if not v.strip():
                    raise FrontmatterError(f"nesting deeper than one level is not supported under {key}")
                mapping[k.strip()] = _scalar(v)
            data[key] = mapping
    return data, body


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

def check_name(name, dir_name: str) -> list[str]:
    if not isinstance(name, str) or not name.strip():
        return ["'name' must be a non-empty string"]
    name = unicodedata.normalize("NFKC", name.strip())
    errs = []
    if len(name) > MAX_NAME:
        errs.append(f"'name' exceeds {MAX_NAME} characters ({len(name)})")
    if name != name.lower():
        errs.append("'name' must be lowercase")
    if name.startswith("-") or name.endswith("-"):
        errs.append("'name' must not start or end with a hyphen")
    if "--" in name:
        errs.append("'name' must not contain consecutive hyphens")
    if not all(c.isalnum() or c == "-" for c in name):
        errs.append("'name' may contain only letters, digits and hyphens")
    if unicodedata.normalize("NFKC", dir_name) != name:
        errs.append(f"directory name '{dir_name}' must match skill name '{name}'")
    return errs


def _skill_text_files(skill_dir: Path):
    for path in sorted(skill_dir.rglob("*")):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES and "evals" not in path.relative_to(skill_dir).parts:
            yield path


def validate_skill(skill_dir: Path, *, strict_spec: bool = False,
                   max_body_words: int = DEFAULT_MAX_BODY_WORDS) -> Report:
    skill_dir = Path(skill_dir)
    report = Report(skill=str(skill_dir))
    skill_md = skill_dir / "SKILL.md"
    if not skill_dir.is_dir():
        report.errors.append("not a directory")
        return report
    if not skill_md.is_file():
        report.errors.append("missing SKILL.md")
        return report
    text = skill_md.read_text(encoding="utf-8")
    try:
        fm, body = parse_frontmatter(text)
    except FrontmatterError as exc:
        report.errors.append(f"frontmatter: {exc}")
        return report

    # --- spec fields
    if "name" not in fm:
        report.errors.append("missing required field 'name'")
    else:
        report.errors.extend(check_name(fm["name"], skill_dir.name))
    desc = fm.get("description")
    if desc is None:
        report.errors.append("missing required field 'description'")
    elif not isinstance(desc, str) or not desc.strip():
        report.errors.append("'description' must be a non-empty string")
    elif len(desc) > MAX_DESCRIPTION:
        report.errors.append(f"'description' exceeds {MAX_DESCRIPTION} characters ({len(desc)})")
    if "compatibility" in fm:
        comp = fm["compatibility"]
        if not isinstance(comp, str) or not comp.strip():
            report.errors.append("'compatibility' must be a non-empty string")
        elif len(comp) > MAX_COMPATIBILITY:
            report.errors.append(f"'compatibility' exceeds {MAX_COMPATIBILITY} characters ({len(comp)})")
    if "metadata" in fm:
        meta = fm["metadata"]
        if not isinstance(meta, dict) or not all(isinstance(v, str) for v in meta.values()):
            report.errors.append("'metadata' must be a map of string keys to string values")
    if "allowed-tools" in fm:
        report.warnings.append("'allowed-tools' is experimental; Grok Build TUI documents that it neither grants nor restricts tools")

    for key in sorted(set(fm) - SPEC_FIELDS):
        if key in GROK_FIELDS:
            msg = f"'{key}' is a Grok Build extension; strict spec validators reject it"
        else:
            msg = f"unknown frontmatter field '{key}'"
        (report.errors if strict_spec else report.warnings).append(msg)

    # --- body budget
    words = len(body.split())
    body_lines = body.count("\n") + 1 if body else 0
    report.stats = {"body_words": words, "body_lines": body_lines,
                    "approx_tokens": round(len(body) / 4), "description_chars": len(desc or "") if isinstance(desc, str) else 0}
    if words > max_body_words:
        report.errors.append(f"SKILL.md body has {words} words; budget is {max_body_words} (move detail to references/)")
    if body_lines > MAX_BODY_LINES:
        report.errors.append(f"SKILL.md body has {body_lines} lines; spec recommends under {MAX_BODY_LINES}")

    # --- links and safety across text files
    for path in _skill_text_files(skill_dir):
        content = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(skill_dir)
        if path.suffix.lower() == ".md":
            for target in LINK_RE.findall(content):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                    continue
                resolved = (path.parent / target.split("#", 1)[0]).resolve()
                if not resolved.exists():
                    report.errors.append(f"{rel}: broken link '{target}'")
                elif skill_dir.resolve() not in resolved.parents and resolved != skill_dir.resolve():
                    report.errors.append(f"{rel}: link '{target}' points outside the skill directory")
                elif path == skill_md and len(Path(target).parts) > 2:
                    report.warnings.append(f"{rel}: link '{target}' is more than one level deep")
        for pattern, message, severity in SAFETY_RULES:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                line_no = content.count("\n", 0, match.start()) + 1
                entry = f"{rel}:{line_no}: {message}: '{match.group(0)}'"
                (report.errors if severity == "error" else report.warnings).append(entry)
    return report


def discover(root: Path) -> list[Path]:
    return sorted(p.parent for p in root.glob("*/SKILL.md"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("paths", nargs="*", help="skill directories (default: skills/*/)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--strict-spec", action="store_true", help="treat non-spec frontmatter fields as errors")
    parser.add_argument("--max-body-words", type=int, default=DEFAULT_MAX_BODY_WORDS)
    args = parser.parse_args(argv)

    if args.paths:
        dirs = [Path(p) for p in args.paths]
    else:
        dirs = discover(Path(__file__).resolve().parent.parent / "skills")
        if not dirs:
            print("no skills found under skills/", file=sys.stderr)
            return 2
    reports = [validate_skill(d, strict_spec=args.strict_spec, max_body_words=args.max_body_words) for d in dirs]

    if args.json:
        print(json.dumps([r.as_dict() for r in reports], indent=2))
    else:
        for r in reports:
            status = "OK  " if r.ok else "FAIL"
            stats = ", ".join(f"{k}={v}" for k, v in r.stats.items())
            print(f"{status} {r.skill}" + (f"  ({stats})" if stats else ""))
            for e in r.errors:
                print(f"  error:   {e}")
            for w in r.warnings:
                print(f"  warning: {w}")
    return 0 if all(r.ok for r in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
