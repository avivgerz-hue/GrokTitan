# Design benchmark G: dense professional workspace (settings)

**Rationale (distinct failure mode):** density and state. A is art direction, B and E are
simple flows, D is data display. G stresses 30 interdependent controls, dirty-state
tracking, a review-before-save step, dependent fields and destructive-action confirmation:
the places where a pretty but sparse layout breaks down.

**Starting files:** `fixture/settings.json` (synthetic, 30 settings; count verified by a test).

## Functional acceptance (objective, human or script with a documented hook map)
See `benchmarks/rubrics/functional-checklists.json` (`design-g-settings-workspace`):
search finds a setting; changes are listed before save; discard restores all values;
dependent fields are disabled or hidden when their parent is off (and keep their value);
each validation rule in the fixture produces an error next to its field; Danger-zone
changes need a confirmation; everything works with the keyboard only.

## Responsive and accessibility (objective, partial)
No horizontal overflow at 360, 768, 1440; no unnamed controls; visible focus; contrast on
declared colours. Automated checks are partial and do not establish WCAG conformance.

## Design rubric (human, blinded)
`docs/design-evaluation.md`: functional completeness, hierarchy under density, form
design, state clarity. Do not reward decoration over scannability.

## Limitations
Neutral prompt, no required look. The 30-setting size is intentional; fewer-setting
solutions that hide settings fail the search/navigation check.
