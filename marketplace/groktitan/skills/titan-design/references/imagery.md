# Imagery, icons and assets

Read this when photography, illustration, icons, logos or diagrams must be
chosen, placed or replaced.

## 1. Source honestly

Use assets in this order:
1. assets in the project or supplied by the user;
2. assets the user has the rights to, or licensed resources they approve;
3. an image-generation or design tool the host actually provides, used only
   with authorization;
4. a clearly labelled placeholder.

- Never invent image URLs, hotlink random sites, or present a placeholder as
  final branded imagery.
- Don't claim to have generated images if no such tool exists.
- List missing assets in the report.
- Don't reproduce another company's logo, product photos, illustrations or
  distinctive visual identity.

## 2. Images serve the concept

Each image should show the product, its use, its people or its result. If an
image adds nothing, leave it out. Stock photography that could fit any company
weakens the design.

- Keep a consistent treatment: lighting, crop, color grade, background.
- Use one aspect-ratio system, for example 4:5 for products, 16:9 for media,
  1:1 for avatars. Use `object-fit: cover` with a deliberate `object-position`.
- Text over images needs a scrim or a solid area, and a contrast check at the
  worst point.

## 3. Icons

One icon set, one style (outline or filled), one stroke weight, and a small
size scale (16, 20, 24). Align icons optically with text. Icons support labels;
icon-only controls need accessible names, and tooltips for uncommon icons.
Prefer inline SVG or the project's icon component over icon fonts.

## 4. Illustration and diagrams

Commissioned or system-based illustration needs a defined style and owner.
Diagrams that explain how the product works usually beat decorative art. Build
simple diagrams in SVG or HTML so they stay sharp and editable.

## 5. Performance

- Explicit `width`/`height` or `aspect-ratio` to prevent layout shift.
- `loading="lazy"` for below-the-fold images; never lazy-load the main hero image.
- Modern formats (AVIF or WebP with fallback) through the project's pipeline;
  `srcset`/`sizes` for large images.
- Compress, and don't ship multi-megabyte originals.

## 6. Alternative text

Describe the purpose in context: "Walnut desk with two drawers, shown in a home
office" rather than "image of desk". Decorative images get `alt=""`. Logos give
the company name. Charts get a summary of the insight plus a data table or link.
