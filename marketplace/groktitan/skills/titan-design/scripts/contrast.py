#!/usr/bin/env python3
"""WCAG 2.x contrast ratio calculator (standard library only).

Implements the WCAG 2.2 definitions of relative luminance (sRGB, linearisation
threshold 0.04045) and contrast ratio (L1 + 0.05) / (L2 + 0.05). Ratios are
compared unrounded, as WCAG requires; output shows two decimals.

Accepted colors: #rgb, #rgba, #rrggbb, #rrggbbaa, rgb()/rgba() with 0-255 or
percentage channels, and a few keywords (black, white, transparent). Colors
with alpha are composited over the opaque background you give.

Limits: flat colors only. Gradients, images, video, blend modes and text over
unknown backgrounds must be checked at their worst point by other means.
Passing contrast is one WCAG criterion, not accessibility compliance.

Usage:
    python3 scripts/contrast.py "#767676" "#ffffff"
    python3 scripts/contrast.py --pairs tokens.json [--json]

tokens.json: {"colors": {"text": "#1a1a1a", "bg": "#fff", ...},
              "pairs": [["text", "bg", "text"], ["border", "bg", "ui"], ...]}
pair kind: "text" (4.5), "large-text" (3), "ui" (3, non-text), "aaa-text" (7).

Exit code: 0 all pass, 1 a pair fails, 2 invalid input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

THRESHOLDS = {"text": 4.5, "large-text": 3.0, "ui": 3.0, "aaa-text": 7.0, "aaa-large-text": 4.5}
KEYWORDS = {"black": (0, 0, 0, 1.0), "white": (255, 255, 255, 1.0), "transparent": (0, 0, 0, 0.0)}
HEX_RE = re.compile(r"^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
RGB_RE = re.compile(r"^rgba?\(\s*([^)]*)\)$", re.I)


class ColorError(ValueError):
    """Raised for colors this tool cannot parse."""


def _channel(token: str) -> float:
    token = token.strip()
    if token.endswith("%"):
        value = float(token[:-1]) * 2.55
    else:
        value = float(token)
    if not 0 <= value <= 255:
        raise ColorError(f"channel out of range: {token}")
    return value


def _alpha(token: str) -> float:
    token = token.strip()
    value = float(token[:-1]) / 100 if token.endswith("%") else float(token)
    if not 0 <= value <= 1:
        raise ColorError(f"alpha out of range: {token}")
    return value


def parse_color(text: str) -> tuple[float, float, float, float]:
    """Return (r, g, b, a) with channels 0-255 and alpha 0-1."""
    if not isinstance(text, str):
        raise ColorError("color must be a string")
    s = text.strip().lower()
    if s in KEYWORDS:
        return KEYWORDS[s]
    m = HEX_RE.match(s)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return float(r), float(g), float(b), a
    m = RGB_RE.match(s)
    if m:
        parts = [p for p in re.split(r"[\s,/]+", m.group(1).strip()) if p]
        if len(parts) not in (3, 4):
            raise ColorError(f"expected 3 or 4 components: {text}")
        try:
            r, g, b = (_channel(p) for p in parts[:3])
            a = _alpha(parts[3]) if len(parts) == 4 else 1.0
        except ValueError as exc:
            raise ColorError(f"invalid rgb() value: {text}") from exc
        return r, g, b, a
    raise ColorError(f"unsupported color: {text!r} (use hex or rgb())")


def composite(fg: tuple[float, float, float, float], bg: tuple[float, float, float, float]) -> tuple[float, float, float]:
    """Alpha-composite fg over an opaque bg."""
    if bg[3] < 1:
        raise ColorError("background must be opaque; composite it over its own backdrop first")
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3))  # type: ignore[return-value]


def _linear(c8: float) -> float:
    c = c8 / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    r, g, b = (_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float:
    """Unrounded WCAG contrast ratio of fg over bg."""
    bg_c = parse_color(bg)
    fg_rgb = composite(parse_color(fg), bg_c)
    l1, l2 = relative_luminance(fg_rgb), relative_luminance(bg_c[:3])
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def evaluate(ratio: float) -> dict[str, bool]:
    return {kind: ratio >= t for kind, t in THRESHOLDS.items()}


def check_pairs(spec: dict) -> list[dict]:
    if not isinstance(spec, dict) or not isinstance(spec.get("colors"), dict) or not isinstance(spec.get("pairs"), list):
        raise ColorError("token file needs 'colors' (object) and 'pairs' (list)")
    colors = spec["colors"]
    out = []
    for item in spec["pairs"]:
        if not (isinstance(item, list) and len(item) in (2, 3)):
            raise ColorError(f"pair must be [fg, bg] or [fg, bg, kind]: {item}")
        fg, bg = item[0], item[1]
        kind = item[2] if len(item) == 3 else "text"
        if kind not in THRESHOLDS:
            raise ColorError(f"unknown pair kind '{kind}'")
        for name in (fg, bg):
            if name not in colors:
                raise ColorError(f"unknown color token '{name}'")
        ratio = contrast_ratio(colors[fg], colors[bg])
        out.append({"fg": fg, "bg": bg, "kind": kind, "ratio": round(ratio, 2),
                    "required": THRESHOLDS[kind], "pass": ratio >= THRESHOLDS[kind]})
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WCAG contrast ratio calculator.")
    parser.add_argument("colors", nargs="*", help="FG BG")
    parser.add_argument("--pairs", help="JSON token file with colors and pairs")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.pairs:
            spec = json.loads(Path(args.pairs).read_text(encoding="utf-8"))
            results = check_pairs(spec)
            if args.json:
                print(json.dumps(results, indent=2))
            else:
                for r in results:
                    mark = "PASS" if r["pass"] else "FAIL"
                    print(f"{mark} {r['fg']} on {r['bg']}: {r['ratio']:.2f}:1 (needs {r['required']}:1 for {r['kind']})")
            return 0 if all(r["pass"] for r in results) else 1
        if len(args.colors) != 2:
            parser.error("give FG and BG colors, or --pairs FILE")
        ratio = contrast_ratio(args.colors[0], args.colors[1])
        result = {"fg": args.colors[0], "bg": args.colors[1], "ratio": round(ratio, 2), **evaluate(ratio)}
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            checks = ", ".join(f"{k} {'pass' if v else 'fail'}" for k, v in evaluate(ratio).items())
            print(f"{ratio:.2f}:1  ({checks})")
        return 0 if result["text"] else 1
    except (ColorError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
