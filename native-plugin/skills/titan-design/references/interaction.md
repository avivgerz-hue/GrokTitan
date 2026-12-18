# Interaction and motion

Read this when interaction states, transitions, animation or gestures are in
scope.

## 1. States communicate what is possible and what happened

| State | Purpose | Minimum treatment |
|---|---|---|
| Hover | "this is interactive" (pointer only) | subtle background or underline change |
| Focus-visible | keyboard position | clear outline, 3:1 contrast |
| Pressed/active | "your input registered" | darker or inset within about 100ms |
| Disabled | "not available now" | reduced emphasis, explained nearby when not obvious |
| Selected | current choice | shape, weight or icon change, not color alone |
| Loading | work in progress | spinner, progress or skeleton; keep the layout stable |
| Success / error | outcome | specific message; errors say how to recover |

Prefer disabling with an explanation over hiding actions. For destructive
actions, prefer undo over confirmation dialogs when the action is reversible.

## 2. Motion has a job

Animate to:
- show cause and effect (a pressed button, an item added to a cart);
- show spatial relationships (a panel slides from the side it lives on);
- maintain continuity (list reordering);
- direct attention to one change.

Don't animate:
- every section on scroll;
- long entrances;
- perpetual decoration;
- anything that blocks input.

Never hijack scrolling.

## 3. Motion tokens

Define a few and reuse them:

| Token | Typical value | Use |
|---|---|---|
| `--duration-fast` | 100–150ms | hover, press, small state changes |
| `--duration-base` | 200–250ms | menus, popovers, toasts |
| `--duration-slow` | 300–400ms | panels, page-level transitions |
| `--ease-out` | `cubic-bezier(0.2, 0, 0, 1)` | entering elements |
| `--ease-in-out` | `cubic-bezier(0.4, 0, 0.2, 1)` | moving elements |

Exit animations are shorter than entrances. Choose an interaction personality
in the brief: crisp (tools), gentle (consumer), cinematic (storytelling, used
rarely).

## 4. Implementation

- Prefer CSS transitions and `@keyframes`. Animate `transform` and `opacity`;
  avoid animating layout properties (`width`, `top`) on large elements.
- Respect reduced motion. Replace movement with fades or none:
  `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; scroll-behavior: auto !important; } }`
- Add an animation library only when the project already has one, or when the
  interaction needs it (gesture physics, complex shared-element transitions).
  Ask before adding a dependency.

## 5. Gestures and keyboard

Every gesture (swipe, drag, pinch) has a visible tap or keyboard alternative.
Drag-and-drop lists offer move buttons or keyboard reordering. Document
shortcuts in the UI, such as a help dialog or tooltips.
