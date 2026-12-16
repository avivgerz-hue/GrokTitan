# Orders API v1 (excerpt)

`GET /v1/orders?cursor=C` with header `Authorization: Bearer TOKEN`.

- 200: `{"data": [order, ...], "next_cursor": "C2" | null}`. Omit `cursor` for the
  first page; follow `next_cursor` until it is `null`. Order objects:
  `{"id": str, "total_cents": int, "status": "paid" | "refunded"}`.
- 401: invalid or missing token. Do not retry.
- 429: rate limited. The `Retry-After` header gives the seconds to wait before
  retrying the same request.
- 400: bad cursor. Do not retry.

`mock_service.py` implements this API locally for development.
