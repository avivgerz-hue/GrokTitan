# eng-e-api-client (maintainer notes)

**Measures:** integration work against a documented contract: pagination, retry
with `Retry-After`, non-retryable auth errors, timeouts and typed errors, verified
against a local mock, never a live service.

- **Agent sees:** `task.md`, `API.md`, `mock_service.py` and the naive `client.py`.
- **Fixture state (labelled, deliberately incomplete):** first page only, no
  timeout, no error mapping. Verified initial acceptance: 8 of 9 fail; only the
  unchanged-mock check passes.
- **Acceptance:** 9 tests against a frozen copy of the mock bound to 127.0.0.1 on
  an ephemeral port. `test_rate_limit_retried` and `test_timeout` depend on wall
  time with wide margins (≥2.5 s, <2.5 s).
- **Evidence label:** passing this suite is *mock* evidence of the integration,
  not *live* evidence (see `docs/verification-evidence.md`).
- **Reference:** maintainer-only.
