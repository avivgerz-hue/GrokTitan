#!/usr/bin/env python3
"""Bounded, read-only inventory of a project directory.

Lists what a newcomer looks for first: manifests and lockfiles, declared
scripts (build/test/run commands as written in manifests), test locations,
configuration and CI files, entry-point *candidates*, repository instruction
files and a language breakdown by file extension.

It does not understand the architecture. File names are hints, and every
entry-point is a candidate to confirm by reading the code.

Safety properties:
- Works only under the ROOT you pass; refuses the filesystem root and your home
  directory itself.
- Never follows symbolic links (they are counted, not entered or read).
- Skips dependency, build and VCS directories, and never opens files that look
  like secrets (.env, keys, credential stores); it reports only how many it skipped.
- Reads only small manifest files (<= 256 KiB), parses them as data, and never
  executes anything. No network access, no writes.
- Bounded: at most --max-files entries and --max-depth levels; lists are capped.

Usage:
    python3 repo_inventory.py ROOT [--max-files N] [--max-depth N] [--json]
Exit code: 0 success, 2 invalid root or arguments.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "bower_components", ".venv", "venv", "env", "__pycache__",
             ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", ".nox", "dist", "build", "out", "target",
             ".next", ".nuxt", ".svelte-kit", ".turbo", ".cache", ".parcel-cache", "coverage", ".gradle",
             ".idea", "vendor", "Pods", ".terraform", "site-packages"}
SENSITIVE_DIRS = {".ssh", ".aws", ".gnupg", ".azure", ".kube", ".docker", "secrets", ".secrets"}
SENSITIVE_FILES = [".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore",
                   "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", "*.kdbx", ".npmrc", ".pypirc", ".netrc",
                   "credentials", "credentials.*", "*credentials*.json", "service-account*.json",
                   "*.tfstate", "*.tfvars", "secrets.*", ".htpasswd"]
MANIFESTS = {
    "package.json": "node", "pyproject.toml": "python", "setup.py": "python", "setup.cfg": "python",
    "requirements.txt": "python", "Pipfile": "python", "go.mod": "go", "Cargo.toml": "rust",
    "pom.xml": "java", "build.gradle": "java", "build.gradle.kts": "kotlin", "Gemfile": "ruby",
    "composer.json": "php", "pubspec.yaml": "dart", "Package.swift": "swift", "mix.exs": "elixir",
    "deno.json": "deno", "*.csproj": "dotnet", "*.sln": "dotnet",
}
LOCKFILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock", "poetry.lock",
             "Pipfile.lock", "uv.lock", "Cargo.lock", "go.sum", "Gemfile.lock", "composer.lock", "pubspec.lock"}
CONFIG_PATTERNS = ["tsconfig*.json", "vite.config.*", "next.config.*", "webpack.config.*", "rollup.config.*",
                   "babel.config.*", ".eslintrc*", "eslint.config.*", ".prettierrc*", "jest.config.*",
                   "vitest.config.*", "playwright.config.*", "cypress.config.*", "pytest.ini", "tox.ini",
                   "mypy.ini", "ruff.toml", ".flake8", "Makefile", "Dockerfile", "docker-compose*.yml",
                   "compose*.yml", "tailwind.config.*", "angular.json", "svelte.config.*", "nuxt.config.*",
                   "astro.config.*", "manage.py", "Procfile", "vercel.json", "netlify.toml", "fly.toml"]
INSTRUCTION_FILES = ["AGENTS.md", "CLAUDE.md", "README*", "CONTRIBUTING*", "ARCHITECTURE*", "SECURITY*"]
ENTRY_PATTERNS = ["main.py", "app.py", "wsgi.py", "asgi.py", "__main__.py", "cli.py", "server.py", "manage.py",
                  "index.html", "main.go", "main.rs", "lib.rs", "Program.cs",
                  "index.js", "index.ts", "index.tsx", "main.js", "main.ts", "main.tsx", "server.js", "server.ts",
                  "app.js", "app.ts", "App.tsx", "App.jsx", "App.vue", "App.svelte"]
TEST_DIR_NAMES = {"test", "tests", "__tests__", "spec", "specs", "e2e", "integration_tests"}
TEST_FILE_PATTERNS = ["test_*.py", "*_test.py", "*.test.*", "*.spec.*", "*_test.go", "*Test.java", "*_spec.rb"]
LANG_EXT = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
            ".ts": "TypeScript", ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust", ".java": "Java",
            ".kt": "Kotlin", ".rb": "Ruby", ".php": "PHP", ".cs": "C#", ".swift": "Swift", ".dart": "Dart",
            ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++", ".vue": "Vue", ".svelte": "Svelte",
            ".html": "HTML", ".css": "CSS", ".scss": "CSS", ".sql": "SQL", ".sh": "Shell", ".ex": "Elixir"}
MAX_MANIFEST_BYTES = 256 * 1024
LIST_CAP = 25


class InventoryError(ValueError):
    """Invalid root or arguments."""


def _match(name: str, patterns) -> bool:
    return any(fnmatch.fnmatch(name, p) for p in patterns)


def is_sensitive(name: str) -> bool:
    return _match(name, SENSITIVE_FILES) or _match(name.lower(), SENSITIVE_FILES)


def check_root(root: str) -> Path:
    p = Path(root).expanduser()
    if not p.exists() or not p.is_dir():
        raise InventoryError(f"root is not a directory: {root}")
    real = p.resolve()
    if real == Path(real.anchor):
        raise InventoryError("refusing to inventory the filesystem root; pass the project directory")
    try:
        if real == Path.home().resolve():
            raise InventoryError("refusing to inventory your home directory; pass the project directory")
    except RuntimeError:
        pass
    return real


def _read_small(path: Path) -> str | None:
    try:
        if path.is_symlink() or path.stat().st_size > MAX_MANIFEST_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def manifest_scripts(path: Path) -> dict[str, str]:
    """Commands declared in a manifest, as data. Nothing is executed."""
    text = _read_small(path)
    if text is None:
        return {}
    try:
        if path.name == "package.json":
            data = json.loads(text)
            scripts = data.get("scripts", {}) if isinstance(data, dict) else {}
            return {k: str(v)[:200] for k, v in scripts.items() if isinstance(k, str)} if isinstance(scripts, dict) else {}
        if path.name == "pyproject.toml" and tomllib:
            data = tomllib.loads(text)
            out = {f"script:{k}": str(v)[:200] for k, v in data.get("project", {}).get("scripts", {}).items()}
            tools = sorted(data.get("tool", {}).keys())
            if tools:
                out["tool sections"] = ", ".join(tools)[:200]
            return out
    except (json.JSONDecodeError, ValueError, AttributeError, TypeError):
        return {"error": "manifest could not be parsed"}
    return {}


def inventory(root: str, max_files: int = 5000, max_depth: int = 8) -> dict:
    if max_files < 1 or max_depth < 0:
        raise InventoryError("max-files must be >= 1 and max-depth >= 0")
    base = check_root(root)
    out = {"root": str(base), "manifests": [], "lockfiles": [], "scripts": {}, "configs": [], "ci": [],
           "instructions": [], "test_dirs": [], "test_files": 0, "entry_candidates": [], "languages": {},
           "skipped": {"symlinks": 0, "sensitive_files": 0, "sensitive_dirs": 0, "dependency_or_build_dirs": 0},
           "files_seen": 0, "truncated": False}
    stack: list[tuple[Path, int]] = [(base, 0)]
    while stack:
        current, depth = stack.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name)
        except OSError:
            continue
        for e in entries:
            if out["files_seen"] >= max_files:
                out["truncated"] = True
                stack.clear()
                break
            rel = Path(e.path).relative_to(base).as_posix()
            if e.is_symlink():
                out["skipped"]["symlinks"] += 1
                continue
            if e.is_dir(follow_symlinks=False):
                if e.name in SENSITIVE_DIRS:
                    out["skipped"]["sensitive_dirs"] += 1
                elif e.name in SKIP_DIRS or e.name.endswith(".egg-info"):
                    out["skipped"]["dependency_or_build_dirs"] += 1
                elif e.name == ".github":
                    wf = Path(e.path) / "workflows"
                    if wf.is_dir() and not wf.is_symlink():
                        out["ci"] += [f"{rel}/workflows/{f.name}" for f in sorted(wf.iterdir())
                                      if f.is_file() and not f.is_symlink()][:LIST_CAP]
                elif depth < max_depth:
                    if e.name in TEST_DIR_NAMES:
                        out["test_dirs"].append(rel)
                    stack.append((Path(e.path), depth + 1))
                continue
            if not e.is_file(follow_symlinks=False):
                continue
            out["files_seen"] += 1
            name = e.name
            if is_sensitive(name):
                out["skipped"]["sensitive_files"] += 1
                continue
            eco = next((v for k, v in MANIFESTS.items() if fnmatch.fnmatch(name, k)), None)
            if eco:
                out["manifests"].append({"path": rel, "ecosystem": eco})
                scripts = manifest_scripts(Path(e.path))
                if scripts:
                    out["scripts"][rel] = scripts
            if name in LOCKFILES:
                out["lockfiles"].append(rel)
            if _match(name, CONFIG_PATTERNS):
                out["configs"].append(rel)
            if _match(name, INSTRUCTION_FILES) and depth <= 1:
                out["instructions"].append(rel)
            if name in (".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", ".travis.yml"):
                out["ci"].append(rel)
            if _match(name, TEST_FILE_PATTERNS):
                out["test_files"] += 1
            if name in ENTRY_PATTERNS and depth <= 3:
                out["entry_candidates"].append(rel)
            lang = LANG_EXT.get(Path(name).suffix.lower())
            if lang:
                out["languages"][lang] = out["languages"].get(lang, 0) + 1
    for key in ("manifests", "lockfiles", "configs", "ci", "instructions", "test_dirs", "entry_candidates"):
        if len(out[key]) > LIST_CAP:
            out[key] = out[key][:LIST_CAP] + [f"... {len(out[key]) - LIST_CAP} more"]
    out["languages"] = dict(sorted(out["languages"].items(), key=lambda kv: -kv[1]))
    out["note"] = ("Inventory from file names and manifest data only. Entry points are candidates; confirm by "
                   "reading code. Commands are listed as written in manifests and were not run.")
    return out


def render(inv: dict) -> str:
    lines = [f"Inventory: {inv['root']}  ({inv['files_seen']} files scanned{', TRUNCATED' if inv['truncated'] else ''})"]
    if inv["languages"]:
        lines.append("Languages (files): " + ", ".join(f"{k} {v}" for k, v in list(inv["languages"].items())[:8]))
    for key, label in (("manifests", "Manifests"), ("lockfiles", "Lockfiles"), ("instructions", "Instruction/README files"),
                       ("configs", "Config"), ("ci", "CI"), ("test_dirs", "Test dirs"),
                       ("entry_candidates", "Entry-point candidates")):
        items = inv[key]
        if items:
            shown = [i["path"] + f" ({i['ecosystem']})" if isinstance(i, dict) else i for i in items]
            lines.append(f"{label}: " + ", ".join(shown))
    lines.append(f"Test files (by name pattern): {inv['test_files']}")
    for path, scripts in inv["scripts"].items():
        lines.append(f"Declared in {path}: " + "; ".join(f"{k} = {v}" for k, v in list(scripts.items())[:12]))
    sk = inv["skipped"]
    lines.append(f"Skipped: {sk['dependency_or_build_dirs']} dependency/build dirs, {sk['symlinks']} symlinks "
                 f"(not followed), {sk['sensitive_files']} sensitive files and {sk['sensitive_dirs']} sensitive dirs (not read)")
    lines.append(f"Note: {inv['note']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bounded read-only project inventory.")
    parser.add_argument("root")
    parser.add_argument("--max-files", type=int, default=5000)
    parser.add_argument("--max-depth", type=int, default=8)
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        inv = inventory(args.root, args.max_files, args.max_depth)
    except InventoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(inv, indent=2) if args.json else render(inv))
    return 0


if __name__ == "__main__":
    sys.exit(main())
