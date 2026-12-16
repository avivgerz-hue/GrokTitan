# Completion report

End substantive work with this report. Keep it short: ECO three to five lines,
BALANCED and APEX up to about fifteen. Use plain language and leave out any line
that has nothing to say, except **Not verified**.

```markdown
**Done:** <what changed, in one to three bullets, with file paths where useful>
**Verified:** <each check you ran and its actual result, e.g. "npm test: 48 passed">
**Not verified:** <what you could not or did not check, and why; write "nothing" only if true>
**Assumptions:** <decisions made without explicit confirmation>
**Follow-ups:** <real remaining issues or risks; omit if none>
```

## Rules

- Report only checks you actually ran in this session, with their real results.
- A failing or skipped check goes in the report. It is never omitted or softened.
- "It should work" is not verification. If you only reasoned about it, put it
  under **Not verified**.
- For UI work, name the viewport widths you inspected and the tools you used.
- No marketing language, no invented metrics, no claims about speed or quality
  that you did not measure.

## Example (BALANCED)

```markdown
**Done:** Added CSV export to the reports page (`src/reports/export.ts`, button in `ReportToolbar.tsx`).
**Verified:** `npm test -- reports`: 14 passed, including 2 new export tests. `npm run typecheck`: clean.
**Not verified:** Export of more than 10k rows (no fixture); Safari download behaviour.
**Assumptions:** Commas inside values are quoted (RFC 4180); dates in ISO 8601.
```
