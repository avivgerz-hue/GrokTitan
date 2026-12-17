## What and why

<!-- One or two sentences. Link the observed failure or the cited source (see CONTRIBUTING.md). -->

## Checklist

- [ ] `python3 -m unittest discover -s tests` passes
- [ ] `python3 tools/validate_skills.py --strict-spec` passes (if skills changed)
- [ ] `python3 tools/release.py check` has no `fail` (docs commands and links are valid)
- [ ] No new network calls, telemetry, credential handling or auto-executed scripts
- [ ] Context overhead considered (skill text is loaded into an agent's context; say if it grew and why)
- [ ] Claims are backed by evidence in this repository; unverified behaviour is marked unverified
- [ ] Docs updated; planned work is not described as implemented
- [ ] New files are tracked (`git status` shows no untracked file you rely on); `python3 tools/clean_clone.py` run where practical

Do not paste credentials, private transcripts or account details. Security issues: see SECURITY.md, not a pull request.
