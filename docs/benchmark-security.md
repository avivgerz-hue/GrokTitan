# Benchmark security

Trust model: benchmark fixtures, reference solutions and acceptance tests are repository content written for this project and treated as trusted only after the integrity check passes. Agent outputs, imported results and third-party text are untrusted data.

- The harness uses the standard library, makes no network calls, reads no credentials and does not touch `os.environ` (a test scans for this). Only `reporting.py` starts a subprocess (the test runner).
- `benchmarks/run_acceptance.py` runs acceptance tests in a minimal environment against the manifest hash. This is a convenience, not a sandbox: acceptance tests are Python and run with the user's permissions. Run untrusted agent output only in an isolated, disposable location.
- The integrity lock detects accidental or silent edits to prompts, fixtures, acceptance tests and references. It does not stop a determined local attacker, and it does not make a malicious submission safe to run.
- `benchmarks/protocols/capture.mjs` (screenshots with the pre-installed Playwright) refuses non-local targets, blocks external requests and freezes animation. It is optional and never run by tests except for its refusal paths.
- Imported results are validated as data. Artifacts are never executed, symlinks and traversal are rejected, size is capped.
- No live service is contacted by any benchmark command, and CI uses read-only permissions with no secrets.

## M10

All process launching is in `benchmarks/harness/procs.py` (fixed argument lists, read-only git queries). Controls and evaluation material are excluded from installed packages (tested). The acceptance harness is not a sandbox; isolation is an M11 item.
