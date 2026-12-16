#!/usr/bin/env python3
"""Bounded, read-only static map of a project and change-impact discovery.

Goes one step beyond `repo_inventory.py`: it parses Python files with the
standard-library `ast` module (never importing or running them) and scans
JavaScript/TypeScript with regular expressions, to report entry points,
module-to-module imports, dependency declarations versus imports, which tests
reach which sources, and, for `--impact`, which files may be affected by a change.

What it can and cannot tell you
- Python imports are read from the syntax tree, so they are reliable for plain
  `import` and `from ... import` statements. Dynamic imports (`importlib`,
  `__import__`), plugins, string-based registries and generated code are not seen.
- JavaScript and TypeScript imports are found with patterns. That is approximate:
  aliases (tsconfig paths, bundler aliases), barrel files and template-string
  imports are not resolved, and comments or strings can produce false matches.
- Other languages are counted only. Nothing here understands the architecture.
- "No dependents found" is NOT proof that nothing depends on a file.

Safety: works only under ROOT (refuses the filesystem root and your home folder);
never follows symlinks; skips dependency/build/VCS directories and secret-looking
files; reads files up to 256 KiB; executes nothing; no network; writes nothing.
Output is bounded by --max-files and --max-items.

Usage:
    python3 repo_map.py ROOT [--max-files N] [--max-items N] [--json]
    python3 repo_map.py ROOT --impact PATH [PATH ...] [--depth N] [--max-items N] [--json]
Exit code: 0 success, 2 invalid root, arguments or impact path.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repo_inventory as ri  # noqa: E402

PY = ".py"
JS_EXT = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx")
MAX_SOURCE_BYTES = 256 * 1024
DEFAULT_ITEMS = 25
JS_IMPORT = re.compile(
    r"""(?:^|[;\s])(?:import\s+(?:[\w*\s{},$]+\s+from\s+)?|export\s+(?:[\w*\s{},$]+\s+)?from\s+)['"]([^'"\n]+)['"]"""
    r"""|require\(\s*['"]([^'"\n]+)['"]\s*\)|import\(\s*['"]([^'"\n]+)['"]\s*\)""", re.M)
STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}
LIMITATIONS = [
    "Static analysis only; nothing was imported or executed.",
    "Python: dynamic imports, plugin registries, string-based lookups and generated code are not seen.",
    "JavaScript/TypeScript: imports are found with patterns and are approximate; path aliases and barrel "
    "re-exports are not resolved.",
    "Other languages are counted by extension and not analysed.",
    "Test-to-source links come from imports and file-name conventions; absence of a link is not proof of no coverage.",
    "A missing dependent is not proof that nothing depends on a file; read the code before relying on this map.",
]


class MapError(ValueError):
    """Invalid root, arguments or impact path."""


def _read(path: Path) -> str | None:
    try:
        if path.is_symlink() or path.stat().st_size > MAX_SOURCE_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def collect_files(base: Path, max_files: int) -> tuple[list[str], dict]:
    """Relative POSIX paths of non-sensitive regular files, bounded and sorted."""
    files: list[str] = []
    info = {"truncated": False, "symlinks": 0, "sensitive_skipped": 0, "dirs_skipped": 0}
    stack = [base]
    while stack:
        cur = stack.pop()
        try:
            entries = sorted(os.scandir(cur), key=lambda e: e.name)
        except OSError:
            continue
        for e in entries:
            if len(files) >= max_files:
                info["truncated"] = True
                stack.clear()
                break
            if e.is_symlink():
                info["symlinks"] += 1
            elif e.is_dir(follow_symlinks=False):
                if e.name in ri.SENSITIVE_DIRS or e.name in ri.SKIP_DIRS or e.name.endswith(".egg-info"):
                    info["dirs_skipped"] += 1
                else:
                    stack.append(Path(e.path))
            elif e.is_file(follow_symlinks=False):
                if ri.is_sensitive(e.name):
                    info["sensitive_skipped"] += 1
                else:
                    files.append(Path(e.path).relative_to(base).as_posix())
    return sorted(files), info


def _python_facts(text: str) -> dict | None:
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    imports: list[tuple[int, str | None, list[str]]] = []  # (level, module, names)
    public: list[str] = []
    main_guard = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports += [(0, a.name, []) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            imports.append((node.level, node.module, [a.name for a in node.names]))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not node.name.startswith("_"):
            public.append(node.name)
        elif isinstance(node, ast.If):
            t = node.test
            if isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and t.left.id == "__name__":
                main_guard = True
    return {"imports": imports, "public": sorted(set(public))[:30], "main_guard": main_guard}


def _js_specs(text: str) -> list[str]:
    return [next(g for g in m.groups() if g) for m in JS_IMPORT.finditer(text)]


class Project:
    def __init__(self, root: str, max_files: int = 5000):
        if max_files < 1:
            raise MapError("max-files must be >= 1")
        try:
            self.base = ri.check_root(root)
        except ri.InventoryError as exc:
            raise MapError(str(exc)) from exc
        self.files, self.walk_info = collect_files(self.base, max_files)
        self.fileset = set(self.files)
        self.facts: dict[str, dict] = {}
        self.unparsed: list[str] = []
        self.edges: dict[str, set[str]] = {}      # importer -> internal files
        self.external: dict[str, set[str]] = {}   # language -> external package names
        self.unresolved_relative: list[str] = []
        self.heuristic_edges = 0
        stems: dict[str, list[str]] = {}
        for f in self.files:
            if f.endswith(PY) and Path(f).name != "__init__.py":
                stems.setdefault(Path(f).stem, []).append(f)
        self.unique_stem = {k: v[0] for k, v in stems.items() if len(v) == 1}
        self._analyse()

    # -- import resolution -------------------------------------------------
    def _py_candidates(self, dotted: str, start_dirs: list[str]) -> str | None:
        parts = dotted.split(".")
        for d in start_dirs:
            prefix = (d + "/" if d else "")
            for cand in (prefix + "/".join(parts) + ".py", prefix + "/".join(parts) + "/__init__.py"):
                if cand in self.fileset:
                    return cand
        return None

    def _py_search_dirs(self, rel: str) -> list[str]:
        dirs, d = [], str(Path(rel).parent.as_posix())
        d = "" if d == "." else d
        while True:
            dirs.append(d)
            if not d:
                break
            d = str(Path(d).parent.as_posix())
            d = "" if d == "." else d
        extra = [x for x in ("src", "lib") if any(f.startswith(x + "/") for f in self.fileset)]
        return dirs + extra

    def _resolve_py(self, rel: str, level: int, module: str | None, names: list[str]) -> tuple[set[str], str | None]:
        found: set[str] = set()
        if level:
            base = Path(rel).parent
            for _ in range(level - 1):
                base = base.parent
            start = "" if str(base) == "." else base.as_posix()
            dotted = module or ""
            if dotted:
                hit = self._py_candidates(dotted, [start])
                if hit:
                    found.add(hit)
            for n in names:
                sub = ".".join(x for x in (dotted, n) if x)
                hit = self._py_candidates(sub, [start])
                if hit:
                    found.add(hit)
            if not found:
                self.unresolved_relative.append(rel)
            return found, None
        assert module is not None
        dirs = self._py_search_dirs(rel)
        hit = self._py_candidates(module, dirs)
        if hit:
            found.add(hit)
        for n in names:
            sub = self._py_candidates(f"{module}.{n}", dirs)
            if sub:
                found.add(sub)
        if found:
            return found, None
        top = module.split(".")[0]
        if top in STDLIB:
            return set(), None
        guess = self.unique_stem.get(top)  # sys.path-style import of a script-layout project; labelled a guess
        if guess and guess != rel:
            self.heuristic_edges += 1
            return {guess}, None
        return set(), top

    def _resolve_js(self, rel: str, spec: str) -> tuple[str | None, str | None]:
        if spec.startswith("."):
            base = (Path(rel).parent / spec)
            norm = os.path.normpath(base.as_posix()).replace("\\", "/")
            if norm.startswith(".."):
                return None, None
            cands = [norm] + [norm + e for e in JS_EXT] + [f"{norm}/index{e}" for e in JS_EXT]
            for c in cands:
                if c in self.fileset and Path(c).suffix in JS_EXT:
                    return c, None
            return None, None
        if spec.startswith("node:"):
            return None, None
        pkg = "/".join(spec.split("/")[:2]) if spec.startswith("@") else spec.split("/")[0]
        return None, pkg

    def _analyse(self) -> None:
        for rel in self.files:
            suffix = Path(rel).suffix.lower()
            if suffix not in (PY, *JS_EXT):
                continue
            text = _read(self.base / rel)
            if text is None:
                self.unparsed.append(rel)
                continue
            if suffix == PY:
                facts = _python_facts(text)
                if facts is None:
                    self.unparsed.append(rel)
                    continue
                self.facts[rel] = {"language": "Python", **facts}
                for level, module, names in facts["imports"]:
                    if module is None and not level:
                        continue
                    found, ext = self._resolve_py(rel, level, module, names)
                    self.edges.setdefault(rel, set()).update(f for f in found if f != rel)
                    if ext:
                        self.external.setdefault("Python", set()).add(ext)
            else:
                specs = _js_specs(text)
                self.facts[rel] = {"language": "TypeScript" if suffix in (".ts", ".tsx") else "JavaScript",
                                   "imports": [], "public": [], "main_guard": False}
                for spec in specs:
                    internal, ext = self._resolve_js(rel, spec)
                    if internal and internal != rel:
                        self.edges.setdefault(rel, set()).add(internal)
                    if ext:
                        self.external.setdefault("JavaScript/TypeScript", set()).add(ext)

    # -- derived views -------------------------------------------------------
    def importers(self) -> dict[str, set[str]]:
        rev: dict[str, set[str]] = {}
        for src, targets in self.edges.items():
            for t in targets:
                rev.setdefault(t, set()).add(src)
        return rev

    def is_test(self, rel: str) -> bool:
        name = Path(rel).name
        parts = set(Path(rel).parts[:-1])
        return ri._match(name, ri.TEST_FILE_PATTERNS) or bool(parts & ri.TEST_DIR_NAMES)

    def name_matches(self, test_rel: str) -> list[str]:
        stem = Path(test_rel).name
        stem = re.sub(r"^test_|_test(?=\.)|\.(test|spec)(?=\.)|_spec(?=\.)", "", stem)
        stem = Path(stem).stem
        return sorted(f for f in self.facts if not self.is_test(f) and Path(f).stem == stem)

    def test_links(self) -> dict[str, dict]:
        out = {}
        for rel in sorted(self.facts):
            if not self.is_test(rel):
                continue
            via_import = sorted(t for t in self.edges.get(rel, set()) if not self.is_test(t))
            via_name = [m for m in self.name_matches(rel) if m not in via_import]
            if via_import or via_name:
                out[rel] = {"imports": via_import, "name_match": via_name}
            else:
                out[rel] = {"imports": [], "name_match": []}
        return out

    def entry_points(self) -> list[dict]:
        eps: list[dict] = []
        for rel in sorted(self.facts):
            if self.facts[rel].get("main_guard") and not self.is_test(rel):
                eps.append({"path": rel, "why": "has an `if __name__ == \"__main__\"` guard"})
        for rel in self.files:
            if Path(rel).name == "package.json":
                text = _read(self.base / rel)
                try:
                    data = json.loads(text or "")
                except (json.JSONDecodeError, ValueError):
                    continue
                if isinstance(data, dict):
                    for key in ("main", "module", "bin"):
                        val = data.get(key)
                        vals = list(val.values()) if isinstance(val, dict) else [val]
                        for v in vals:
                            if isinstance(v, str):
                                path = os.path.normpath((Path(rel).parent / v).as_posix()).replace("\\", "/")
                                eps.append({"path": path, "why": f"package.json `{key}`", "exists": path in self.fileset})
        for rel in self.files:
            if ri._match(Path(rel).name, ri.ENTRY_PATTERNS) and len(Path(rel).parts) <= 4:
                if not any(e["path"] == rel for e in eps):
                    eps.append({"path": rel, "why": "conventional entry-point name (candidate)"})
        return eps

    def declared_dependencies(self) -> dict[str, list[str]]:
        declared: dict[str, set[str]] = {}
        for rel in self.files:
            name = Path(rel).name
            text = None
            if name in ("requirements.txt", "pyproject.toml", "package.json") and len(Path(rel).parts) <= 3:
                text = _read(self.base / rel)
            if text is None:
                continue
            if name == "requirements.txt":
                for line in text.splitlines():
                    m = re.match(r"^\s*([A-Za-z0-9_.\-]+)", line)
                    if m and not line.lstrip().startswith(("#", "-")):
                        declared.setdefault("Python", set()).add(m.group(1).lower())
            elif name == "pyproject.toml" and ri.tomllib:
                try:
                    data = ri.tomllib.loads(text)
                except ValueError:
                    continue
                for dep in data.get("project", {}).get("dependencies", []) if isinstance(data.get("project"), dict) else []:
                    m = re.match(r"^\s*([A-Za-z0-9_.\-]+)", str(dep))
                    if m:
                        declared.setdefault("Python", set()).add(m.group(1).lower())
            elif name == "package.json":
                try:
                    data = json.loads(text)
                except ValueError:
                    continue
                if isinstance(data, dict):
                    for key in ("dependencies", "devDependencies", "peerDependencies"):
                        if isinstance(data.get(key), dict):
                            declared.setdefault("JavaScript/TypeScript", set()).update(data[key])
        return {k: sorted(v) for k, v in declared.items()}

    def conventions(self) -> list[str]:
        out = []
        py = [f for f in self.facts if self.facts[f]["language"] == "Python" and not self.is_test(f)]
        if py:
            snake = sum(1 for f in py if re.fullmatch(r"[a-z0-9_]+\.py", Path(f).name))
            out.append(f"Python modules: {snake}/{len(py)} file names are snake_case")
        tests = [f for f in self.facts if self.is_test(f)]
        if tests:
            pats = {"test_*.py": 0, "*_test.py": 0, "*.test.*": 0, "*.spec.*": 0}
            for t in tests:
                for p in pats:
                    if fnmatch.fnmatch(Path(t).name, p):
                        pats[p] += 1
            top = [f"{p} ({n})" for p, n in sorted(pats.items(), key=lambda kv: -kv[1]) if n]
            if top:
                out.append("Test file naming: " + ", ".join(top))
            dirs = sorted({str(Path(t).parent.as_posix()) for t in tests})[:5]
            out.append("Test locations: " + ", ".join(dirs))
        if any(f.startswith("src/") for f in self.fileset):
            out.append("Has a `src/` directory")
        return out

    def configs(self) -> list[str]:
        return [f for f in self.files if ri._match(Path(f).name, ri.CONFIG_PATTERNS) and len(Path(f).parts) <= 4]


def _cap(items: list, n: int) -> list:
    return items[:n] + ([f"... {len(items) - n} more"] if len(items) > n else [])


def build_map(root: str, max_files: int = 5000, max_items: int = DEFAULT_ITEMS) -> dict:
    if max_items < 1:
        raise MapError("max-items must be >= 1")
    p = Project(root, max_files)
    rev = p.importers()
    langs: dict[str, int] = {}
    for f in p.facts.values():
        langs[f["language"]] = langs.get(f["language"], 0) + 1
    other = {}
    for rel in p.files:
        lang = ri.LANG_EXT.get(Path(rel).suffix.lower())
        if lang and Path(rel).suffix.lower() != PY and Path(rel).suffix.lower() not in JS_EXT:
            other[lang] = other.get(lang, 0) + 1
    modules = []
    for rel in sorted(p.facts, key=lambda r: (-len(rev.get(r, ())), r)):
        if p.is_test(rel):
            continue
        modules.append({"path": rel, "language": p.facts[rel]["language"],
                        "imports_internal": sorted(p.edges.get(rel, set()))[:10],
                        "imported_by": len(rev.get(rel, ())), "public": p.facts[rel]["public"][:12]})
    declared = p.declared_dependencies()
    undeclared = []
    if "Python" in p.external:
        known = set(declared.get("Python", []))
        norm = {k.replace("-", "_") for k in known}
        undeclared = sorted(x for x in p.external["Python"] if x.lower() not in norm and x.lower() not in known)
    links = p.test_links()
    return {
        "root": str(p.base), "files_scanned": len(p.files), "truncated": p.walk_info["truncated"],
        "project": {"manifests": [f for f in p.files if any(fnmatch.fnmatch(Path(f).name, m) for m in ri.MANIFESTS)
                                   and len(Path(f).parts) <= 4][:10]},
        "heuristic_python_links": p.heuristic_edges,
        "heuristic_note": "Python imports that matched no path were linked to the only project file with that "
                          "name (script-style sys.path layouts). These links are guesses.",
        "analysed_languages": langs, "counted_only_languages": other,
        "entry_points": _cap(p.entry_points(), max_items),
        "modules": _cap(modules, max_items),
        "dependencies": {"declared": declared,
                         "imported_external": {k: _cap(sorted(v), max_items) for k, v in p.external.items()},
                         "python_imports_not_declared_hint": _cap(undeclared, max_items),
                         "hint_note": "Import names can differ from package names, so treat this as a prompt to check."},
        "tests": {"test_files": len(links), "linked": sum(1 for v in links.values() if v["imports"] or v["name_match"]),
                  "unlinked": _cap([t for t, v in links.items() if not (v["imports"] or v["name_match"])], max_items),
                  "sample": _cap([{"test": t, **v} for t, v in list(links.items())], max_items)},
        "configuration": _cap(p.configs(), max_items),
        "conventions": p.conventions(),
        "unparsed": _cap(sorted(p.unparsed), max_items),
        "skipped": {k: v for k, v in p.walk_info.items() if k != "truncated"},
        "limitations": LIMITATIONS,
    }


def impact(root: str, targets: list[str], depth: int = 2, max_items: int = DEFAULT_ITEMS, max_files: int = 5000) -> dict:
    if depth < 1 or depth > 5:
        raise MapError("depth must be between 1 and 5")
    p = Project(root, max_files)
    rev = p.importers()
    results = []
    for t in targets:
        raw = Path(t)
        full = (p.base / raw) if not raw.is_absolute() else raw
        try:
            rel = full.resolve().relative_to(p.base).as_posix()
        except (ValueError, OSError):
            raise MapError(f"impact path is outside the project root: {t}") from None
        if full.is_symlink() or rel not in p.fileset:
            raise MapError(f"impact path is not a known project file (missing, symlink or skipped): {t}")
        direct = sorted(rev.get(rel, set()))
        seen, frontier, layers = {rel}, {rel}, []
        for _ in range(depth):
            nxt = set()
            for f in frontier:
                nxt |= rev.get(f, set())
            nxt -= seen
            if not nxt:
                break
            layers.append(sorted(nxt))
            seen |= nxt
            frontier = nxt
        affected = [f for layer in layers for f in layer]
        tests = sorted({a for a in affected + [rel] if p.is_test(a)} |
                       {t_ for t_, v in p.test_links().items() if rel in v["imports"] or rel in v["name_match"]
                        or any(a in v["imports"] for a in affected)})
        stem = Path(rel).stem
        mentions = []
        if len(stem) >= 3:
            for f in p.files:
                if f == rel or Path(f).suffix.lower() in (PY, *JS_EXT) or not (
                        ri._match(Path(f).name, ri.CONFIG_PATTERNS) or Path(f).suffix.lower() in (".json", ".toml", ".yml", ".yaml", ".md", ".ini", ".cfg")):
                    continue
                text = _read(p.base / f)
                if text and Path(rel).name in text:
                    mentions.append(f)
        facts = p.facts.get(rel, {})
        notes = []
        if not facts:
            notes.append("File type is not analysed; relationships below come only from name mentions.")
        if rel in p.unparsed:
            notes.append("This file could not be parsed.")
        if facts.get("public"):
            notes.append("Defines public names; changing their signatures can affect callers the map cannot see.")
        if not direct and facts:
            notes.append("No static importers found. That does not prove nothing uses it (dynamic loading, "
                         "entry point, external consumers).")
        results.append({"target": rel, "language": facts.get("language", "not analysed"),
                        "public_names": facts.get("public", [])[:15],
                        "direct_importers": _cap([f for f in direct], max_items),
                        "indirect_by_layer": [_cap(layer, max_items) for layer in layers],
                        "related_tests": _cap([x for x in tests if x != rel], max_items),
                        "config_or_doc_mentions": _cap(sorted(mentions), max_items),
                        "is_entry_point": any(e["path"] == rel for e in p.entry_points()),
                        "notes": notes})
    return {"root": str(p.base), "depth": depth, "impact": results, "limitations": LIMITATIONS}


def render_map(m: dict) -> str:
    lines = [f"Repository map: {m['root']}  ({m['files_scanned']} files{', TRUNCATED' if m['truncated'] else ''})"]
    lines.append("Analysed: " + (", ".join(f"{k} {v}" for k, v in m["analysed_languages"].items()) or "none")
                 + ("; counted only: " + ", ".join(f"{k} {v}" for k, v in m["counted_only_languages"].items())
                    if m["counted_only_languages"] else ""))
    if m["project"]["manifests"]:
        lines.append("Manifests: " + ", ".join(m["project"]["manifests"]))
    lines.append("Entry points: " + ("; ".join(f"{e['path']} ({e['why']})" if isinstance(e, dict) else e
                                              for e in m["entry_points"]) or "none found"))
    lines.append("Modules (most imported first):")
    for mod in m["modules"]:
        if isinstance(mod, str):
            lines.append("  " + mod)
        else:
            lines.append(f"  {mod['path']}  imported by {mod['imported_by']}; imports {len(mod['imports_internal'])}"
                         + (f"; public: {', '.join(mod['public'][:6])}" if mod["public"] else ""))
    d = m["dependencies"]
    if d["declared"]:
        lines.append("Declared dependencies: " + "; ".join(f"{k}: {', '.join(v[:12])}" for k, v in d["declared"].items()))
    if d["python_imports_not_declared_hint"]:
        lines.append("Python imports with no declared match (check): " + ", ".join(
            str(x) for x in d["python_imports_not_declared_hint"]))
    t = m["tests"]
    lines.append(f"Tests: {t['test_files']} test files, {t['linked']} linked to a source file")
    if m["configuration"]:
        lines.append("Configuration: " + ", ".join(m["configuration"]))
    lines += ["Conventions: " + c for c in m["conventions"]]
    if m["unparsed"]:
        lines.append("Could not parse: " + ", ".join(m["unparsed"]))
    lines.append("Limitations: " + " ".join(m["limitations"][:2]) + " (see --json for all)")
    return "\n".join(lines)


def render_impact(r: dict) -> str:
    lines = [f"Change impact under {r['root']} (static, depth {r['depth']}; incomplete by nature)"]
    for x in r["impact"]:
        lines.append(f"- {x['target']} [{x['language']}]" + (" (entry point)" if x["is_entry_point"] else ""))
        lines.append("  direct importers: " + (", ".join(x["direct_importers"]) or "none found"))
        for i, layer in enumerate(x["indirect_by_layer"][1:], 2):
            lines.append(f"  layer {i}: " + ", ".join(layer))
        lines.append("  related tests: " + (", ".join(x["related_tests"]) or "none found"))
        if x["config_or_doc_mentions"]:
            lines.append("  config/doc mentions: " + ", ".join(x["config_or_doc_mentions"]))
        lines += ["  note: " + n for n in x["notes"]]
    lines.append("Limitations: " + r["limitations"][-1])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Bounded static repository map and change impact.")
    ap.add_argument("root")
    ap.add_argument("--impact", nargs="+", metavar="PATH")
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("--max-files", type=int, default=5000)
    ap.add_argument("--max-items", type=int, default=DEFAULT_ITEMS)
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        if args.impact:
            res = impact(args.root, args.impact, args.depth, args.max_items, args.max_files)
            print(json.dumps(res, indent=2) if args.json else render_impact(res))
        else:
            res = build_map(args.root, args.max_files, args.max_items)
            print(json.dumps(res, indent=2) if args.json else render_map(res))
    except MapError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
