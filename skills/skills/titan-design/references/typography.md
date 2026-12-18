# Typography: selection, scale and rhythm

Read this when you choose fonts, define a type scale or fix readability.

## 1. Evaluate before replacing

If the project has fonts and a scale, keep them, unless they fail readability
(size, contrast, measure) or the user asked for a change. Report what you
changed.

## 2. Select by role and context

Decide roles first: display, body text, UI, numerals, code. Then pick families.
`python3 scripts/design.py typography --product <category>` lists matching
strategies from `data/typography.json`.

- **One family** with several weights covers most products and loads fastest.
- **Two families** need distinct roles: display and text, or text and code.
  Contrast them in structure (serif and sans), not just in name.
- **System stacks** (`system-ui`, `ui-monospace`) have no download and render
  natively. They're a good default for tools.
- Web fonts: use the project's existing loading method. Subset, use
  `font-display: swap` (or `optional` for non-critical faces), load only the
  weights you use. Download or bundle a font only when its license allows it
  and the user agrees.
- Check language coverage (accents, Cyrillic, CJK, RTL) when the content needs
  it.

## 3. Scale

Use a modular ratio and round the results. Dense tools use about 1.125–1.2;
general products 1.2–1.25; editorial and expressive 1.333–1.5. Use few
distinct sizes: 5–7 steps is usually enough.

Fluid headings use `clamp()`, for example
`font-size: clamp(2rem, 1.2rem + 3vw, 3.5rem)`. Keep body text in `rem` so user
settings apply. Check large headings at 360px. Long words must wrap or be
smaller.

## 4. Readable text

| Property | Guidance |
|---|---|
| Body size | 16px minimum on the web; 17–18px for reading-heavy or older audiences; 14–15px acceptable in dense tools |
| Line height | 1.4–1.6 for body; 1.1–1.25 for large headings |
| Measure | about 45–80 characters; `max-width: 65ch` is a good start |
| Tracking | 0 for body; slightly negative for very large display text; positive (0.04–0.1em) only for short uppercase labels |
| Alignment | left (or start) for body; avoid justified text on the web unless hyphenation is enabled and tested |
| Weight | 400 for body text; avoid 100–300 weights for text below about 24px |
| Numerals | `font-variant-numeric: tabular-nums` where numbers are compared or change |

WCAG 1.4.12 (text spacing) requires layouts to survive user overrides
(line height 1.5, paragraph spacing 2×, letter spacing 0.12em, word spacing
0.16em). Avoid fixed-height text containers.

## 5. Hierarchy with type

Distinguish levels by at least two of: size, weight, color, spacing and case.
Keep heading levels semantic (`h1` to `h6` in order) even when the visual size
differs.

## 6. Common failures

Tiny grey supporting text, more than two families, display faces in body text,
huge slogan headings, uppercase paragraphs, and tight line height on mobile. See
`data/anti-patterns.json`, typography category.
