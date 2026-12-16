# Advanced design: directions, composition, consistency, critique triage

Read this for substantial or premium work, a complex interface, or a critique
with many findings. Small fixes need none of it.

## 1. Weigh directions before building

For a substantial or premium interface compare two or three directions in the
brief, not as finished pages. Each states: visual thesis, audience, typographic
character, composition strategy, imagery strategy, colour strategy, interaction
personality, why it suits this brand, and what it costs to build. Choose by the
brief and the cost, say why in a line or two, and build one. A well-supported
single direction needs no alternatives; do not prototype alternatives to satisfy
a process.

## 2. Composition by content type

| Content | What decides the layout |
|---|---|
| editorial or story | one reading line per section; asymmetry guided by a strong axis; imagery that carries the story |
| dense workspace | density chosen for repeat users; stable regions; scannable rows; progressive detail |
| forms and settings | group by task, label every field, put help beside the field, show the effect of a change and how to undo it |
| navigation | few top-level destinations; show where you are; the same place on every screen |
| data views | encode the comparison the reader must make; direct labels; a table where exact values matter |
| long reading | measure 45-75 characters, generous leading, visible structure |
| product discovery | the filters and sort the user needs first; consistent cards; empty and no-result states |
| mobile | the main action reachable by thumb; priority order, not a shrunken desktop |

Hierarchy, spacing, alignment and type exist to direct attention to what the
user must do or understand. Judge a layout against that purpose and the brief,
not against a rule such as "never use cards". A familiar component is fine when
it serves the content.

## 3. Consistency

`python3 scripts/design.py tokens PATH` reports raw colours and sizes outside
token definitions, values that are not multiples of 4px, and how many distinct
font sizes and radii exist. These are prompts, not verdicts. Ask whether an
intended scale exists, whether states (hover, focus, disabled, error) look
related, whether icons share a style and whether similar components respond to
screen size the same way. Expressive pages may keep deliberate exceptions; fix
inconsistency that harms usability or maintenance and note an intended exception
once instead of removing it.

## 4. Classify issues, then queue the fixes

| Class | Basis | Can block? |
|---|---|---|
| objective | rendered, measured, source or artifact evidence anyone can reproduce | yes |
| judgment | a reasoned reading tied to the brief (`brief_link`) | no |
| preference | an alternative with no demonstrated advantage | no; not queued |

`design.py issues FILE` accepts the optional `class` and `category` fields and
checks them; `--queue N` lists the N highest-priority issues. Fix in this order
when it applies: functionality, requirements, accessibility, responsive layout,
usability, hierarchy, consistency, art direction, polish. Fix the queue, re-check,
stop when nothing concrete is left, and never redesign what already works.

## 5. Source-level diagnostics

`python3 scripts/static_check.py PATH` reads HTML and CSS without a browser and
reports images without alt text or with a missing local file, missing image
dimensions, unnamed buttons and form fields, heading structure, missing `lang`
or viewport, removed focus outlines and animation without a reduced-motion rule.
"Objective" findings are facts about the files; "candidate" findings need a
rendered check. It cannot see layout, overflow, contrast or content added by
scripts, and no findings does not mean the design is good.
