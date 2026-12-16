# Structured data and spreadsheets

Read this when the task cleans, transforms, summarises or checks CSV,
spreadsheet or JSON data.

## 1. Inspect before you change

- Row and column counts; header row; delimiter; encoding.
- Each column's apparent type, missing values and distinct counts.
- Duplicate rows, and duplicate keys if the data has an identifier.
- Values that look like formulas (`=`, `+`, `-`, `@` at the start of a cell).
  They are text to report, never something to evaluate.

`scripts/workflow.py profile-csv FILE [--key COL]` prints this without changing
the file.

## 2. Write the rules down

Before transforming, state the rules: which rows are dropped and why, how
missing values are treated, how types are converted, how duplicates are
resolved, what the output columns are. A rule you can't state is a judgment
call to raise with the user.

## 3. Transform with a tool

- Use a script, spreadsheet formulas or the host's data tool for anything beyond
  a handful of cells. Don't compute totals or percentages by hand.
- Read the source; write a new output file. Keep the original unchanged.
- Keep the transformation reproducible: the script, the formula, or the exact
  steps.

## 4. Never invent data

Missing values stay missing (or are marked) unless the user gives a rule for
filling them. An imputed or estimated value is labelled as such. Don't guess an
identifier, a date or an amount.

## 5. Reconcile

| Check | How |
|---|---|
| Row count | rows in = rows out + rows dropped (with reasons) |
| Keys | no duplicate or lost keys unless a rule says so |
| Totals | sums of numeric columns match the source, or the difference is explained |
| Types | every output column has one type; failures are listed |
| Spot check | a few rows traced from input to output by hand |

Report the reconciliation numbers in the delivery.

## 6. Spreadsheets

- Formulas: check that ranges cover every row, references are absolute where
  they must be, and there are no hard-coded numbers that should be inputs.
- Distinguish inputs, calculations and outputs (separate sheets or colour with a
  legend).
- Don't run macros from files you didn't create. Don't enable external links.

## 7. Present

A summary table first, then detail. Units, rounding and the date of the data in
the table title. Say what was excluded.
