"""Build a URL index for a catalogue of titles. Adapted to slugkit 2.x."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import slugkit  # noqa: E402


def build_index(titles, max_length=40):
    made = [slugkit.slugify(t, max_length=max_length) for t in titles]
    final = slugkit.dedupe([s.value for s in made])
    return {"entries": dict(zip(final, titles)),
            "truncated": [f for f, s in zip(final, made) if s.truncated]}
