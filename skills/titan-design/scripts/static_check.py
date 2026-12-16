#!/usr/bin/env python3
"""Static, local diagnostics for HTML and CSS that need no browser.

Finds problems that can be read from the source: images without alt text or
with a missing local file, missing image dimensions, controls without an
accessible name, heading structure, missing `lang`/viewport, removed focus
outlines, and animation without a reduced-motion rule. It complements
`layout_probe.mjs` (which measures a rendered page) and `contrast.py`.

Limits (read before trusting a result)
- It reads source only. It cannot see the rendered layout, overflow, clipping,
  colour contrast, or text that scripts add at run time.
- Findings marked `objective` are plain facts about the file (a referenced file
  does not exist, an `<img>` has no `alt`). Findings marked `candidate` are
  heuristics that need a human or a rendered check before they count as defects.
- Silence is not a pass. Passing this script says nothing about beauty,
  usability or accessibility overall.

Safety: reads only files under the path you give (HTML, CSS; up to 100 files,
512 KiB each); never follows symlinks; resolves a referenced local file only if
it stays inside that folder; no network, nothing executed, nothing written.

Usage:
    python3 static_check.py PATH [--json]        PATH is an HTML file or a folder
Exit code: 0 no findings, 1 findings, 2 usage error or unreadable path.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

MAX_FILES = 100
MAX_BYTES = 512 * 1024
MAX_FINDINGS = 200
INPUT_NO_LABEL = {"hidden", "submit", "button", "reset", "image"}
ANIMATION = re.compile(r"(?<![\w-])(animation|transition)\s*:", re.I)
OUTLINE_OFF = re.compile(r"([^{}]+)\{[^{}]*outline\s*:\s*(none|0)\b[^{}]*\}", re.I)


class StaticError(ValueError):
    pass


class Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.findings: list[dict] = []
        self.has_lang = False
        self.has_viewport = False
        self.headings: list[tuple[int, int]] = []
        self.labels_for: set[str] = set()
        self.label_depth = 0
        self.fields: list[tuple[int, dict, bool]] = []  # (line, attrs, inside label)
        self.button_stack: list[dict] = []
        self.link_stack: list[dict] = []
        self.local_refs: list[tuple[int, str, str]] = []  # (line, kind, target)
        self.css: list[tuple[int, str]] = []
        self.in_style = False
        self.style_buf: list[str] = []
        self.style_line = 0
        self.style_attrs: list[tuple[int, str]] = []

    def add(self, line: int, check: str, kind: str, message: str) -> None:
        self.findings.append({"line": line, "check": check, "class": kind, "message": message})

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        line = self.getpos()[0]
        if "style" in a:
            self.style_attrs.append((line, a["style"]))
        if tag == "html" and a.get("lang", "").strip():
            self.has_lang = True
        elif tag == "meta" and a.get("name", "").lower() == "viewport":
            self.has_viewport = True
        elif tag == "img":
            if "alt" not in a:
                self.add(line, "img-alt", "objective", "<img> has no alt attribute (use alt=\"\" for decorative images)")
            if not (a.get("width") and a.get("height")) and "aspect-ratio" not in a.get("style", ""):
                self.add(line, "img-dimensions", "candidate",
                         "<img> has no width and height attributes; the layout may shift while it loads "
                         "(a CSS aspect-ratio may cover this)")
            if a.get("src"):
                self.local_refs.append((line, "img", a["src"]))
        elif tag == "link" and a.get("rel", "").lower() == "stylesheet" and a.get("href"):
            self.local_refs.append((line, "stylesheet", a["href"]))
        elif tag == "script" and a.get("src"):
            self.local_refs.append((line, "script", a["src"]))
        elif tag == "source" and a.get("src"):
            self.local_refs.append((line, "source", a["src"]))
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append((int(tag[1]), line))
        elif tag == "label":
            self.label_depth += 1
            if a.get("for"):
                self.labels_for.add(a["for"])
        elif tag in ("input", "select", "textarea"):
            if not (tag == "input" and a.get("type", "text").lower() in INPUT_NO_LABEL):
                self.fields.append((line, a, self.label_depth > 0))
        elif tag == "button":
            self.button_stack.append({"line": line, "attrs": a, "text": ""})
        elif tag == "a" and "href" in a:
            self.link_stack.append({"line": line, "attrs": a, "text": ""})
        elif tag == "style":
            self.in_style = True
            self.style_line = line
            self.style_buf = []

    def handle_endtag(self, tag):
        if tag == "label" and self.label_depth:
            self.label_depth -= 1
        elif tag == "button" and self.button_stack:
            self._close(self.button_stack.pop(), "button")
        elif tag == "a" and self.link_stack:
            self._close(self.link_stack.pop(), "link")
        elif tag == "style" and self.in_style:
            self.in_style = False
            self.css.append((self.style_line, "".join(self.style_buf)))

    def _close(self, item: dict, what: str) -> None:
        a = item["attrs"]
        named = item["text"].strip() or a.get("aria-label", "").strip() or a.get("aria-labelledby", "").strip() \
            or a.get("title", "").strip()
        if not named:
            self.add(item["line"], f"{what}-name", "objective" if what == "button" else "candidate",
                     f"{what} has no text, aria-label, aria-labelledby or title in the source "
                     "(an icon inside may carry the name; check the rendered result)")

    def handle_data(self, data):
        if self.in_style:
            self.style_buf.append(data)
        for stack in (self.button_stack, self.link_stack):
            if stack:
                stack[-1]["text"] += data

    def finish(self) -> None:
        for line, a, wrapped in self.fields:
            named = wrapped or a.get("aria-label", "").strip() or a.get("aria-labelledby", "").strip() \
                or (a.get("id") and a["id"] in self.labels_for) or a.get("title", "").strip()
            if not named:
                self.add(line, "field-label", "objective",
                         "form field has no <label> (for/id or wrapping), aria-label or aria-labelledby")
        h1 = [h for h in self.headings if h[0] == 1]
        if self.headings and not h1:
            self.add(self.headings[0][1], "heading-h1", "candidate", "page has headings but no <h1>")
        if len(h1) > 1:
            self.add(h1[1][1], "heading-h1", "candidate", f"{len(h1)} <h1> elements; usually one per page")
        prev = 0
        for level, line in self.headings:
            if prev and level > prev + 1:
                self.add(line, "heading-skip", "candidate", f"heading jumps from h{prev} to h{level}")
            prev = level


def _read(path: Path) -> str:
    if path.is_symlink() or path.stat().st_size > MAX_BYTES:
        raise StaticError(f"skipped (symlink or larger than {MAX_BYTES} bytes): {path.name}")
    return path.read_text(encoding="utf-8", errors="replace")


def _css_findings(css: str, line0: int, label: str) -> list[dict]:
    out = []
    clean = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for m in OUTLINE_OFF.finditer(clean):
        selector = " ".join(m.group(1).split())[:80]
        rule = m.group(0)
        if not re.search(r"box-shadow|border|background|outline\s*:\s*[^;n0]", rule.split("{", 1)[1], re.I):
            out.append({"line": line0, "check": "focus-outline", "class": "candidate",
                        "message": f"`{selector}` removes the outline with no visible replacement in the same rule "
                                   "(check a :focus-visible style exists)", "where": label})
    if ANIMATION.search(clean) and "prefers-reduced-motion" not in clean:
        out.append({"line": line0, "check": "reduced-motion", "class": "candidate",
                    "message": "animation or transition declared but no prefers-reduced-motion rule in this stylesheet",
                    "where": label})
    return out


def check_file(path: Path, root: Path) -> list[dict]:
    text = _read(path)
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[dict] = []
    if path.suffix.lower() in (".css",):
        return [{**f, "file": rel} for f in _css_findings(text, 1, rel)]
    c = Collector()
    c.feed(text)
    c.close()
    c.finish()
    if not c.has_lang:
        c.add(1, "html-lang", "objective", "<html> has no lang attribute")
    if not c.has_viewport:
        c.add(1, "viewport-meta", "candidate", "no viewport meta tag; mobile layout may not scale as intended")
    base = path.parent
    css_texts = list(c.css)
    for line, kind, target in c.local_refs:
        if re.match(r"^([a-z][a-z0-9+.-]*:|//|#|data:)", target, re.I):
            if re.match(r"^(https?:)?//", target, re.I):
                c.add(line, "external-reference", "candidate", f"{kind} loads an external URL ({target[:60]}); "
                      "not allowed where the task or environment forbids network use")
            continue
        clean = target.split("#")[0].split("?")[0]
        if not clean:
            continue
        resolved = (base / clean)
        try:
            real = Path(os.path.normpath(resolved))
            real.relative_to(root.resolve() if root.is_dir() else root.parent.resolve())
        except ValueError:
            c.add(line, "asset-outside-root", "objective", f"{kind} reference '{clean}' points outside the checked folder")
            continue
        if not real.is_file():
            c.add(line, "asset-missing", "objective", f"{kind} reference '{clean}' does not exist")
        elif kind == "stylesheet" and not real.is_symlink():
            try:
                css_texts.append((1, _read(real)))
            except (StaticError, OSError):
                pass
    for line, css in css_texts:
        c.findings += [{k: v for k, v in f.items() if k != "where"} for f in _css_findings(css, line, rel)]
    for line, css in c.style_attrs:
        if ANIMATION.search(css):
            c.add(line, "inline-animation", "candidate", "inline style declares animation or transition; "
                  "reduced-motion cannot be expressed inline")
    for f in c.findings:
        f["file"] = rel
        findings.append(f)
    return findings


def gather(path: str) -> tuple[Path, list[Path]]:
    p = Path(path).expanduser()
    if p.is_symlink() or not p.exists():
        raise StaticError(f"path does not exist or is a symlink: {path}")
    if p.is_file():
        if p.suffix.lower() not in (".html", ".htm", ".css"):
            raise StaticError("expected an .html, .htm or .css file or a folder")
        return p.resolve(), [p.resolve()]
    root = p.resolve()
    if root == Path(root.anchor) or root == Path.home().resolve():
        raise StaticError("refusing to scan the filesystem root or your home folder; pass the project folder")
    files: list[Path] = []
    for dirpath, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in {"node_modules", ".git", "dist", "build", "__pycache__"}
                         and not (Path(dirpath) / d).is_symlink())
        for n in sorted(names):
            fp = Path(dirpath) / n
            if fp.suffix.lower() in (".html", ".htm", ".css") and not fp.is_symlink():
                files.append(fp)
                if len(files) >= MAX_FILES:
                    return root, files
    return root, files


def run(path: str) -> dict:
    root, files = gather(path)
    findings, skipped = [], []
    for f in files:
        try:
            findings += check_file(f, root if root.is_dir() else f)
        except (StaticError, OSError) as exc:
            skipped.append(str(exc))
    findings.sort(key=lambda x: (x["file"], x["line"], x["check"]))
    total = len(findings)
    return {"path": str(root), "files_checked": len(files), "findings": findings[:MAX_FINDINGS], "total_findings": total,
            "truncated": total > MAX_FINDINGS, "skipped": skipped,
            "note": "Source-level only. 'objective' findings are facts about the files; 'candidate' findings need a "
                    "rendered check or human judgment. No findings does not mean the design is good or accessible."}


def render(res: dict) -> str:
    lines = [f"Static check: {res['path']} ({res['files_checked']} files)"]
    for f in res["findings"]:
        lines.append(f"  {f['file']}:{f['line']} [{f['class']}] {f['check']}: {f['message']}")
    if not res["findings"]:
        lines.append("  no findings")
    lines += [f"  skipped: {s}" for s in res["skipped"]]
    lines.append(f"{res['total_findings']} findings. {res['note']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Static local diagnostics for HTML and CSS.")
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        res = run(args.path)
    except StaticError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2) if args.json else render(res))
    return 1 if res["total_findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
