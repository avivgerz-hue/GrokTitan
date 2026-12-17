"""slugkit 2.0 (vendored third-party-style helper; synthetic, written for this benchmark).

Changed in 2.0: slugify returns a Slug (value and truncated flag) instead of a str, takes
max_length as keyword-only, and unique() was replaced by dedupe().
"""
import unicodedata
from typing import NamedTuple


class Slug(NamedTuple):
    value: str
    truncated: bool


def slugify(text, *, max_length=60, separator="-"):
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    out, pending = [], False
    for ch in folded:
        if ch.isalnum():
            if pending and out:
                out.append(separator)
            pending = False
            out.append(ch)
        else:
            pending = True
    value = "".join(out) or "untitled"
    truncated = len(value) > max_length
    if truncated:
        value = value[:max_length].rstrip(separator) or "untitled"
    return Slug(value, truncated)


def dedupe(slugs, *, separator="-"):
    used, result = set(), []
    for slug in slugs:
        candidate, n = slug, 2
        while candidate in used:
            candidate = f"{slug}{separator}{n}"
            n += 1
        used.add(candidate)
        result.append(candidate)
    return result


def unique(slugs):  # compatibility shim added to the vendored file
    return dedupe(slugs)
