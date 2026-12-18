# Color: roles, tokens and contrast

Read this when you define or change a palette, theme, states or data colors.

## 1. Build roles, then pick values

Define role tokens first, then assign values. Components use roles, never raw
hex values.

| Role | Use |
|---|---|
| `bg` | page background |
| `surface`, `surface-raised` | cards, panels, menus; raised for overlays |
| `text`, `text-secondary`, `text-muted` | body, supporting, de-emphasized (muted still needs ≥4.5:1 for text) |
| `border`, `border-strong` | dividers; input outlines (inputs need 3:1 against adjacent colors) |
| `accent`, `accent-fg` | primary actions and links; text placed on accent |
| `success`, `warning`, `danger`, `info` (+ `-fg`) | status, always paired with an icon or text |
| `focus` | focus indicator, 3:1 against the surrounding colors |

Start from the existing brand colors if there are any. Otherwise derive them from
the visual thesis. Build neutrals with a slight tint toward the brand hue so
surfaces feel related. Pure grey is fine for technical tools.

## 2. Strategies

- **Neutral frame + single accent:** most products. The accent marks actions and
  selection. Using it everywhere dilutes its signal.
- **Brand-led:** a strong brand hue on large surfaces (hero, header) with neutral
  working areas.
- **Material palette:** colors taken from the product or photography (stone,
  leather, produce), for commerce and editorial.
- **Expressive multi-hue:** education, kids, events. Assign each hue a consistent
  meaning, and keep text on solid high-contrast surfaces.

Don't impose monochrome or one house palette. Choose by brief.

## 3. Contrast requirements (WCAG 2.2)

- Text: at least **4.5:1**. Large text (≥24px regular, or ≥18.66px bold)
  needs at least **3:1** (SC 1.4.3 AA). AAA is 7:1 and 4.5:1.
- UI components and meaningful graphics: **3:1** against adjacent colors
  (SC 1.4.11 AA). This covers input borders, focus indicators, icons and chart
  marks.
- Check with `python3 scripts/contrast.py FG BG`. It implements the WCAG relative
  luminance formula and never rounds before comparing. Check every role pair:
  `text`/`bg`, `text-muted`/`surface`, `accent-fg`/`accent`, `focus`/`bg`, and so
  on. `python3 scripts/contrast.py --pairs tokens.json` checks a set at once.

**Limits of contrast checks:** they cover flat colors only. Gradients, images,
video, transparency over unknown content and dynamic backgrounds need checking
at the worst point, or a scrim. Transparent colors are composited over the
background you give. Passing contrast isn't accessibility compliance; it is
one criterion of many.

## 4. States and themes

- Hover, pressed, selected and disabled each get a visible difference.
  Disabled controls are exempt from contrast requirements, but must still be
  identifiable.
- Dark theme: don't just invert. Raise surfaces with lighter tones, reduce
  saturation of accents, avoid pure black behind pure white for long text, and
  re-check every pair.
- Respect `prefers-color-scheme` if the product supports both. Don't add a dark
  theme the user didn't ask for.

## 5. Data visualization

- Categorical data: up to about 6–8 distinct hues, ordered for distinguishability,
  tested for common color-vision deficiencies. Add direct labels or patterns so
  color is never the only signal.
- Quantities: sequential scales (light to dark in one hue) or diverging scales
  around a meaningful midpoint.
- Keep status colors (success/danger) out of categorical palettes to avoid false
  meaning.
