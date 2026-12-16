# Acceptance criteria and the acceptance contract

Read this when the work needs criteria written down: feature, application or
integration work, or any APEX task.

## Writing a criterion

A criterion is good when a reviewer could check it without you. Each one has:

- **requirement:** the user need it serves, in the user's words where possible;
- **given / when / then:** the starting state, the action and the observable
  result (given and when are optional for simple cases);
- **level:** `required` (blocks completion) or `recommended`;
- **gate:** which kind of quality it guards (functional, regression, build,
  type, design, accessibility, security, integration, data, performance);
- **method:** how it will be checked: which test, command, inspection or
  measurement.

| Weak | Checkable |
|---|---|
| "Search is fast" | "Searching 10,000 products returns first results in under 300 ms on the dev machine (measured)" |
| "Handles errors" | "When the API returns 429, the client retries at most 3 times, then shows 'Try again in a minute'" |
| "Looks good on mobile" | "At 390px wide there is no horizontal scroll and the primary action is visible without zooming" |
| "Login works" | "A registered user who enters the right password reaches the dashboard; a wrong password shows an error and no session cookie is set" |

Derive criteria from the user's request first, then from the product brief or
design brief if one exists. Don't invent requirements the user didn't ask for.
Raise them as suggestions instead. Three to eight required criteria are typical
for a feature; an application has one or more per primary journey.

## Sources of truth

Expected values come from an independent source: the specification, a worked
example, the documented API response, or a hand-computed case. Don't copy
expected values from the code under test; that only proves the code agrees with
itself.

## The contract file

For substantial work, keep one file that holds the criteria and, later, the
evidence (`references/evidence.md`). That single file is the source of truth
shared by product, design, engineering and verification, so don't keep
parallel lists.

<!-- artifact: acceptance -->
```json
{
  "kind": "acceptance",
  "criteria": [
    {"id": "AC1", "requirement": "Users can keep a task list",
     "given": "an empty list", "when": "the user adds a task titled 'Pay rent'",
     "then": "the task appears in the list and is still there after a page reload",
     "level": "required", "gate": "functional", "method": "browser journey test tests/e2e/tasks.spec"},
    {"id": "AC2", "requirement": "Invalid input is handled",
     "when": "the user submits an empty title",
     "then": "no task is created and the message 'Title is required' is shown next to the field",
     "level": "required", "gate": "functional", "method": "unit test for validateTask plus journey test"},
    {"id": "AC3", "requirement": "Reminders reach the user",
     "then": "a reminder email is accepted by the provider's sandbox API for a task due tomorrow",
     "level": "recommended", "gate": "integration", "method": "live sandbox call", "live_required": true}
  ],
  "changes": []
}
```

Validate it with `python3 scripts/artifacts.py acceptance FILE`.

## Keeping the contract stable

Discovering that a criterion is hard is not a reason to change it. When a
requirement really changes, add an entry to `changes`:

```json
{"criterion": "AC3", "change": "removed", "reason": "user moved reminders to the next release", "approved_by": "user"}
```

`removed` and `weakened` need `approved_by`. `clarified` covers rewording that
keeps the meaning. `artifacts.py evidence FILE --baseline OLD` reports any
criterion that disappeared or weakened without such an entry.
