# Design benchmark D: data-intensive analytics dashboard

**Measures:** layout organized around the managers' questions, density, tabular typography, accessible charts, filters and table.

## Functional acceptance (objective)
1. The CSV loads and the totals match an independent computation from the same CSV (the acceptance script recomputes yesterday's orders and revenue for each region).
2. Region and channel filters update every panel and the table.
3. The table can be sorted by at least revenue and orders.
4. No console errors, and no external requests (layout_probe `blockedExternalRequests` empty).

## Responsive
- No page overflow at 768 and 1440px.
- At 390px the table is inside a scroll container or transformed (page overflow 0).

## Accessibility
- Charts have text alternatives or an adjacent data table.
- Series are not distinguished by color alone.
- Numbers use tabular figures (CSS check).

## Design rubric
Use `docs/design-evaluation.md`. Key dimensions: 1 functional completeness (figures must match the CSV), 9 visual hierarchy, 10 typography, 11 color and surface. Vanity metrics with no comparison count against visual hierarchy.
