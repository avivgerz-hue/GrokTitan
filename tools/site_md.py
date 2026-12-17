"""A small, safe Markdown renderer for the documentation portal (standard library only).

It supports the subset this repository's documentation uses: ATX headings, paragraphs, fenced code,
GitHub-style tables, nested lists, blockquotes, horizontal rules, inline code, emphasis and links.
Every piece of source text is HTML-escaped; raw HTML in Markdown is shown as text, never rendered.
Link targets are passed to a caller-supplied resolver, and anything that is not http(s), a relative path
or a fragment is dropped, so a `javascript:` link in a document cannot become a live link.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from typing import Callable

Resolver = Callable[[str], str | None]

FENCE = re.compile(r"^(\s*)(```+|~~~+)\s*([\w+-]*)\s*$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
HR = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
SAFE_SCHEME = re.compile(r"^(https?:|#|[./A-Za-z0-9_~-])")


@dataclass
class Heading:
    level: int
    text: str
    anchor: str


@dataclass
class Rendered:
    html: str
    headings: list[Heading] = field(default_factory=list)
    title: str = ""
    sections: list[tuple[str, str, str]] = field(default_factory=list)  # (heading, anchor, plain text)


def slugify(text: str) -> str:
    s = re.sub(r"[`*_]", "", text.lower())
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"\s+", "-", s.strip())
    return re.sub(r"-{2,}", "-", s) or "section"


def plain(text: str) -> str:
    """Inline Markdown to plain text (for titles, anchors and the search index)."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[`*]|(?<!\w)_|_(?!\w)", "", text).strip()


def inline(text: str, resolve: Resolver) -> str:
    """Render inline Markdown. Code spans are cut out first so their content is never interpreted."""
    parts = re.split(r"(`+[^`]*?`+)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) >= 2:
            out.append("<code>" + html.escape(part.strip("`").strip(), quote=False) + "</code>")
        else:
            out.append(_inline_text(part, resolve))
    return "".join(out)


def _inline_text(text: str, resolve: Resolver) -> str:
    links: list[str] = []

    def link(m: re.Match) -> str:
        label, target = m.group(1), m.group(2).strip().split(" ")[0]
        href = resolve(target) if SAFE_SCHEME.match(target) and not target.lower().startswith(("javascript:", "data:")) else None
        inner = _emphasis(html.escape(label, quote=False))
        if href is None:
            rendered = f"<span>{inner}</span>"
        else:
            ext = ' rel="noopener"' if href.startswith("http") else ""
            rendered = f'<a href="{html.escape(href)}"{ext}>{inner}</a>'
        links.append(rendered)
        return f"\x00{len(links) - 1}\x00"

    text = re.sub(r"!\[([^\]]*)\]\(([^)]*)\)", lambda m: html.escape(f"[image: {m.group(1)}]"), text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    text = _emphasis(html.escape(text, quote=False))
    return re.sub(r"\x00(\d+)\x00", lambda m: links[int(m.group(1))], text)


def _emphasis(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"(?<![\w])_(?!\s)(.+?)(?<!\s)_(?![\w])", r"<em>\1</em>", text)


def _cells(row: str) -> list[str]:
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    cells, cur, in_code = [], "", False
    for ch in row:
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code and not cur.endswith("\\"):
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
    cells.append(cur.strip())
    return [c.replace("\\|", "|") for c in cells]


def render(md: str, resolve: Resolver, shift: int = 0) -> Rendered:
    """Render a document. `shift` demotes headings (the page supplies its own h1 when shift is 0 too)."""
    lines = md.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    result = Rendered(html="")
    used: dict[str, int] = {}
    section_text: list[str] = []
    current = ("", "")
    i = 0

    def flush_section() -> None:
        if section_text:
            result.sections.append((current[0], current[1], " ".join(section_text)))
        section_text.clear()

    def anchor_for(text: str) -> str:
        base = slugify(plain(text))
        n = used.get(base, 0)
        used[base] = n + 1
        return base if n == 0 else f"{base}-{n}"

    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        m = FENCE.match(line)
        if m:
            marker, lang = m.group(2), m.group(3)
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(marker[:3]):
                body.append(lines[i])
                i += 1
            i += 1
            code = html.escape("\n".join(body), quote=False)
            label = f' data-lang="{html.escape(lang)}"' if lang else ""
            out.append(f'<div class="code"{label}><pre tabindex="0"><code>{code}</code></pre></div>')
            section_text.append(" ".join(body)[:400])
            continue
        m = HEADING.match(line)
        if m:
            level = min(len(m.group(1)) + shift, 6)
            text = m.group(2)
            if not result.title and len(m.group(1)) == 1:
                result.title = plain(text)
                i += 1
                continue  # the page template renders the document title
            flush_section()
            anchor = anchor_for(text)
            current = (plain(text), anchor)
            result.headings.append(Heading(level, plain(text), anchor))
            out.append(f'<h{level} id="{anchor}"><a class="anchor" href="#{anchor}" aria-hidden="true" tabindex="-1">§</a>'
                       f"{inline(text, resolve)}</h{level}>")
            i += 1
            continue
        if HR.match(line) and not LIST_ITEM.match(line):
            out.append("<hr>")
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and TABLE_SEP.match(lines[i + 1]):
            head = _cells(line)
            i += 2
            rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(_cells(lines[i]))
                i += 1
            th = "".join(f"<th scope=\"col\">{inline(c, resolve)}</th>" for c in head)
            body = "".join("<tr>" + "".join(f"<td>{inline(c, resolve)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="table-wrap" tabindex="0" role="region" aria-label="Table">'
                       f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>")
            section_text.append(" ".join(plain(c) for r in [head, *rows] for c in r))
            continue
        if line.lstrip().startswith(">"):
            quote = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                quote.append(lines[i].lstrip()[1:].lstrip())
                i += 1
            inner = render("\n".join(quote), resolve, shift)
            out.append(f"<blockquote>{inner.html}</blockquote>")
            section_text.append(plain(" ".join(quote)))
            continue
        if LIST_ITEM.match(line):
            block = []
            while i < len(lines) and (LIST_ITEM.match(lines[i]) or (lines[i].startswith(("  ", "\t")) and lines[i].strip())):
                block.append(lines[i])
                i += 1
                if i < len(lines) and not lines[i].strip() and i + 1 < len(lines) and LIST_ITEM.match(lines[i + 1]):
                    i += 1
            out.append(_list(block, resolve))
            section_text.append(plain(" ".join(b.strip() for b in block)))
            continue
        para = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not (FENCE.match(lines[i]) or HEADING.match(lines[i])
                                                          or LIST_ITEM.match(lines[i]) or lines[i].lstrip().startswith(">")
                                                          or ("|" in lines[i] and i + 1 < len(lines) and TABLE_SEP.match(lines[i + 1]))):
            para.append(lines[i].strip())
            i += 1
        text = " ".join(para)
        out.append(f"<p>{inline(text, resolve)}</p>")
        section_text.append(plain(text))
    flush_section()
    result.html = "\n".join(out)
    return result


def _list(block: list[str], resolve: Resolver) -> str:
    first = LIST_ITEM.match(block[0])
    assert first
    base = len(first.group(1).expandtabs(4))
    tag = "ol" if first.group(2)[0].isdigit() else "ul"
    items: list[list[str]] = []
    for ln in block:
        m = LIST_ITEM.match(ln)
        if m and len(m.group(1).expandtabs(4)) <= base:
            items.append([m.group(3)])
        elif items:
            items[-1].append(ln)
    parts = []
    for item in items:
        text, rest = item[0], item[1:]
        nested = [r for r in rest if LIST_ITEM.match(r)]
        cont = " ".join(r.strip() for r in rest if not LIST_ITEM.match(r) and not nested)
        inner = inline((text + " " + cont).strip(), resolve)
        if nested:
            first_nested = rest.index(nested[0])
            extra = " ".join(r.strip() for r in rest[:first_nested])
            inner = inline((text + " " + extra).strip(), resolve) + _list(rest[first_nested:], resolve)
        parts.append(f"<li>{inner}</li>")
    return f"<{tag}>" + "".join(parts) + f"</{tag}>"
