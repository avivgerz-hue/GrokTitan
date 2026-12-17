"""Parse human durations such as "90s", "5m", "1h30m" or "2d 4h" into seconds."""
import re

UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}
_PART = re.compile(r"(\d+)([dhms])")


def parse_duration(text: str) -> int:
    text = text.strip().lower()
    if not text:
        raise ValueError("empty duration")
    parts = _PART.findall(text)
    if not parts:
        raise ValueError(f"invalid duration: {text!r}")
    total = 0
    for number, unit in parts:
        total += int(number) * UNITS[unit]
    return total
