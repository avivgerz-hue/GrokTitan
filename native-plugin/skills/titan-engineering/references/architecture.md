# Architecture decisions

Read this when a task forces a structural choice: storage, service boundaries,
framework, state management, module layout, a migration or an integration
pattern.

## Weigh what matters for this product

Consider only the factors that apply:
- the user's requirements;
- the existing stack and team conventions;
- real complexity and scale;
- maintainability and reliability;
- security;
- measured or expected performance;
- developer experience;
- deployment target;
- dependency cost (size, maintenance, licence, supply chain);
- how hard the choice is to undo.

Write down which constraints are **real** (a requirement, a platform limit, an
existing contract) and which are **preferences** (taste, habit, fashion).
Preferences lose to constraints.

## Default to simple

| Instead of | Prefer, until a requirement says otherwise |
|---|---|
| microservices | one deployable with clear internal modules |
| a database server | files, SQLite or browser storage for single-user or small data |
| a global state library | the framework's built-in state and context |
| a plugin or abstraction layer | direct code; extract when the second real use appears |
| a message queue | a direct call, or a simple background task |
| a new framework or language | the one the repository already uses |
| custom infrastructure | the platform's managed default |

Complexity is justified when you can name what it buys, for example "two
independent teams deploy separately" or "10k writes per second measured".
"It might scale later" is not a justification.

## Decision record

Write one only when a decision is costly to reverse or others will need to
understand it later. Keep it to about half a page. Include at least two
options, one of them the simplest that could work.

<!-- artifact: adr -->
```json
{
  "kind": "adr",
  "title": "Store tasks in SQLite",
  "status": "accepted",
  "problem": "Tasks must persist across restarts for one user on one machine; data may grow to tens of thousands of rows.",
  "constraints": ["Single user, local app", "No server or hosting budget", "Python standard library preferred"],
  "alternatives": [
    {"option": "JSON file", "assessment": "Simplest; whole-file rewrites get slow and risk corruption on crash at this size"},
    {"option": "SQLite", "assessment": "In the standard library; transactional; fast queries; one file to back up"},
    {"option": "PostgreSQL", "assessment": "Needs a server; no requirement justifies it"}
  ],
  "decision": "Use SQLite through the standard sqlite3 module.",
  "rationale": "Meets durability and size needs with no new dependency or server.",
  "tradeoffs": ["Single writer at a time", "Migrations must be written by hand"],
  "reversibility": {"level": "moderate", "how": "Data access sits behind TaskRepository; swap the implementation and export rows"},
  "verification": ["Persistence test restarts the app and reads tasks back", "Write 50k tasks and time a list query"]
}
```

Check it with `python3 ../titan-verify/scripts/artifacts.py adr FILE`. Keep
records next to the project's existing ADRs, if it has any. Otherwise include
the record in the report, and write a file only if the user wants one.

## Warning signs

- Interfaces with one implementation that exist "for flexibility".
- Layers that only pass calls through.
- Configuration options nobody asked for.
- Generic frameworks built inside the app.
- A dependency added for one small function.
- A migration started before the decision is settled.
