# Accessibility essentials

Read this when you fix accessibility defects, build forms or custom controls, or
when accessibility is an explicit requirement. Target WCAG 2.2 AA unless the
user states otherwise. Automated checks find only part of the issues, so never
claim compliance from them.

## 1. Structure

- Landmarks: `header`, `nav`, `main` (one), `footer`. Headings in order, with one
  `h1` per page.
- Native elements first: `button`, `a href`, `input`, `select`, `dialog`,
  `details`. ARIA only fills gaps. A wrong role is worse than none.
- DOM order matches visual order (CSS reordering can break keyboard and screen
  reader sequence).
- `lang` on `html`. Page `title` describes the page.

## 2. Names, labels and text alternatives

- Every control has an accessible name: visible text, `<label for>`,
  `aria-label` for icon-only controls, or `aria-labelledby`.
- Images: meaningful images get `alt` describing their purpose; decorative ones
  get `alt=""`. Complex images (charts) get a text summary or data table.
- Links say where they go. Avoid repeated "Read more" without context.

## 3. Keyboard and focus

- Everything operable by pointer is operable by keyboard. Tab order is
  logical, and there are no keyboard traps.
- Visible focus on every interactive element. Use `:focus-visible` with an
  outline at least 2px thick and 3:1 against the background. Never use
  `outline: none` without a replacement.
- Focused elements must not be hidden behind sticky headers or footers
  (WCAG 2.2 SC 2.4.11 Focus Not Obscured, AA).
- Dialogs and menus manage focus: move it in on open, return it on close, and
  close on Escape.

## 4. Perception

- Contrast: text 4.5:1 (large 3:1), UI components and graphics 3:1. Check with
  `scripts/contrast.py`.
- Color is never the only signal (errors, status, chart series, links within
  text).
- Reflow at 320 CSS px width without two-dimensional scrolling for text content
  (SC 1.4.10). Text resizes to 200% without loss.
- Motion: respect `prefers-reduced-motion`. Nothing flashes more than three
  times per second. Auto-moving content longer than 5 seconds can be paused.

## 5. Input and forms

- Visible labels, instructions before inputs, and errors identified in text with
  suggestions (SC 3.3.1, 3.3.3).
- Target size at least 24×24 CSS px or sufficient spacing (SC 2.5.8, AA).
- Don't require dragging without an alternative (SC 2.5.7), or re-entering
  information already given in the same process (SC 3.3.7).
- Authentication without cognitive tests where possible (SC 3.3.8).

## 6. Dynamic content

- Status messages that don't take focus use `role="status"` or `aria-live`.
- Loading states are announced when they block the task.
- Custom widgets (tabs, comboboxes, menus) follow the established ARIA patterns
  (keyboard model, roles, states). If unsure, use a native element or the
  project's existing accessible component.

## 7. What you can and cannot verify

| Check | How | Confidence |
|---|---|---|
| Contrast of flat colors | `scripts/contrast.py` | deterministic |
| Missing names on buttons, links and inputs; missing alt | `scripts/layout_probe.mjs`, or reading the source | partial: misses context |
| Heading order, landmarks, labels | reading the source | good for static markup |
| Keyboard operability, focus order | manual tabbing in a browser tool | needs a browser |
| Screen reader experience | assistive technology testing | usually not available: report it as not verified |

Report accessibility as "checked: X, Y; not checked: Z". Never say "fully
accessible".
