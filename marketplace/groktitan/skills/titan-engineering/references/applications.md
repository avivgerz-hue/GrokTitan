# Building complete applications

Read this for a new application or a major new subsystem. The target is working
software whose main journeys a user can complete, not screens that imitate it.

## 1. Define what "working" means

Before choosing a stack, establish these, briefly. Titan Product's brief holds
them when it is active, so don't duplicate it.

- primary user journeys (two to five), each from start to visible outcome;
- functional requirements per journey, and the data each one creates, reads,
  changes or deletes;
- boundaries: what runs where (browser, server, device), and what is out of
  scope;
- integrations, and whether real access to them exists here;
- error scenarios that matter: invalid input, network failure, empty data,
  permission denied;
- security and privacy needs: authentication, authorization, personal data,
  secrets;
- accessibility and device targets;
- deployment constraints: static host, server, offline, platform limits;
- acceptance criteria (Titan Verify).

## 2. Decide the few things that are hard to change

Data model and storage, the client/server split, the authentication approach,
and the framework. Choose the simplest option that meets the requirements and
the user's existing stack. A single-user tool can store data in a file or the
browser's storage. A multi-user app needs a server and real authentication.
Record non-obvious decisions (`references/architecture.md`).

## 3. Build one vertical slice first

Pick the most important journey and make it work through every layer:

user action → input validation → application logic → data operation → response
→ updated interface → check that it works.

For a task manager, for example: create a task in the UI → validate the title →
save it → reload and see it persist. That slice proves the stack, the data path
and the tooling before effort spreads across screens.

## 4. Grow by increments

Add the remaining journeys one at a time, each working end to end before the
next. Then handle edit/delete, empty states, error recovery, loading feedback
and validation messages. These are part of the journey, not polish. Commit
points between increments make problems easy to isolate.

## 5. Verify the journeys, not the pages

Walk each journey as a user would, including reloads and invalid input, with
automated tests where the project supports them. Check that persistence really
persists, and that every button and link reaches a working destination.

## Honesty about what exists

Never deliver:
- a backend that pretends to save data;
- invented endpoints, or a database "connection" that is an in-memory array
  posing as a database;
- authentication that accepts any password;
- buttons with no effect;
- mock data presented as real.

Allowed, when labelled in the code and in the report:
- seeded demo data, marked as demo;
- an in-memory store, described as non-persistent;
- a mock of an external service, behind the same interface the real client
  will use;
- an unbuilt feature, shown as disabled or omitted, never faked.

When a required service is unavailable (no credentials, no network, paid API
not authorized), build and test everything else behind a clear interface, give
a stand-in only if it is labelled, and list the missing integration as
unverified.

## Report

List each journey with its status (functional, prototype, mock integration,
unimplemented or verified live) and the evidence. Give the run command and any
configuration the user must supply.
