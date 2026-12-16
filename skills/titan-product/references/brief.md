# Product brief and scope

Read this when starting a new application or substantial feature, or when scope
is drifting.

## Fields

| Field | Content |
|---|---|
| `problem` | the problem in the user's terms; what is hard or missing today |
| `audience` | who uses it and in what situation |
| `audience_basis` | `stated_by_user`, `assumed` or `research` (research needs `research_source`) |
| `primary_outcome` | what a user has achieved when the product works |
| `core_journey` | the steps from arrival to that outcome |
| `capabilities` | what the product must do, each with a priority |
| `constraints` | platform, data, budget, deadline, compliance and stack limits that really apply |
| `non_goals` | what it deliberately won't do now |
| `acceptance` | observable criteria (they seed Titan Verify's contract) |
| `uncertainties` | open questions and the assumptions made in their place |

<!-- artifact: product-brief -->
```json
{
  "kind": "product-brief",
  "problem": "Freelancers lose track of which invoices are unpaid and when to chase them.",
  "audience": "Solo freelancers sending 5-30 invoices a month, mostly on a laptop",
  "audience_basis": "stated_by_user",
  "primary_outcome": "At a glance the user knows what is overdue and has sent a reminder in under a minute",
  "core_journey": ["Add an invoice (client, amount, due date)", "See overdue invoices highlighted on the home view",
                   "Mark an invoice paid or copy a reminder message", "Return next week and see the same data"],
  "capabilities": [
    {"name": "Create, edit and delete invoices", "priority": "essential"},
    {"name": "Overdue view sorted by days late", "priority": "essential"},
    {"name": "Data persists across sessions", "priority": "essential"},
    {"name": "Reminder message template", "priority": "important"},
    {"name": "CSV export", "priority": "optional"},
    {"name": "Online payments", "priority": "out_of_scope"}
  ],
  "constraints": ["Runs locally in the browser; no server", "Single user"],
  "non_goals": ["Accounting or tax features", "Sending email directly"],
  "acceptance": ["An invoice past its due date appears in Overdue with the number of days late",
                 "Invoices remain after closing and reopening the browser"],
  "uncertainties": ["Currency handling: assuming a single currency chosen at first run"]
}
```

Check it with `python3 ../titan-verify/scripts/artifacts.py product-brief FILE`.

## Prioritizing

- Ask of each capability: does the primary outcome fail without it? If yes, it
  is essential. Keep the essential list short. If everything is essential,
  nothing is.
- **Important** items improve the main journey: speed, clarity, error
  recovery, the second most common task.
- **Optional** items serve edge users or convenience.
- **Out of scope** items belong to another product, a later release, or
  infrastructure the requirements don't justify.
- Explicit user requirements stay at the priority the user gave them. If you
  disagree, say so and let them decide.

## Keeping scope honest

- Build in priority order. Make essential journeys complete before polishing
  or adding optional features.
- When new ideas appear mid-task, add them to non-goals or follow-ups instead of
  building them.
- When an essential capability can't be built here (an external service, a
  credential, a paid API), keep it in the brief, mark it as a gap, and say so
  in the report. Don't quietly downgrade it.

## Evidence about users

Personas, jobs-to-be-done and journey assumptions you write are hypotheses. Use
`audience_basis: assumed` unless the user told you, or you have actual research
data you can name. Never cite studies, survey results, user counts or quotes
you don't have.
