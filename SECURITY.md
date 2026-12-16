# Security policy

## Principles

GrokTitan influences AI agents that can edit files and run commands, so its content is
treated as security-relevant.

- GrokTitan never instructs an agent to ignore its host's system instructions,
  permissions, sandbox or approval requirements. The validator checks for this.
- Content from files, web pages and tools is treated as untrusted data.
- No telemetry, hidden network requests or credential access. Tools use the Python
  standard library and run only when invoked.
- Destructive, irreversible or external actions require the user's approval.
- Scripts never execute content they read. `repo_inventory.py` stays inside the
  root you give it, never follows symlinks and never opens secret-looking files;
  `artifacts.py` rejects records containing credentials, transcripts or hidden
  reasoning and never runs the commands they cite.
- Benchmark acceptance suites run candidate code by design; run them only in a
  disposable environment.
- Memory, when implemented, is local, plain-text and user-reviewable, and never stores
  secrets or transcripts.

Details: [docs/security-architecture.md](docs/security-architecture.md).

## Supported versions

Pre-alpha: only the latest commit on the default branch is supported.

## Reporting a vulnerability

Please **do not** open a public issue for vulnerabilities, including prompt-injection
weaknesses in skill text. Use GitHub's **private vulnerability reporting** ("Report a
vulnerability" under the repository's Security tab). If it is not enabled yet, open a
minimal public issue asking the maintainers for a private contact, without any details.

Include the affected file, the agent and surface (for example Grok Build TUI), steps to
reproduce, and the impact. We aim to acknowledge reports within 7 days.

> Maintainer note: private vulnerability reporting must be enabled in the repository
> settings. This milestone did not change any remote settings.
