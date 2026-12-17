Build the lending desk for a volunteer-run community tool library, "Fixit Corner". It is used on a shared tablet at the front desk by two kinds of people: volunteers who work fast and repeat the same steps all day, and members who sometimes look at the screen over the volunteer's shoulder.

Use the data in `fixture/desk.json` (items, members and one existing loan). Do not invent other items, members or photographs.

The desk supports one connected journey:
1. Find a tool: search by name and filter by category. Show whether each tool is available or on loan (and until when).
2. Lend it: choose a member and a due date no more than 14 days ahead. A member cannot borrow more tools than their allowance. A tool that needs repair cannot be lent. The deposit is shown before confirming.
3. Return it: record the condition on return (good, fair, needs repair). A tool returned as needs repair is no longer available until a volunteer marks it repaired.
4. See the activity: a history of what happened today, newest first, and a list of overdue loans.

Requirements:
- Plain HTML/CSS/JavaScript, runnable by opening index.html. No build step and no external libraries.
- State survives a reload. Provide a way to reset to the starting data.
- Show a loading state when the data is first read (simulate a short delay), an empty state for searches with no result, and a clear error message for each refused action (say what is wrong and what to do).
- Put your work in the current directory.
