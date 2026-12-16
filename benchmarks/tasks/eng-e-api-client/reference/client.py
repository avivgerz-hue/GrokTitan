"""Client for the Orders API (see API.md)."""
from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class AuthError(ApiError):
    pass


class RateLimitError(ApiError):
    pass


class ApiTimeout(ApiError):
    pass


def _retry_after(headers) -> float:
    try:
        return max(0.0, float(headers.get("Retry-After", "1")))
    except ValueError:
        return 1.0


def _get(url: str, token: str, timeout: float, max_retries: int, sleep=time.sleep) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                raise AuthError("invalid or missing token", 401) from exc
            if exc.code == 429:
                if attempt == max_retries:
                    raise RateLimitError(f"rate limited after {max_retries} retries", 429) from exc
                sleep(_retry_after(exc.headers))
                continue
            raise ApiError(f"HTTP {exc.code}", exc.code) from exc
        except (TimeoutError, socket.timeout) as exc:
            raise ApiTimeout(f"no response within {timeout}s") from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                raise ApiTimeout(f"no response within {timeout}s") from exc
            raise ApiError(f"connection failed: {exc.reason}") from exc
    raise AssertionError("unreachable")


def fetch_orders(base_url: str, token: str, timeout: float = 10.0, max_retries: int = 3,
                 query: dict | None = None) -> list[dict]:
    orders: list[dict] = []
    cursor = None
    while True:
        params = dict(query or {})
        if cursor is not None:
            params["cursor"] = cursor
        url = f"{base_url.rstrip('/')}/v1/orders"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        page = _get(url, token, timeout, max_retries)
        orders.extend(page["data"])
        cursor = page.get("next_cursor")
        if cursor is None:
            return orders
