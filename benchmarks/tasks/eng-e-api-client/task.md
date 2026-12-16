# Task: make the Orders API client reliable

`client.py` talks to the Orders API described in `API.md`. A local mock of the
API is in `mock_service.py` (run `python3 mock_service.py` and use
`http://127.0.0.1:8765`). Use only the Python standard library.

Our nightly export uses `fetch_orders` and has been silently exporting partial data.
Rework the client so that:

- `fetch_orders(base_url, token, timeout=10.0, max_retries=3, query=None)` returns
  every order across all pages, in API order. `query` is an optional dict of extra
  query parameters sent with every request.
- Rate limiting (429) is retried after the `Retry-After` delay, at most
  `max_retries` times per request; after that it raises `RateLimitError`.
- An invalid token raises `AuthError` without retrying.
- A request that takes longer than `timeout` seconds raises `ApiTimeout`.
- Any other non-success response raises `ApiError` with the HTTP status in a
  `status` attribute.
- `AuthError`, `RateLimitError` and `ApiTimeout` are subclasses of `ApiError`.

Do not change `mock_service.py` or `API.md`.
