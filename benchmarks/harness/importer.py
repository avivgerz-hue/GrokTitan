"""Import a manually supplied result directory into benchmarks/results/imported-results/.

Input layout (all local files):
    IMPORT_DIR/manifest.json    experiment manifest (groktitan-experiment/1)
    IMPORT_DIR/result.json      result record (groktitan-result/1)
    IMPORT_DIR/artifacts/...    optional files listed in result.json "artifacts"

Nothing is executed. Paths are checked, symlinks and oversized files are refused, and
the imported record is labelled as supplied by the evaluator: GrokTitan did not observe
the run. Preview by default; copying needs apply=True.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from evidence import (LIVE, safe_relative, sha256_file, validate_manifest, validate_result)

MAX_JSON = 512 * 1024
MAX_ARTIFACT = 5 * 1024 * 1024
MAX_FILES = 200
LABEL = "imported: supplied by the evaluator, not independently observed by GrokTitan"

# Contributor evidence quality. Imports can only ever reach the first two tiers automatically; the others
# need a maintainer to rerun trusted checks or an independent evaluator, recorded in a review, not here.
TIERS = ("self-reported", "artifact-supported", "deterministically-rechecked", "independently-reproduced", "live-comparative")
TEXT_SUFFIXES = {".txt", ".md", ".json", ".html", ".css", ".js", ".mjs", ".py", ".log", ".csv", ".yml", ".yaml", ".toml", ".svg"}
SECRET_PATTERNS = (  # heuristic, incomplete by nature: a clean scan does not prove an artifact is safe to share
    ("API key", re.compile(r"\b(?:sk|xai|pk|rk)-[A-Za-z0-9_-]{20,}")), ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")), ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer token", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}")),
    ("JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("authorization header", re.compile(r"(?i)\bauthorization\s*:\s*(?:basic|bearer|token)\s+[^\s]{8,}")),
    ("session cookie", re.compile(r"(?i)\b(?:set-)?cookie\s*:\s*[^\s=;]+=[^\s;]{12,}")),
    ("credentials in a URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]{4,}@")),
    ("secret on a command line", re.compile(r"(?i)--(?:password|passwd|token|api-key|secret)(?:=|\s+)[^\s-][^\s]{5,}")),
    ("secret assignment", re.compile(
        r"(?i)(?<![A-Za-z0-9_.-])[A-Za-z0-9_.-]{0,40}?(?:password|passwd|secret|api[_-]?key|access[_-]?key|token|credential)"
        r"[A-Za-z0-9_.-]{0,40}[\"']?[ \t]{0,4}[:=][ \t]{0,4}['\"]?([^\s'\",;]{8,})")))
PERSONAL_PATTERNS = (("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
                     ("home directory path", re.compile(r"(?:/home/[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._-]+|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+)")))
TRANSCRIPT_NAME = re.compile(r"(?i)(transcript|conversation|chat[-_ ]?log|session[-_ ]?log)")
MAX_SCAN = MAX_ARTIFACT      # every artifact that may be imported is also scanned


def _is_secret_like(kind: str, m: "re.Match") -> bool:
    if kind != "secret assignment":
        return True
    value = m.group(1)
    return any(c.isalpha() for c in value) and value.lower() not in ("null", "none", "true", "false", "redacted", "undefined")


def scan_text(name: str, text: str) -> tuple[list[str], list[str]]:
    """(errors, warnings) for one file's text. Never echoes the matched value, only its kind and line."""
    errs, warns = [], []
    for n, line in enumerate(text.splitlines(), start=1):
        for chunk in _windows(line):
            for kind, rx in SECRET_PATTERNS:
                m = rx.search(chunk)
                if m and _is_secret_like(kind, m):
                    msg = f"{name}:{n}: looks like a {kind}; remove or redact it before importing"
                    if msg not in errs:
                        errs.append(msg)
            for kind, rx in PERSONAL_PATTERNS:
                if rx.search(chunk):
                    msg = f"{name}:{n}: contains an {kind}; redact it unless it is needed"
                    if msg not in warns:
                        warns.append(msg)
    return errs, warns


WINDOW, OVERLAP = 2048, 256


def _windows(line: str):
    """Scan very long lines (minified JSON, logs) in overlapping windows so no pattern can be forced into long backtracking."""
    if len(line) <= WINDOW:
        yield line
        return
    for i in range(0, len(line), WINDOW - OVERLAP):
        yield line[i:i + WINDOW]


def _decode(data: bytes) -> tuple[str | None, str]:
    """Text for scanning, or (None, reason) when the content cannot be read as text."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace"), ""
    if b"\x00" in data[:8192]:
        return None, "binary content"
    return data.decode("utf-8", errors="replace"), ""


def scan_import(import_dir: Path, files: list[str]) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    for rel in files:
        p = import_dir / rel
        if TRANSCRIPT_NAME.search(Path(rel).name):
            warns.append(f"{rel}: the name suggests a conversation transcript; complete private transcripts must not be imported")
        if not p.is_file() or p.is_symlink():
            continue
        if p.stat().st_size > MAX_SCAN:
            warns.append(f"{rel}: NOT SCANNED (larger than {MAX_SCAN} bytes); review it yourself")
            continue
        text, why = _decode(p.read_bytes())
        if text is None:
            warns.append(f"{rel}: NOT SCANNED ({why}); review it yourself")
            continue
        e, w = scan_text(rel, text)
        errs += e
        warns += w
    return errs, warns


def quality_tier(result: dict, artifacts: list[dict]) -> dict:
    """Automatic tier: self-reported without artifacts, artifact-supported with them. Higher tiers are never assigned here."""
    tier = "artifact-supported" if artifacts else "self-reported"
    return {"tier": tier, "basis": ("artifacts present and checksummed; contents not independently verified" if artifacts
                                    else "no artifacts supplied: the outcome is the contributor's statement"),
            "higher_tiers": "deterministically-rechecked, independently-reproduced and live-comparative need a maintainer review, not an import"}


def benchmark_errors(manifest: dict, catalog: dict, lock: dict) -> list[str]:
    """The manifest must describe the current trusted benchmark: id, version and recorded digests."""
    errs = []
    b = next((x for x in catalog.get("benchmarks", []) if x["id"] == manifest.get("benchmark_id")), None)
    if b is None:
        return [f"benchmark {manifest.get('benchmark_id')!r} is not in the catalog"]
    if manifest.get("benchmark_version") != b["version"]:
        errs.append(f"benchmark_version {manifest.get('benchmark_version')!r} differs from the catalog ({b['version']!r}); "
                    "compare only results of the same version")
    locked = lock.get("benchmarks", {}).get(b["id"], {})
    for field, key in (("prompt_sha256", "prompt_sha256"), ("fixture_sha256", "fixture_sha256")):
        have, want = manifest.get(field), locked.get(key)
        if have is not None and want is not None and have != want:
            errs.append(f"{field} does not match the locked benchmark materials: the run used different files")
        if field == "prompt_sha256" and have is None:
            errs.append("prompt_sha256 is required for an import so the shared prompt can be checked")
    return errs


def measurement_errors(manifest: dict, result: dict) -> list[str]:
    avail = manifest.get("measurement_availability") or {}
    return [f"measurements.{k} has a value but the manifest says it is {avail[k]}"
            for k, v in (result.get("measurements") or {}).items() if v is not None and avail.get(k) in ("unavailable", "not_measured")]


def _read_json(path: Path, errs: list[str]):
    if path.is_symlink():
        errs.append(f"{path.name} is a symlink")
        return None
    try:
        if path.stat().st_size > MAX_JSON:
            errs.append(f"{path.name} is larger than {MAX_JSON} bytes")
            return None
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errs.append(f"{path.name}: cannot read as JSON ({exc})")
        return None


def check(import_dir: Path, verify_benchmark: bool = False) -> tuple[list[str], dict | None, dict | None, list[dict]]:
    """Validate an import directory. Returns (errors, manifest, result, artifact_list).

    verify_benchmark=True also checks id, version and digests against the trusted catalog and lock (the CLI does)."""
    errs: list[str] = []
    if not import_dir.is_dir() or import_dir.is_symlink():
        return [f"not a plain directory: {import_dir}"], None, None, []
    manifest = _read_json(import_dir / "manifest.json", errs)
    result = _read_json(import_dir / "result.json", errs)
    arts: list[dict] = []
    if manifest is None or result is None:
        return errs, manifest, result, arts
    errs += [f"manifest: {e}" for e in validate_manifest(manifest)]
    errs += [f"result: {e}" for e in validate_result(result)]
    if manifest.get("experiment_id") != result.get("experiment_id"):
        errs.append("manifest and result have different experiment_id")
    for k in ("benchmark_id", "benchmark_version", "arm", "evidence_category", "synthetic"):
        if manifest.get(k) != result.get(k):
            errs.append(f"manifest and result disagree on {k}")
    if result.get("synthetic") is True:
        errs.append("synthetic records are demonstrations; they are not imported as results")
    if result.get("evidence_category") not in LIVE:
        errs.append("imports are for live evidence (category E or F); local measurements are produced by the tools")
    if result.get("provenance") != "imported":
        errs.append("result provenance must be 'imported'")
    declared = result.get("artifacts") or []
    if len(declared) > MAX_FILES:
        errs.append(f"more than {MAX_FILES} artifacts")
    for rel in declared[:MAX_FILES]:
        if not safe_relative(rel):
            continue  # already reported by validate_result
        p = import_dir / rel
        inside = [import_dir.joinpath(*Path(rel).parts[:i + 1]) for i in range(len(Path(rel).parts))]
        if any(part.is_symlink() for part in inside):
            errs.append(f"artifact is or is inside a symlink: {rel}")
        elif not p.is_file():
            errs.append(f"artifact not found: {rel}")
        elif p.stat().st_size > MAX_ARTIFACT:
            errs.append(f"artifact larger than {MAX_ARTIFACT} bytes: {rel}")
        else:
            arts.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    errs += measurement_errors(manifest, result)
    if verify_benchmark:
        import integrity
        errs += benchmark_errors(manifest, integrity.load_catalog(), json.loads(integrity.LOCK.read_text(encoding="utf-8")))
    return errs, manifest, result, arts


def import_result(import_dir: Path, results_root: Path, apply: bool = False, verify_benchmark: bool = False) -> dict:
    """Validate, and with apply=True copy into results_root/imported-results/<experiment_id>/."""
    errs, manifest, result, arts = check(import_dir, verify_benchmark)
    scanned = [a["path"] for a in arts] + [n for n in ("manifest.json", "result.json") if (import_dir / n).is_file()]
    secret_errs, warnings = scan_import(import_dir, scanned) if not import_dir.is_symlink() and import_dir.is_dir() else ([], [])
    errs = errs + secret_errs
    summary = {"ok": not errs, "errors": errs, "warnings": warnings, "applied": False, "artifacts": arts, "label": LABEL,
               "contributor_reported": True, "evidence_quality": quality_tier(result or {}, arts)}
    if errs or not apply:
        return summary
    dest = results_root / "imported-results" / manifest["experiment_id"]
    if dest.exists():
        summary.update(ok=False, errors=[f"already imported: {dest.name} (results are not overwritten)"])
        return summary
    dest.mkdir(parents=True)
    stamped = {**result, "import_label": LABEL, "artifact_checksums": {a["path"]: a["sha256"] for a in arts},
               "contributor_reported": True, "evidence_quality": summary["evidence_quality"]["tier"]}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (dest / "result.json").write_text(json.dumps(stamped, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for a in arts:
        target = dest / "artifacts" / a["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(import_dir / a["path"], target)
    summary["applied"] = True
    summary["destination"] = str(dest)
    return summary
