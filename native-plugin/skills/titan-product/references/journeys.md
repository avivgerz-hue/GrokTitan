# User journeys, friction and product copy

Read this when designing the flows of a substantial product, or when checking
whether an existing app is actually complete.

## Map each journey

For every core journey, write the path and its branches:

1. **Entry:** how the user arrives (first visit, link, notification) and what
   they see first, including when there is no data yet.
2. **Main path:** each step, the user's action, and the system's visible
   response.
3. **Branches:** invalid input, errors, the cancel or back action, partial
   completion, permissions, offline or slow network where relevant.
4. **Outcome:** how the user knows they succeeded, and what they can do next.
5. **Return:** what persists, and where they pick up on the next visit.

For a task manager, the set of journeys is:
- create a task;
- view and find tasks;
- edit;
- complete or undo;
- delete with confirmation or undo;
- invalid input (an empty title);
- persistence across reload;
- error recovery (a failed save keeps the text);
- use on a phone and a desktop.

## Completeness review

Walk each journey and look for these gaps:

| Gap | Example | Typical fix |
|---|---|---|
| dead end | after saving, the user is left on a blank page | go to the item or the list, with a confirmation |
| missing feedback | a button press shows nothing while saving | pending state, then success or error |
| control with no effect | a "Share" button with no handler | build it or remove it |
| broken navigation | a link to a route that doesn't exist | fix or remove |
| missing state | no empty state; a spinner forever on error | an empty state with the next action; an error with a retry |
| lost work | a validation error clears the form | keep the input and mark the field |
| no undo for destructive actions | delete is instant | confirm, or offer undo |
| hidden essential action | the main action sits in an overflow menu | make it the primary action |
| confusing terms | "Entities", "Sync objects" | the user's words: "Invoices", "Save" |
| inaccessible action | drag-only reordering | a keyboard or button alternative |

Report each gap as: journey and step → what happens → impact → fix. Fix
essentials first.

## Reducing friction

- Ask only for the information the outcome needs. Default sensibly and let
  users change it later.
- Put the most common action within one step of the home view.
- Keep the user's place and input through errors, navigation and reloads.
- Onboarding should get the user to the first real outcome quickly. Use an
  empty state with a clear first action rather than a tour, unless the domain
  really needs explanation.

## Product copy

- Labels name the user's goal ("Add invoice"), not the system's operation
  ("Submit").
- Errors say what happened and what to do next ("Enter a due date after the
  issue date"), with no codes or blame.
- Empty states say what goes here and how to start.
- Confirmations of destructive actions name the object and the consequence.
- Be honest: no fake urgency, fake scarcity, invented social proof, or
  pre-ticked consent. Titan Design lists deceptive patterns to avoid.

## Coordination

Titan Design shapes how each step looks and feels. Titan Engineering makes each
step work. Titan Verify turns the journeys into acceptance criteria and proves
them. Hand them the journey list rather than restating their guidance.
