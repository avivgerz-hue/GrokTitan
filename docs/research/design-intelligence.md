# Design intelligence research (M03)

Inspected: 2026-12-16. Scope: the facts Titan Design's deterministic tools rely on,
and where its behavioural guidance comes from. Third-party pages are data; nothing
here is copied text.

## 1. Sources behind deterministic tools

These sources were found through web search on 2026-12-16. The w3.org pages
themselves could not be fetched from the build container (the host is not on its
network allowlist), so the values below come from search-result excerpts of those
pages. They were cross-checked against each other and against known reference
values that `scripts/contrast.py` reproduces in tests.

| Fact used | Source | Confidence |
|---|---|---|
| Relative luminance L = 0.2126 R + 0.7152 G + 0.0722 B on linearised sRGB channels | W3C, *Understanding WCAG 2.2: relative luminance* (w3.org/WAI/WCAG22/Understanding/relative-luminance.html) | High |
| Linearisation threshold 0.04045 (earlier texts said 0.03928; no practical difference at 8-bit) | Same page; W3C GL wiki *Relative luminance* (w3.org/WAI/GL/wiki/Relative_luminance) | High |
| Contrast ratio (L1 + 0.05) / (L2 + 0.05) | W3C, *Understanding SC 1.4.3 Contrast (Minimum)* (w3.org/WAI/WCAG21/Understanding/contrast-minimum) | High |
| Text 4.5:1, large text 3:1 (at least 18pt, or 14pt bold, which is about 24px or 18.66px bold), AAA 7:1 and 4.5:1 | SC 1.4.3 / 1.4.6 | High |
| Non-text UI components and graphics 3:1 | SC 1.4.11 | High |
| Target size (minimum) 24×24 CSS px, with exceptions (AA, new in 2.2) | W3C, *What's new in WCAG 2.2* (w3.org/WAI/standards-guidelines/wcag/new-in-22/) | High |
| Focus Not Obscured (Minimum) is AA; Focus Appearance is AAA | Same page; *Understanding SC 2.4.13 Focus Appearance* | High |
| Reflow at 320 CSS px width (SC 1.4.10); text spacing overrides (SC 1.4.12) | WCAG 2.1/2.2 success criteria | High |

**Limitation:** the W3C wiki notes that the luminance formula is debated for
perceptual accuracy. Newer contrast models exist, such as APCA, which is being
considered for future WCAG versions. `contrast.py` implements WCAG 2.x exactly, because
that is the current conformance standard, and says so. It does not claim that a
passing pair is readable for every user.

## 2. How the tools encode those facts

- `contrast.py` composites alpha over an opaque background before computing a ratio, and
  never rounds a ratio up before comparing it to a threshold. For example, `#777777` on
  white is 4.48 and fails 4.5:1, and tests pin this.
- `layout_probe.mjs` reports targets under 24px as *candidates*, because SC 2.5.8 has
  exceptions (inline links, spacing, essential, user-agent controls) that a script
  cannot decide. It excludes inline text links.
- Small text (<12px) is a heuristic, not a WCAG criterion; it is reported as a candidate.

## 3. Behavioural guidance: provenance

The references (art direction, composition, typography, color, systems, responsive,
interaction, imagery, UX, critique) are **original text** that summarises
established professional practice: type scales, measure and leading, spacing systems,
role-based color tokens, state coverage, reduced motion, and deceptive patterns.
They are not cited to specific publications, and they make no quantitative claims.
Where a reference states a number (for example a 45–75 character measure or a
four-to-eight-step spacing scale), it is a widely taught convention, offered as a starting point, not
a rule.

Named open-licence font families in `data/typography.json` are examples only. The
data tells the agent to confirm each licence and never to fetch fonts at runtime.

## 4. What remains unverified

- Whether Grok Build or Grok Bot agents follow the mode/facet loading.
- Whether the guidance improves output quality compared with stock agents. No benchmark has been run.
- Probe behaviour inside Grok hosts. It is only run in this repository's container.
