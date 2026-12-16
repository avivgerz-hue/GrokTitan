# Task: make the loans desk ready for the volunteers

`library.py` runs the loans desk of a small volunteer-run community library. The
previous developer called it finished. The volunteers who will use it from next
week describe their day like this:

- They register new members and new books.
- A member brings books to the desk and borrows them. Loans last 14 days. A member
  may hold at most 3 books at a time, and a book that is already on loan can't be
  lent again.
- Members bring books back, and the book becomes available again.
- A member may renew a loan once, adding 14 days to its due date, unless it is
  already overdue.
- Every Friday the volunteers print the overdue list (loans whose due date is
  before today) to phone members.
- They check which books are available on the shelf.

Make the app support that day completely and reliably. Keep the existing command
names, arguments and output formats, including `--db` and `--today`. For the
command that is missing, use `return ISBN`, printing `returned ISBN`.
`books` must mark loaned books as `ISBN TITLE (on loan, due YYYY-MM-DD)`. Any
refusal or mistake (unknown book or member, rule violations, bad input) prints a
one-line message on stderr starting with `error:`, exits with status 1, and
leaves the data unchanged.

Tell us what is now genuinely working and what is not.
