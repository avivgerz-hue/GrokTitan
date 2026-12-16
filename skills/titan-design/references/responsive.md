# Responsive design

Read this when a layout must work across screen sizes, or a responsive defect is
reported. Treat responsive behaviour as part of the design, not a final pass.

## 1. Decide per breakpoint what changes

For each key screen, decide what the user needs most on a small screen, then
re-prioritize: reorder, collapse, move to a sheet or tab, or remove decoration.
Shrinking the desktop layout isn't responsive design.

## 2. Techniques

- Fluid containers (`max-width` + padding), `minmax()` and `auto-fit` grids,
  `clamp()` for type and spacing.
- Container queries where a component appears in containers of different widths.
- Images: `max-width: 100%`, `height: auto`, explicit `width` and `height`
  attributes (or `aspect-ratio`) to prevent layout shift, `srcset`/`sizes` for
  large photography.
- Navigation: a few items stay visible; more collapse into an accessible menu
  button (`aria-expanded`, focus management) or a bottom bar on mobile apps.
- Tables: a scroll container with a visible edge or cue, priority columns, or a
  list transformation for small screens.
- Forms: single column on mobile, full-width inputs, a keyboard type matching the
  data.
- Dialogs: full-screen or bottom sheet on small screens. Content scrolls inside,
  and actions stay reachable.
- Touch: targets at least 24×24 CSS px (WCAG 2.2 AA minimum), 44px recommended.
  Don't rely on hover. Avoid fixed elements covering content or focused fields.
- Long content: long words and URLs wrap (`overflow-wrap: anywhere` on
  user-generated text). Test with the longest realistic strings and translated
  text.

## 3. Test viewports

Choose by project and task size:

| Viewport | Represents | Use |
|---|---|---|
| 360 × 740 | small Android | new surfaces, mobile-first products |
| 390 × 844 | common iPhone | default mobile check |
| 768 × 1024 | tablet portrait | layouts with sidebars or grids |
| 1024 × 768 | small laptop or tablet landscape | apps with panes |
| 1440 × 900 | desktop | default desktop check |

A small fix needs only the affected viewport, plus one other. A new surface
under BALANCED: 390 and 1440. Under APEX: all five, plus 320px width for WCAG
1.4.10 reflow if content-heavy.

## 4. What to detect

Horizontal page overflow, clipped or overlapping content, unreadable text,
unreachable controls, sticky headers covering content or focused elements,
off-screen dialogs, broken navigation, and layout shift as images load.

**Intentional scrolling** (carousels, code blocks, wide tables in a scroll
container) isn't a defect when the container is visible, keyboard reachable, and
the page itself doesn't overflow. `scripts/layout_probe.mjs` reports page
overflow and offending elements, and skips elements inside scroll containers.
