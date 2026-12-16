"""Retry planning for shipper."""


def plan(cfg):
    """Return the timeout for each attempt."""
    return [cfg["timeout"] for _ in range(cfg["retries"])]
