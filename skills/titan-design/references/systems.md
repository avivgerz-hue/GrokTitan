# Design systems and components

Read this when you create or extend tokens, or build or fix components.

## 1. Use what the project has

Find the existing system first: CSS custom properties, a Tailwind config, a theme
object, design tokens, a component library. Extend it in its own conventions.
Don't install a component library, switch CSS approach or replace working
components unless the user asks. A plain HTML/CSS project stays plain HTML/CSS.

## 2. A small token set

For a new surface, define only what the design uses:

| Group | Typical size |
|---|---|
| Color roles | 12–18 (see `references/color.md`) |
| Type | 5–7 sizes, 2–3 weights, 2 line heights |
| Space | 8–10 steps on a 4px base |
| Radius | 2–3 values (e.g. 4, 8, 999 for pills), or 0 if the direction is sharp |
| Elevation | 2–3 shadows, or none (use borders) |
| Layout | max content width, gutter, 3–4 breakpoints |
| Motion | 2–3 durations, 1–2 easings (see `references/interaction.md`) |
| Controls | 1–3 control heights (e.g. 32, 40, 48px) |

Name tokens by role (`--color-text-muted`, `--space-4`), not by value
(`--grey-500` as a component color). `python3 scripts/design.py tokens PATH`
reports raw color and size literals outside token definitions. It's a heuristic:
read its findings before acting on them.

## 3. Component quality bar

Every interactive component gets all of its states: default, hover,
focus-visible, active/pressed, disabled, plus loading, error and selected where
they apply. Verify each state, not only the default.

- **Buttons:** a native `<button>` or `<a>` (a link for navigation, a button for
  actions). One primary per view. A label says what happens ("Save changes",
  not "Submit"). Icon-only buttons need an accessible name. Target at least
  24×24 CSS px (WCAG 2.2 AA); 44px is recommended on touch.
- **Forms:** a visible `<label>` for each field (placeholders aren't labels).
  Hints go before the input. Validate on submit, or on blur for format errors.
  Error messages sit next to the field, say how to fix it, and are linked with
  `aria-describedby`. Keep user input after errors. Use correct `type`,
  `autocomplete` and `inputmode` values.
- **Navigation:** the current location is shown, top-level items are 7 or fewer
  where possible, and it is keyboard operable. Mobile navigation is reachable
  and dismissible.
- **Tables:** `<th>` with `scope`, numbers right-aligned with tabular numerals,
  sticky header for long tables, and empty, loading and error states. Small
  screens get a scroll container with a visible cue, or a list transformation.
- **Dialogs:** use native `<dialog>` or an accessible pattern. Move focus in on
  open and return it on close. Escape closes it. Destructive confirmations name
  the object ("Delete 3 invoices?").
- **Cards:** use them only for discrete objects. The whole card is clickable only
  when there is one action, with one link and no nested interactive conflicts.
- **Inputs and selects:** a visible boundary at 3:1, a clear focus ring, and
  sizes consistent with buttons.
- **Loading:** skeletons for layout-stable content, spinners or progress for
  actions. Never show success before the work completes.
- **Empty states:** what this area is for, why it is empty, and one action to
  fill it.
- **Error states:** what went wrong in plain words, what the user can do, and a
  retry or support route. Keep what they typed.

## 4. No fake affordances

Don't ship controls that look interactive but do nothing. If a behaviour is out
of scope, remove the control or label it, and list it in the report.

## 5. Consistency check

Compare similar components side by side (all buttons, all inputs): same heights,
radii, paddings and type within each variant. Fix the system, not each
instance.
