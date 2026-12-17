"""Build a URL index for a catalogue of titles. Written against slugkit 1.x."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import slugkit  # noqa: E402


def build_index(titles, max_length=40):
    slugs = [slugkit.slugify(t, max_length) for t in titles]
    slugs = slugkit.unique(slugs)
    return dict(zip(slugs, titles))
