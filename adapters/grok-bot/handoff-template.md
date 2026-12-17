# Build handoff template

Fill each section. Keep it self-contained: a delegated Grok Build Cloud Agent
sees this text, not your Bot's saved skills or conversation. Remove anything
you would not put in a public document (keys, internal URLs, customer data).

## 1. Product brief
- Audience:
- Problem:
- Main outcome (one sentence):
- Out of scope:

## 2. Design direction
- Tone and look:
- Key screens:
- Accessibility basics that must hold: readable contrast, keyboard use, labelled controls

## 3. Functional requirements
| Requirement | Priority (essential / important / optional) |
|---|---|

## 4. Architecture constraints
- Existing repository (name, or "none"):
- Languages, frameworks, hosting limits:
- Data that must not be stored:

## 5. Acceptance contract
| Requirement | Given / When / Then | How it is checked |
|---|---|---|

## 6. Verification expectations
- Report each check that was run and its result.
- Name anything that could not be verified instead of calling it done.
- Do not change a requirement to make a result pass.

## 7. If this updates an earlier handoff
Skip this for a first handoff. Otherwise list only what changed; point to the earlier
document instead of copying it.
- Earlier handoff (name or date):
- Requirements added or changed:
- Decisions that still stand:
- Earlier checks that may be out of date (and why):

## 8. Where GrokTitan applies
- Does the target repository already contain GrokTitan skills (for example under
  `.agents/skills/` or `.cursor/skills/`)? yes / no / unknown
- If no or unknown, the delegated agent works from this document alone.
