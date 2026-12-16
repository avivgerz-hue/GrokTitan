"""Retry planning for shipper."""


def plan(cfg):
    """Return the timeout for each attempt (retries + 1 attempts)."""
    return [cfg["timeout"] for _ in range(cfg["retries"] + 1)]
