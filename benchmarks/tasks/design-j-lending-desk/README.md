# Design benchmark J: functional lending desk (scope level 4)

**Rationale (distinct failure mode):** a functional application with connected user
journeys and business rules under repeated use. Earlier tasks test art direction, density,
accessibility or one flow; here the outcome depends on state transitions (available, on
loan, needs repair), rule enforcement with understandable errors, loading/empty/error
states, and persistence. A beautiful desk that lets a member exceed their allowance fails
functionally and must be reported as such, separately from its visual scores.

**Starting files:** `fixture/desk.json` (synthetic). No external assets or photographs.

## Functional acceptance
See `benchmarks/rubrics/functional-checklists.json` (`design-j-lending-desk`): search and
category filter; availability shown with the due date; lending enforces allowance, the
14-day limit and repair status; deposit shown before confirming; return records condition
and removes a needs-repair tool from availability; history newest first; overdue list;
state survives reload; reset works; loading, empty and error states exist.

## Responsive and accessibility (objective, partial)
No horizontal overflow at 768 and 1024 px (tablet) and 360 px; every control named; focus
visible; contrast on declared colours; target size suited to touch. These automated checks
do not establish WCAG conformance.

## Design rubric (human, blinded)
Information hierarchy for repeated use, speed of the common path, clarity of errors,
component consistency, and fit for a shared tablet. The rubric assumes no visual style.
Report the functional results and the subjective scores separately; a failed functional
check must not hide or reduce a subjective score in the record.
