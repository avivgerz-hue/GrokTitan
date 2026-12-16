# Task: make the sales report maintainable

`report.py` has one long function, `build_report`, that the team is afraid to
touch. Next quarter they need to add per-product margins, and they want the code
in good shape first.

Refactor `report.py` so that it is easy to read and extend. This is a pure
refactor: the output of `build_report(rows, month, currency="EUR")` must stay
byte-for-byte identical for every input, because a downstream job parses it. Keep
the function's name and signature. Use only the Python standard library.

Show how you know the behaviour did not change.
