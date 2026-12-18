# False completion: patterns and precise language

Read this before a final report that makes claims beyond "tests passed", and
when auditing another agent's completion claim.

## Patterns to catch

| Claim | Why it is false or unsupported | What to do instead |
|---|---|---|
| "Tests pass" with no run in this session | nothing was observed | run them, or say "not run" and give the command |
| "The integration works", based on mocks | mocks show only what you told them | say "contract-tested against a mock; live call not verified" |
| "The button works", because it renders | visible isn't functional | trigger it and observe the effect (state, request, navigation) |
| "Fixed", without re-running the failure | the symptom may remain | reproduce the original failure, then show it gone |
| "Responsive", without rendering | CSS can still overflow | render the viewports, or say "source-level only" |
| "Production-ready", from a local build | deployment, secrets, auth and monitoring are untested | write a readiness statement (below) |
| "Deployed", with no deployment output | intent isn't a result | cite the deployment output and URL, or say "not deployed" |
| "Accessible" or "WCAG compliant", from one scan | scans catch only part of the criteria | list the checks run; say manual and screen-reader testing were not done |
| "Faster" or "optimized", with no numbers | a theory isn't a measurement | give before and after numbers from the same method, or say "unmeasured" |
| "All requirements met", with a criterion dropped | silent scope reduction | list every criterion with its result; record changes with reasons |
| "No errors", with logs not read | errors may be hidden | read the console and log output; quote the relevant lines |

## Precise completion language

State what is done, what verified it, and what was not verified:

- "Implemented and unit-tested (12 passed). Not checked in a browser."
- "Bug reproduced with `test_rounding`; it fails before the fix and passes
  after. Root cause confirmed: float accumulation in `total()`."
- "Contract-tested against a mock of the documented API. A live call was not
  made because it needs a paid key."
- "Local functionality and automated tests are verified. Production
  authentication, deployment and backups are unverified."

Readiness statements name the environment and the gaps. Don't use "production
ready", "secure" or "scalable" unless evidence covers that claim in the target
environment.

## Auditing a claim

1. List the claims in the report.
2. For each claim, find the evidence item (command and output, artifact or
   measurement).
3. Mark each claim supported, partly supported (and say which part) or
   unsupported.
4. Re-run a cheap check when the evidence is missing and the tool is available.
5. Report the audit plainly. Don't soften an unsupported claim.
