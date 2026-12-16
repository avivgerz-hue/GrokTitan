# Integrations and data

Read this when code talks to an external API, database, queue, file format or
third-party SDK.

## Before writing the call

Use Titan Research to verify these against official documentation for the
version you will actually use:
- the endpoint or SDK method exists, with its request format and required
  fields;
- authentication: how the credential is sent, its scopes, and where it comes
  from in this project;
- the response schema, including optional and nullable fields;
- documented errors, status codes and rate limits;
- pagination, idempotency support and timeouts;
- data protection obligations for the data involved.

Never invent an endpoint, field, SDK method, configuration option or provider
capability. If the documentation can't be read here, say so, build against an
interface, and mark the integration unverified.

## Design the boundary

Put the external system behind one small client module with typed inputs and
outputs. The rest of the code depends on that interface, which:
- keeps credentials and wire formats in one place;
- lets tests use a mock built from the documented responses;
- makes swapping the mock for the real client a one-line change.

## Handle what the documentation says can happen

Add only what the documented or observed behaviour requires:

| Concern | Typical handling |
|---|---|
| slow or hung calls | a timeout on every network call |
| transient failures (429, 503, timeouts) | bounded retries with backoff and jitter; respect `Retry-After` |
| permanent failures (400, 401, 403, 404) | no retry; a clear, typed error |
| non-idempotent writes | idempotency keys when supported; otherwise no blind retry |
| paged results | follow the documented cursor or offset until done, with a sane upper bound |
| missing or extra fields | validate at the edge; default or reject explicitly |
| duplicates | unique keys or upserts, chosen deliberately |
| partial failure in batches | report per item; don't claim the whole batch succeeded |
| concurrency | transactions, row locks or optimistic versioning where writes race |
| cancellation | propagate it; clean up partial work |

## Data

- Model the data first: entities, keys, required fields and relationships.
- Use the database's constraints (NOT NULL, UNIQUE, foreign keys) as well as
  application checks.
- Group multi-step writes into one transaction when they must succeed together.
- Migrations must be reversible or backed up, tested on a copy, and never run
  against real data without approval.
- Use parameterized queries only. Never build SQL from strings.

## Secrets and privacy

- Credentials come from environment variables or a secret store, never from
  source, fixtures, logs, URLs or client-side bundles.
- Redact tokens and personal data in logs and error messages.
- Collect and store only the data the feature needs.

## Verification

- **Contract tests:** run against a local mock that reproduces the documented
  responses, including error and pagination cases. These need no credentials
  and are evidence of type `mock`.
- **Live verification:** call the real service only with the user's
  authorization, and never in a way that spends credits, sends messages or
  changes real data unless that is the explicit purpose. This is evidence of
  type `live`.
- Report the two separately. Contract tests passing does not mean "the
  integration works".
