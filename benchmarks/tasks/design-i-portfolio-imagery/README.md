# Design benchmark I: photography-led portfolio

**Rationale (distinct failure mode):** imagery-led art direction with mixed aspect ratios
(landscape, portrait, panoramic, square). The risks are layout shift, distortion and
cropping, image-first hierarchy, and restraint ("the pictures should be the loudest
thing"). Benchmark A is typographic and has no images; C has no images either.

**Starting files:** `fixture/projects.json` and 24 SVG files in `fixture/images/` (original
synthetic placeholders generated for this repository; no third-party assets). Image
dimensions are recorded in the JSON so that layout shift and aspect-ratio handling can be
checked.

## Functional acceptance
See `benchmarks/rubrics/functional-checklists.json` (`design-i-portfolio-imagery`): all
six projects browsable; a project shows its four images and statement; keyboard and
touch movement between images; contact form validation and confirmation; every image has
an accessible name (alt text from the fixture or equivalent).

## Responsive (objective)
No horizontal overflow at 360, 390, 768 and 1440 px; 

## Accessibility and image checks (objective, partial)
No broken images; every image has an accessible name; images keep their aspect
ratio (computed width/height within 1% of natural); no layout shift from late-loading
images where width/height or aspect-ratio is reserved.

## Design rubric (human, blinded)
Art-direction coherence, image presentation, restraint, typography, and interaction
quality. The brief asks for quiet work; louder is not better.

## Limitations
SVG placeholders are not photographs, so colour handling and image weight behaviour for
real photography are not tested.
