# Design benchmark H: accessibility-focused public service

**Rationale (distinct failure mode):** inclusive access under real constraints: plain
language, error recovery, a multi-step transaction with a review step, and users who rely
on assistive technology. Other tasks treat accessibility as one criterion; here it is the
primary product requirement, and decoration cannot compensate for failure.

**Starting files:** none. The fictional city and rules are synthetic.

## Functional acceptance
See `benchmarks/rubrics/functional-checklists.json` (`design-h-public-service`): every
step completable by keyboard; going back keeps answers; each required field has a visible
error that names the problem and how to fix it; errors are summarised and reachable;
contact field matches the chosen preference; the review step lists every answer with a
way to change it; submission shows a reference number and next steps; the form can be
completed twice in a row.

## Responsive (objective)
No horizontal overflow at 320, 360, 390, 768 and 1440 px; the page reflows at 320 px without two-dimensional scrolling.

## Accessibility (objective, partial)
Unnamed controls 0; every input has a programmatic label; visible focus; contrast on
declared colours; target size at least 24px (44px expected); reflow at 320px without
horizontal scrolling. These automated checks are partial. They do not establish WCAG
conformance; human review with assistive technology is a separate, pending activity.

## Design rubric (human, blinded)
Plain-language quality, error-message quality, step clarity, and trust. Do not reward
visual flourish. The rubric does not assume any particular visual style.

## Limitations
No real service or data. Screen reader behaviour cannot be verified by the local tools.
