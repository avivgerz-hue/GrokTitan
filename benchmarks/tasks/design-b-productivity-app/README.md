# Design benchmark B: professional productivity application

**Measures:** density and calm for repeated use, interaction states (empty, filtered-empty, undo), keyboard support, a consistent component system.

## Functional acceptance (objective, scripted with Playwright)
1. Create a task. It appears under "To do", and persists after a reload.
2. The assignee filter narrows the list. The filtered-empty state shows a message.
3. Marking a task done moves it to "Done".
4. Delete, then undo, restores the task. After the undo window closes, it is gone.
5. No console errors.

## Responsive
No page overflow at 390×844 and 1440×900. The primary action is reachable at 390px.

## Accessibility
- All controls are named.
- Focus is visible.
- Every action works with the keyboard only (manual check).
- Status is not conveyed by color alone.

## Design rubric
Use `docs/design-evaluation.md`. Key dimensions: 1 functional completeness, 9 visual hierarchy, 14 interaction quality, 2 responsive integrity, 5 keyboard and focus.

## Resources
As in benchmark A.
