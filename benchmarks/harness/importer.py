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
import shutil
from pathlib import Path

from evidence import (LIVE, safe_relative, sha256_file, validate_manifest, validate_result)

MAX_JSON = 512 * 1024
MAX_ARTIFACT = 5 * 1024 * 1024
MAX_FILES = 200
LABEL = "imported: supplied by the evaluator, not independently observed by GrokTitan"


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


def check(import_dir: Path) -> tuple[list[str], dict | None, dict | None, list[dict]]:
    """Validate an import directory. Returns (errors, manifest, result, artifact_list)."""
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
    return errs, manifest, result, arts


def import_result(import_dir: Path, results_root: Path, apply: bool = False) -> dict:
    """Validate, and with apply=True copy into results_root/imported-results/<experiment_id>/."""
    errs, manifest, result, arts = check(import_dir)
    summary = {"ok": not errs, "errors": errs, "applied": False, "artifacts": arts, "label": LABEL}
    if errs or not apply:
        return summary
    dest = results_root / "imported-results" / manifest["experiment_id"]
    if dest.exists():
        summary.update(ok=False, errors=[f"already imported: {dest.name} (results are not overwritten)"])
        return summary
    dest.mkdir(parents=True)
    stamped = {**result, "import_label": LABEL, "artifact_checksums": {a["path"]: a["sha256"] for a in arts}}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (dest / "result.json").write_text(json.dumps(stamped, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for a in arts:
        target = dest / "artifacts" / a["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(import_dir / a["path"], target)
    summary["applied"] = True
    summary["destination"] = str(dest)
    return summary
