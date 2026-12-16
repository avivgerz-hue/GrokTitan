"""Parse human durations such as "90s", "5m", "1h30m" or "2d 4h" into seconds."""
import re

UNITS = {"d": 86400, "h": 3600, "m": 60, "s": 1}
_PART = re.compile(r"\s*(\d+)([dhms])\s*")


def parse_duration(text: str) -> int:
    text = text.strip().lower()
    if not text:
        raise ValueError("empty duration")
    total, pos, seen = 0, 0, set()
    while pos < len(text):
        m = _PART.match(text, pos)
        if not m:
            raise ValueError(f"invalid duration: {text!r}")
        number, unit = m.groups()
        if unit in seen:
            raise ValueError(f"unit {unit!r} repeated in {text!r}")
        seen.add(unit)
        total += int(number) * UNITS[unit]
        pos = m.end()
    return total
