# Production readiness and security essentials

Read this when work will reach real users, handle sensitive data, or when
someone asks whether it is "ready".

## Adapt the checklist to the product

Pick the rows that matter. A personal script needs the first few; a public
multi-user app needs most of them. Don't demand enterprise infrastructure for a
small tool.

| Dimension | Ask |
|---|---|
| functional correctness | Do the primary journeys work, with evidence? |
| input validation | Is every external input validated at the boundary? |
| error recovery | Do failures show useful messages, and can the user retry without losing work? |
| states | Are loading, empty, error and success states all handled? |
| data integrity | Are constraints, transactions and backups in place where data matters? |
| permissions | Can users only see and change what they should? Is authorization checked on the server? |
| secrets | Are credentials outside source and client bundles, and rotated if exposed? |
| dependencies | Are they pinned, maintained and free of known critical vulnerabilities (if a scanner is available)? |
| configuration | Does it work from documented environment settings, with safe defaults? |
| accessibility and responsiveness | Have the Titan Design checks been done for UI? |
| build reproducibility | Can a clean checkout build from the documented commands and lockfile? |
| logging | Are errors logged with context, and are secrets and personal data kept out of logs? |
| deployment | Is the target known? Has it actually been deployed, with output to show? |
| documentation | Are install, configure, run and known-limitation notes written? |

## Security essentials for any change

- Treat all external input as hostile: parameterize queries, encode output for
  its context (HTML, shell, SQL, URLs) and validate file uploads.
- Hash passwords with a standard slow hash from a maintained library. Never
  write your own cryptography or authentication protocol.
- Check authentication and authorization on the server for every protected
  action, not just in the UI.
- Use the least privilege that works, for tokens, database users and file
  permissions.
- Don't log tokens, passwords or personal data. Return generic error messages
  to clients and keep the details in server logs.
- When you can't verify a security property, say so. Don't imply it.

## Readiness statements

Don't call a project "production-ready" unless deployment, security,
integrations and operations are verified in the target environment. Write a
precise statement instead:

- "Local functionality and the automated tests are verified. Production
  authentication and deployment remain unverified."
- "Runs from a clean checkout with `npm ci && npm run build`. Not deployed.
  Error monitoring isn't set up."
- "The payment flow passes contract tests against a documented mock. The live
  provider sandbox wasn't called."

List the remaining gaps in priority order, so the user knows what stands
between this build and real users.
