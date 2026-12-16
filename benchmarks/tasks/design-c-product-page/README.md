# Design benchmark C: e-commerce product page

**Measures:** commerce decision layout (buy box), variant states including out of stock, mobile-first behaviour, honest handling of missing imagery and real reviews only.

## Functional acceptance (objective)
1. Selecting a finish updates the selected state. "Graphite" shows as out of stock and can't be added.
2. Quantity changes update the total (1895 × n DKK, formatted).
3. Add to cart increments the cart count and shows a confirmation.
4. Exactly the four supplied reviews appear. No invented reviews, ratings or counts.
5. No console errors, no broken images, no external image URLs.

## Responsive
- No overflow at 360, 390, 768 and 1440px.
- At 390×844, price, finish selection and the add-to-cart action are visible or reachable without leaving the product context (for example a sticky bar).

## Accessibility
- Finish swatches have text labels.
- Selected state is not color-only.
- Quantity control is labelled.
- Contrast passes for all text roles.

## Design rubric
Use `docs/design-evaluation.md`. Key dimensions: 1 functional completeness, 9 visual hierarchy, 14 interaction quality, 13 art-direction fit, 8 content honesty.
