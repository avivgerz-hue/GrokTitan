# Research records

Read this when findings drive an important decision, will be reused later in the
task, or another capability (Engineering, Verify) needs them as evidence.

## Keep it compact

One record per question. One entry per claim that the decision depends on, not
every fact you saw. Reuse the record instead of searching again.

| Field | Content |
|---|---|
| `question` | the technical question, as specific as possible |
| `claim` | one checkable statement |
| `source` | URL, file path or `package@version` |
| `source_type` | `installed-source`, `official-docs`, `official-repo`, `release-notes`, `maintainer`, `reference`, `community`, `unverified` or `assumption` |
| `version` | the version the source describes, or `unversioned` |
| `checked` | the date you read it (YYYY-MM-DD) |
| `evidence` | the specific line, section or observation |
| `confidence` | `high`, `medium` or `low` |
| `contradictions` | sources that disagree, if any |
| `limitations` | what this does not establish |

## Confidence rules

- **High:** a primary source for the applicable version, consistent with any
  other source checked, with no unresolved contradiction.
- **Medium:** a primary source for a nearby version, or consistent secondary
  sources.
- **Low:** a single community source, unverified memory, or an assumption.

`assumption` and `unverified` claims are always low and must be labelled in the
report.

<!-- artifact: research -->
```json
{
  "kind": "research",
  "question": "Does the installed HTTP client support per-request timeouts, and what is the default?",
  "claims": [
    {"claim": "Client.get accepts a timeout argument in seconds",
     "source": "node_modules/example-http/dist/index.d.ts", "source_type": "installed-source",
     "version": "3.4.1", "checked": "2026-12-16", "evidence": "get(url, options?: { timeout?: number })",
     "confidence": "high"},
    {"claim": "There is no default timeout; requests can hang indefinitely",
     "source": "https://docs.example.com/http-client/v3/timeouts", "source_type": "official-docs",
     "version": "3.x", "checked": "2026-12-16", "evidence": "Timeouts section: 'no timeout is applied unless set'",
     "confidence": "high"},
    {"claim": "Setting timeout also aborts the response body stream",
     "source": "forum thread", "source_type": "community", "checked": "2026-12-16",
     "confidence": "low", "limitations": ["not confirmed in docs; test before relying on it"]}
  ],
  "conclusion": "Set an explicit timeout on every call; add a test for a slow-response case.",
  "open_questions": ["Body-stream abort behaviour"]
}
```

Check structure with `python3 ../titan-verify/scripts/artifacts.py research FILE`.
The validator can't confirm that a source says what the record claims. That is
your job.
