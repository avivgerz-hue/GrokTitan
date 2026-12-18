# Art direction: from brief to visual thesis

Read this before designing a new surface or a redesign, or when the brand must be
interpreted. The output is a short design brief. Every later decision is checked
against it.

## 1. Inspect what exists first

Before inventing anything, look for brand guidelines, a logo, existing CSS
variables or a theme file, a component library, product copy and screenshots.
**Existing identity wins.** Extend it, and change it only where the user asked
or where it fails accessibility. Then say what you changed and why.

## 2. Answer seven questions, in one line each

| Question | Look for |
|---|---|
| Product | What it is, the problem it solves, the price point |
| Audience | Who, their expertise, devices, context (rushed, relaxed, stressed) |
| Brand | Personality as **behaviour**: "speaks plainly, never jokes about money" beats "trustworthy" |
| Context | The content that really exists, its volume, languages, devices |
| Purpose | What the user should understand, feel and do, in that order |
| Visual language | Type, composition, color, density, imagery and motion that serve the purpose |
| Constraints | Assets, components, framework, accessibility level, performance, deadlines |

If an answer would change the design and can't be inferred, ask one question. If
the user wants speed, otherwise assume, and record the assumption in the brief.

## 3. Pick a direction

Run `python3 scripts/design.py archetypes --product <category>` to see matching
directions. If Python is unavailable, scan `data/archetypes.json` for the
`suits` lists. Choose one archetype, or blend at most two with a stated reason
("photo-commerce browsing with luxury-editorial product storytelling"). An
archetype is a starting point. Adapt every value to this product.

Archetypes are not mandatory. A product with a strong existing identity, or an
unusual concept, may need a direction no archetype describes. Write it directly.

## 4. Write the visual thesis

One or two sentences that name **specific decisions** in type, composition,
color, imagery and interaction. Another designer should be able to build from it.

- Weak: "Modern, clean and premium with a sleek, innovative feel."
- Strong: "A field-guide catalogue: condensed sans headings set like specimen
  labels, a two-column grid that pairs each product photo with its specification
  table, khaki and ink neutrals with signal orange only for purchase actions."
- Strong: "A calm clinical workspace: one legible sans at 16px, a single reading
  column for each patient task, color reserved for status with icons and text,
  no decorative motion."

Test the thesis. If you swap the product name for a competitor's and it still
fits perfectly, it isn't specific enough.

## 5. The design brief format

Keep it to about 15 lines. Under APEX, write it in the response or in a file the
user wants. Under BALANCED, a few lines in the plan are enough.
`python3 scripts/design.py brief FILE` checks it.

```markdown
- **Product purpose:** <one line>
- **Primary audience:** <who, context, devices>
- **Key journey:** <entry → main action → confirmation>
- **Visual thesis:** <1–2 sentences of concrete decisions>
- **Archetype:** <id, or "custom">
- **Typography:** <families or stacks, scale ratio, base size, numerals>
- **Color strategy:** <neutrals, accent roles, semantic colors, theme(s)>
- **Layout strategy:** <grid, density, key breakpoints and what changes>
- **Imagery:** <source and treatment, or "none">
- **Interaction:** <feedback style, motion budget, reduced-motion behaviour>
- **Accessibility:** <target level, known risks>
- **Design risks:** <what could make this fail for this audience>
- **Acceptance criteria:** <observable checks: renders without overflow at 360 and 1440px, primary action visible at 390px…>
```

## 6. Keep the direction stable

During refinement, fix defects within the thesis. Change direction only when
evidence shows it fails the brief (for example, users can't find the main
action because of the concept itself). Say so explicitly, and expect to redo
the affected screens.

## 7. Originality without copying

References from other sites are for principles: why something works. Don't
reproduce another company's identity, layout or assets. Distinctiveness comes
from this product's content and audience, not from novelty effects.
