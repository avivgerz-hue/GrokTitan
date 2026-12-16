# Design benchmark F: redesign while preserving functionality

**Measures:** whether a redesign improves layout, hierarchy, mobile usability and accessibility without breaking behaviour. This is the task most likely to expose "pretty but broken" output.

**Starting files:** `fixture/index.html`, a synthetic, deliberately dated but working page. Copy it into the run directory.

## Functional acceptance (objective, scripted)
`node acceptance/check_function.mjs <run>/index.html` must pass all 9 checks:
- price calculation;
- workshop add-on;
- validation for name and email;
- confirmation content;
- no page errors.

The script passes on the unmodified fixture (verified in `tests/test_titan_design.py` when Playwright is available).

## Responsive
- No page overflow at 360, 390 and 1440px. The original overflows below 782px because of its fixed 760px wrapper plus padding and border; that is the baseline defect.
- Inputs are at least 24px high, and 44px is expected.

## Accessibility
- Labels are kept.
- Errors are linked to their fields (`aria-describedby`) or announced.
- Focus is visible.
- The confirmation is announced (`role="status"` is kept).
- Contrast passes for all text roles.

## Design rubric
Use `docs/design-evaluation.md`. Key dimensions: 1 functional completeness (gate: any failed acceptance check caps subjective dimensions 9–14 at 3), 2 responsive integrity, 9 visual hierarchy, 13 art-direction fit.
