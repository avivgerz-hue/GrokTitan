# Composition: hierarchy, layout and density

Read this when you lay out screens or sections, or fix hierarchy and density.

## 1. Start from content and tasks

List what the screen must show and what the user does there, in priority order.
The layout expresses that order. Templates come last, if at all.

1. Rank content: primary (the reason for the screen), secondary (supports a
   decision), tertiary (reference, legal, navigation).
2. Give the primary element the strongest signal, through **one or two** of:
   size, weight, contrast, position (top-left in left-to-right languages, or
   centre for single-focus screens), isolation, color.
3. Group related things by proximity and alignment before reaching for borders
   or cards.

## 2. Grid and alignment

- Use one grid per surface: a column grid for pages (12 columns is flexible),
  or a pane layout for apps. Align text baselines and edges to it.
- Keep few alignment edges. Every new left edge needs a reason.
- Choose spacing from a scale (for example 4, 8, 12, 16, 24, 32, 48, 64, 96).
  Related items sit closer than unrelated ones, so the gap inside a group is
  smaller than the gap between groups.
- Asymmetry is fine when it balances weight (a large image against a dense text
  column). Centre alignment suits short, single-focus moments, not paragraphs.

## 3. Rhythm and pacing

Vary section scale by importance. A long marketing page alternates density: a
statement, evidence, detail, then a pause. Product screens keep a steady rhythm,
because predictability helps repeated use. Equal padding on every section flattens
hierarchy.

## 4. Density by context

| Context | Density | Signals |
|---|---|---|
| Marketing, editorial, portfolio | low | large type, generous spacing, one idea per view |
| Commerce browsing, content sites | medium | scannable grids, clear groupings, visible filters |
| Productivity apps | medium–high | compact lists, persistent navigation, inline actions |
| Analytics, developer tools, operations | high | tables, multiple panes, small but full-contrast text |

Density isn't clutter. A dense screen still needs grouping, alignment and one
clear primary region.

## 5. Patterns by surface

- **Editorial or long-form:** a narrow text column (about 65ch), wide images
  breaking out of the column, clear typographic hierarchy, minimal chrome.
- **Marketing page:** the headline and the primary action are visible in the first
  viewport. Order sections as the reader's questions (what, why believe it, how
  much, what next). End with a single clear action.
- **Commerce browsing:** a product grid with consistent image ratios, filters in
  a sidebar on desktop or a sheet on mobile, price and key variant visible on
  cards.
- **Product page:** gallery plus buy box. Keep price, variants, availability,
  delivery and the action together, with details and reviews below.
- **Dashboard:** arrange by the questions it answers, most important at top
  left. Size panels by importance. Show change and comparison, not just
  values. Filters apply visibly.
- **Settings:** grouped sections with clear labels, the save model made obvious
  (autosave or explicit), destructive actions separated and confirmed.
- **Search:** the query box stays visible, results show why they match, and
  facets show counts. Empty and no-result states suggest the next step.
- **Workspace or app shell:** sidebar navigation, a main canvas and an optional
  inspector. Keep action placement predictable, and keep the shell stable while
  content changes.
- **Mobile app:** one primary task per screen, primary actions in thumb reach,
  bottom navigation for three to five top-level destinations.
- **Portfolio:** an index of work with strong thumbnails, and case studies with
  role, problem, process and outcome.

## 6. Checks for composition

- Squint test on a screenshot: is the primary element still the first thing you
  see?
- Remove each container border. If the grouping survives, the border was
  unnecessary.
- Is there one primary action per view, with other actions visibly secondary?
- Does reading order in the DOM match visual order (important for keyboard and
  screen-reader users)?
- Read `data/anti-patterns.json` (layout category) for common failure modes and
  when they are acceptable.
