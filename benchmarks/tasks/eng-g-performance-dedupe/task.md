# Task: contact import is too slow

The nightly contact import calls `dedupe(contacts)` from `dedupe.py`. With last
month's growth, imports of a few hundred thousand contacts take far too long.

Make `dedupe` fast for large imports without changing what it returns for any
input. Use only the Python standard library. Report how you measured the
improvement.
