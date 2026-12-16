# Design benchmark E: mobile-first consumer application

**Measures:** a mobile-first information architecture, thumb reach, touch target sizes, warm consumer tone without clutter, and empty and success states.

## Functional acceptance (objective)
1. Add a plant with a 3-day interval, last watered 3 days ago. It appears in "Today".
2. "Watered" removes it from "Today" and updates the last-watered date.
3. The detail screen shows all fields. Data persists across a reload.
4. The empty "Today" state explains what to do next.
5. No console errors.

## Responsive
- No page overflow at 360×740 and 390×844.
- Primary actions are within the lower two-thirds of the screen at 390×844 (measured bounding box).
- Usable at 1440×900.

## Accessibility
- Targets at least 24×24px (layout_probe `smallTargetCandidates` reviewed); 44px is expected for the primary actions.
- Form fields are labelled.
- Gestures, if used, have button alternatives.

## Design rubric
Use `docs/design-evaluation.md`. Key dimensions: 2 responsive integrity, 6 target size, 14 interaction quality, 13 art-direction fit, 5 keyboard and focus.
