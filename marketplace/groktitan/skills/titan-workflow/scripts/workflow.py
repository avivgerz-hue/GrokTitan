#!/usr/bin/env python3
"""Titan Workflow helper: validate workflow contracts and profile CSV files.

Read-only. `validate` checks a contract's structure and safety rules; it never
runs a step, and steps are text, not commands. `profile-csv` inspects a CSV and
never evaluates cell contents (formula-like cells are reported as text). No
network calls, no writes.

Usage:
    python3 workflow.py validate CONTRACT.json [--json]
    python3 workflow.py profile-csv FILE.csv [--key COLUMN] [--json]
Exit code: 0 valid / profiled, 1 invalid contract, 2 unreadable input or usage error.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

SCHEMA = "groktitan-workflow/1"
SAFE_OPS = ("read_input", "inspect", "transform", "compute", "write_new_file", "draft", "research",
            "validate", "ask_user", "report")
CONSEQUENTIAL_OPS = ("overwrite_file", "delete", "send_message", "publish", "purchase", "schedule", "external_api")
PERMISSIONS = ("read_files", "write_new_files", "web_research", "user_approval")
CHECKS = ("answer_grounded", "diff_review", "reproduce_failure", "targeted_tests", "regression_tests",
          "build_or_typecheck", "visual_render", "accessibility_basics", "performance_measurement",
          "source_citations", "data_reconciliation", "document_structure", "dry_run", "acceptance_review",
          "security_review")
PLATFORM_STATUS = ("verified", "unverified", "unsupported")
FIELDS = {"schema": str, "name": str, "purpose": str, "inputs": list, "outputs": list, "preconditions": list,
          "allowed_operations": list, "permissions": list, "steps": list, "validation": list,
          "failure_handling": str, "stop_conditions": list, "limitations": list, "platforms": dict}
STEP_FIELDS = {"id", "do", "operation", "requires_approval"}
COMMAND_LIKE = re.compile(r"(^|\s)(sudo|rm -\w|curl\s+-?\S|wget\s|chmod\s|eval\s|exec\s)|\$\(|`[^`]+`|&&|\|\s*(ba)?sh\b|>\s*/", re.I)
MAX_BYTES = 256 * 1024
MAX_CSV_BYTES = 50 * 1024 * 1024
FORMULA = re.compile(r"^[=+\-@]")
NUMBER = re.compile(r"^-?\d+(\.\d+)?$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read(path: str, limit: int) -> bytes:
    p = Path(path)
    if not p.is_file():
        raise OSError(f"not a file: {path}")
    if p.stat().st_size > limit:
        raise OSError(f"{path} is larger than {limit} bytes")
    return p.read_bytes()


def validate(c: object) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(c, dict):
        return ["contract must be a JSON object"], warnings
    for f, typ in FIELDS.items():
        if f not in c:
            errors.append(f"missing '{f}'")
        elif not isinstance(c[f], typ):
            errors.append(f"'{f}' must be {typ.__name__}")
    extra = set(c) - set(FIELDS)
    if extra:
        errors.append(f"unknown fields {sorted(extra)} (contracts hold no commands or scripts)")
    if c.get("schema") != SCHEMA:
        errors.append(f"schema must be '{SCHEMA}'")
    for key in ("inputs", "outputs"):
        for i, item in enumerate(c.get(key, []) if isinstance(c.get(key), list) else []):
            if not (isinstance(item, dict) and isinstance(item.get("name"), str) and isinstance(item.get("type"), str)):
                errors.append(f"{key}[{i}] needs name and type")
    if isinstance(c.get("inputs"), list) and not any(isinstance(i, dict) and i.get("required") for i in c["inputs"]):
        warnings.append("no required inputs; check that the procedure states what it needs")
    ops = c.get("allowed_operations", []) if isinstance(c.get("allowed_operations"), list) else []
    for op in ops:
        if op not in SAFE_OPS + CONSEQUENTIAL_OPS:
            errors.append(f"allowed_operations: unknown operation '{op}'")
    for p in c.get("permissions", []) if isinstance(c.get("permissions"), list) else []:
        if p not in PERMISSIONS:
            errors.append(f"permissions: unknown permission '{p}'")
    perms = set(c.get("permissions", [])) if isinstance(c.get("permissions"), list) else set()
    steps = c.get("steps", []) if isinstance(c.get("steps"), list) else []
    if not steps:
        errors.append("steps must not be empty")
    seen = set()
    for i, s in enumerate(steps):
        where = f"steps[{i}]"
        if not isinstance(s, dict):
            errors.append(f"{where}: must be an object")
            continue
        where = f"step {s.get('id', i)}"
        if set(s) - STEP_FIELDS:
            errors.append(f"{where}: unknown fields {sorted(set(s) - STEP_FIELDS)} (steps are plain-language text)")
        if s.get("id") in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(s.get("id"))
        if not isinstance(s.get("do"), str) or not s.get("do", "").strip():
            errors.append(f"{where}: 'do' must describe the step in plain language")
        elif COMMAND_LIKE.search(s["do"]):
            warnings.append(f"{where}: text looks like a shell command; it is never executed, and the host's "
                            "permission rules apply if an agent proposes it")
        op = s.get("operation")
        if op not in SAFE_OPS + CONSEQUENTIAL_OPS:
            errors.append(f"{where}: unknown operation {op!r}")
        elif op not in ops:
            errors.append(f"{where}: operation '{op}' is not in allowed_operations")
        if op in CONSEQUENTIAL_OPS and s.get("requires_approval") is not True:
            errors.append(f"{where}: '{op}' is consequential and needs \"requires_approval\": true")
        if "requires_approval" in s and not isinstance(s["requires_approval"], bool):
            errors.append(f"{where}: requires_approval must be true or false")
        if s.get("requires_approval") and "user_approval" not in perms:
            errors.append(f"{where}: requires approval, so permissions must include 'user_approval'")
        if op == "write_new_file" and "write_new_files" not in perms:
            errors.append(f"{where}: writes a file, so permissions must include 'write_new_files'")
        if op == "research" and "web_research" not in perms:
            warnings.append(f"{where}: research without 'web_research' permission is limited to local sources")
    for chk in c.get("validation", []) if isinstance(c.get("validation"), list) else []:
        if chk not in CHECKS:
            errors.append(f"validation: unknown check '{chk}'")
    if isinstance(c.get("validation"), list) and not c["validation"]:
        errors.append("validation must list at least one check")
    if isinstance(c.get("stop_conditions"), list) and not c["stop_conditions"]:
        errors.append("stop_conditions must not be empty")
    if isinstance(c.get("failure_handling"), str) and not c["failure_handling"].strip():
        errors.append("failure_handling must say what happens when a step or check fails")
    for plat, status in (c.get("platforms", {}) if isinstance(c.get("platforms"), dict) else {}).items():
        if status not in PLATFORM_STATUS:
            errors.append(f"platforms['{plat}'] must be one of {PLATFORM_STATUS}")
        if status == "verified":
            warnings.append(f"platforms['{plat}'] is 'verified'; keep that only with a recorded runtime test")
    return errors, warnings


def col_type(values: list[str]) -> str:
    present = [v for v in values if v.strip()]
    if not present:
        return "empty"
    kinds = {"number" if NUMBER.match(v.strip()) else "date" if DATE.match(v.strip()) else "text" for v in present}
    return kinds.pop() if len(kinds) == 1 else "mixed(" + ",".join(sorted(kinds)) + ")"


def profile_csv(raw: bytes, key: str | None = None) -> dict:
    text = raw.decode("utf-8-sig", errors="replace")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    if not rows:
        return {"rows": 0, "columns": [], "warnings": ["empty file"]}
    header, body = rows[0], rows[1:]
    warnings = []
    if "�" in text:
        warnings.append("input is not valid UTF-8; undecodable bytes shown as U+FFFD")
    ragged = [i + 2 for i, r in enumerate(body) if len(r) != len(header)]
    if ragged:
        warnings.append(f"{len(ragged)} row(s) with a different number of fields than the header, e.g. lines {ragged[:5]}")
    if len(set(header)) != len(header):
        warnings.append("duplicate column names in header")
    cols = []
    for j, name in enumerate(header):
        vals = [r[j] if j < len(r) else "" for r in body]
        info = {"name": name, "type": col_type(vals), "missing": sum(1 for v in vals if not v.strip()),
                "distinct": len(set(vals))}
        if info["type"] == "number":
            info["sum"] = round(sum(float(v) for v in vals if v.strip()), 6)
        formulas = sum(1 for v in vals if FORMULA.match(v) and not NUMBER.match(v.strip()))
        if formulas:
            info["formula_like"] = formulas
            warnings.append(f"column '{name}': {formulas} formula-like cell(s); treat as text, never evaluate")
        cols.append(info)
    seen, dupes = set(), 0
    for r in body:
        t = tuple(r)
        dupes += t in seen
        seen.add(t)
    out = {"rows": len(body), "columns": cols, "duplicate_rows": dupes, "delimiter": dialect.delimiter,
           "warnings": warnings, "note": "read-only profile; nothing was changed or evaluated"}
    if key is not None:
        if key not in header:
            raise ValueError(f"key column '{key}' not in header {header}")
        j = header.index(key)
        keys = [r[j] if j < len(r) else "" for r in body]
        out["key"] = {"column": key, "duplicates": len(keys) - len(set(keys)),
                      "missing": sum(1 for k in keys if not k.strip())}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate workflow contracts and profile CSV files (read-only).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("validate")
    p.add_argument("file")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("profile-csv")
    p.add_argument("file")
    p.add_argument("--key")
    p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        raw = read(args.file, MAX_BYTES if args.cmd == "validate" else MAX_CSV_BYTES)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.cmd == "profile-csv":
        try:
            out = profile_csv(raw, args.key)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    try:
        contract = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"error: invalid JSON: {exc}", file=sys.stderr)
        return 2
    errors, warnings = validate(contract)
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings,
                          "note": "structure and safety rules only; steps are never executed"}, indent=2))
    else:
        print(("OK  " if not errors else "FAIL") + f" {args.file} (steps are never executed)")
        print("\n".join([f"  error: {e}" for e in errors] + [f"  warn:  {w}" for w in warnings]))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
