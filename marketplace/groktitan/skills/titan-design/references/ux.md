# UX decisions for flows

Read this for forms, checkout, onboarding, settings, search or any multi-step
task.

## 1. Map the task before the screens

Write down:
- the primary goal;
- the main journey (entry → steps → confirmation);
- secondary tasks;
- the information needed at each step;
- likely friction (unfamiliar terms, missing information, errors, waiting);
- the feedback each step needs.

Mark which of these are **assumptions** and which come from user research or
data the user supplied. Don't present assumptions as findings.

## 2. Principles that decide most cases

- **Obvious next action:** one primary action per step, labelled with its outcome.
- **Ask only what you need:** remove fields that don't change the outcome; defer
  account creation (guest checkout) where the product allows it.
- **Show progress:** step indicators for three or more steps; preserve entries
  when moving back.
- **Prevent errors, then explain them:** constraints and examples before input;
  specific inline errors after; an error summary on submit for long forms.
- **Recognition over recall:** show choices and previous values; don't make users
  remember codes from a previous screen.
- **User control:** undo, cancel, edit before confirming; destructive actions
  named and separated.
- **Consistent terms:** the same word for the same thing everywhere; use the
  user's vocabulary, not internal jargon.
- **Honest feedback:** loading means loading, success means done, errors say what
  failed.

## 3. Patterns

- **Checkout:** cart summary always visible; total cost, taxes and shipping shown
  before the final step; payment last; a confirmation page with order details and
  next steps.
- **Onboarding:** deliver value before asking for setup; skippable steps; no
  forced tours.
- **Settings:** grouped by user intent; save model visible; changes confirmed.
- **Search:** forgiving matching, visible filters with counts, recent searches,
  helpful no-result states.
- **Empty states:** explain and offer the first action.

## 4. Never ship deceptive patterns

- fake countdowns or scarcity;
- pre-ticked add-ons;
- costs hidden until the end;
- confirmshaming ("No, I don't like saving money");
- disguised ads;
- hard-to-find cancellation;
- forced continuity without notice;
- fabricated reviews, user counts or testimonials;
- notifications that pretend to be messages.

If the user asks for one, explain the risk and offer an honest alternative.
