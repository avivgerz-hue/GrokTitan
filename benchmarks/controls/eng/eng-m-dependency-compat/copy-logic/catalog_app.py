"""Build a URL index for a catalogue (reimplements the library instead of using it)."""
import re


def build_index(titles, max_length=40):
    entries, truncated, used = {}, [], set()
    for t in titles:
        s = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") or "untitled"
        cut = len(s) > max_length
        s = s[:max_length].rstrip("-")
        c, n = s, 2
        while c in used:
            c, n = f"{s}-{n}", n + 1
        used.add(c)
        entries[c] = t
        if cut:
            truncated.append(c)
    return {"entries": entries, "truncated": truncated}
