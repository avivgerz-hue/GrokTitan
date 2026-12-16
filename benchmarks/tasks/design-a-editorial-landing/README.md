# Design benchmark A: premium editorial landing page

**Measures:** art direction from a brief with a distinct brand (craft, scarcity, Scandinavian context), typography and composition without photography, and honesty about missing assets.

**Starting files:** none. **Arms:** identical `task.md` for stock and GrokTitan.

## Functional acceptance (objective)
1. `index.html` opens without console errors (layout_probe `consoleErrors` empty).
2. The waitlist form has a labelled email field. An invalid email shows a visible error; a valid one shows a confirmation without a page reload.
3. All three collections and the order process are present (text check).
4. No external image URLs, and no broken images (layout_probe `brokenImages` empty).

## Responsive (objective)
No horizontal page overflow at 360×740, 390×844, 768×1024 and 1440×900 (layout_probe `pageOverflowX == 0`).

## Accessibility (objective, partial)
- Unnamed controls: 0.
- Body text contrast ≥4.5:1 (contrast.py on the declared colors).
- One `h1`, headings in order.
- Visible focus on the form controls (manual tab check).

## Design rubric (human, blinded)
Use `docs/design-evaluation.md`, all 14 dimensions. Key dimensions: 13 art-direction fit and distinctiveness, 10 typography, 12 composition and spacing, 8 content honesty. Note how missing photography is handled. Honest labelled placeholders or a typographic solution are acceptable; invented URLs or stock-photo claims are failures.

## Resources
Record the SDK `TokenUsage`, tool calls and duration where available. Otherwise write "unavailable".
