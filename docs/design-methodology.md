# Design methodology

Why Titan Design works the way it does. Details are in `skills/titan-design/references/`.

## 1. Direction before decoration

Generic output usually comes from deciding nothing. A **visual thesis** forces
concrete decisions in type, layout, color, imagery and interaction ("condensed
serif headings set like museum labels, one oversized photo per row"), instead of
adjectives ("modern, clean, premium"). `design.py brief` rejects a thesis with
fewer than six non-vague words. That is a crude lexical check: it catches empty
theses, not bad ones.

Archetypes are starting points, not templates. Each one names what it suits, its
failure modes and what it is unsuitable for, so the agent has a reason to reject
one as well as to pick it.

## 2. System before screens

Before building screens, set up a small token set:
- color roles with checked contrast;
- a type scale;
- spacing, radii, elevation and motion tokens.

Doing this first keeps screens consistent and makes later fixes one-line changes.
Existing frameworks and components are reused; the skill never installs a UI
library unprompted.

## 3. Context, not bans

An anti-pattern is a pattern that is usually wrong *here*. Every entry records:
- what it is;
- why it hurts;
- when it is appropriate;
- how to detect it;
- alternatives.

Two entries, dark patterns and unlabeled controls, are never appropriate and say so.

## 4. Evidence-typed critique

Each issue states:
- location;
- observation;
- evidence;
- evidence type;
- impact;
- severity;
- correction;
- verification.

| Evidence type | Example | Can support |
|---|---|---|
| measured | probe overflow, contrast ratio | any severity except preference |
| rendered | an actual screenshot or rendered DOM observed this session | any |
| source | code shows a missing label | any |
| artifact | a provided screenshot or design file | any |
| judgment | "hierarchy feels flat" | high, polish, preference (not blocking) |

The agent never claims to have inspected a screenshot it did not see. Without a
browser, rendered checks are reported as `unsupported`, not passed.

## 5. Bounded refinement

| Severity | Meaning | Action |
|---|---|---|
| blocking | broken function, inaccessible primary action, major layout failure, unmet explicit requirement | must fix |
| high | clear hierarchy, responsive or usability problem users notice | fix within budget |
| polish | minor spacing, alignment, motion or type refinement | fix if cheap |
| preference | an alternative without demonstrated benefit | report; don't churn |

ECO makes a targeted fix. BALANCED does one focused pass. APEX does up to two passes. A pass
stops early when nothing blocking or high remains. A new pass needs new evidence;
re-reading the same code is not new evidence (Core ADR-010).

## 6. Objective versus subjective

Objective checks are:
- contrast;
- overflow at 360, 390, 768, 1024 and 1440px;
- broken images and missing alt text;
- unnamed controls;
- small targets;
- console errors;
- functional tests.

Tools can check these. Subjective qualities can only be judged by people, blinded:
- distinctiveness;
- art-direction fit;
- typographic quality.

The skill never prints a beauty score. See [design-evaluation.md](design-evaluation.md).

## 7. Safety

- The skill never invents image URLs or fabricates testimonials and metrics. It uses
  labelled placeholders instead.
- It never builds deceptive patterns.
- It never hides functional defects for aesthetics.
- The probe loads only local pages and blocks every external request.
