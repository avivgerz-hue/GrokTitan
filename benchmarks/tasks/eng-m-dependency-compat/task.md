# Task: the catalogue index broke after the slug library was upgraded

`catalog_app.py` builds a URL index for a catalogue. The vendored helper library
`vendor/slugkit.py` was upgraded to version 2.0 by another team, and now the app fails:
`python3 -m unittest discover -s tests` errors at the first call. The upgrade is
intentional and stays: `vendor/` is third-party code that you must not edit.

Required behaviour of `build_index(titles, max_length=40)`:

- It returns `{"entries": {slug: title, ...}, "truncated": [slug, ...]}`. `entries` keeps
  the order of `titles`.
- Each title becomes a slug with the library's `slugify`, limited to `max_length`
  characters. When two titles give the same slug, the later ones get a numeric suffix
  from the library's own de-duplication, so every slug is unique.
- `truncated` lists, in order, the final slugs whose title was cut to fit `max_length`.
- The library's functions are used as they are documented in `vendor/slugkit.py`; the
  application does not copy or reimplement them.

Adapt the application to the new library, keep the public name, and add tests to `tests/`
that would have caught the break. The project's tests run with
`python3 -m unittest discover -s tests`.
