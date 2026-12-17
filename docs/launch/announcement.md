# DRAFT: release announcement (not published)

> Draft. Replace `<website address>` only after a deployment exists; otherwise link the repository. Re-check every number on the day.

## GrokTitan 0.12.0-preview.1: a technical preview of nine Agent Skills for Grok Build and Grok Bot

GrokTitan is an independent, MIT-licensed set of nine Agent Skills: a Core router and eight specialists for design, engineering, verification, research, product, context, memory and workflow. It gives the agent you already use structured methods, deterministic local checks and an honest way to report what it verified. It does not change the model.

**What is in the preview**

* Nine skills in the documented `SKILL.md` format, with lean entry files and references loaded on demand.
* Deterministic helpers (Python standard library, no network): task routing, context planning, WCAG contrast, repository maps, artifact validators, evidence freshness.
* A preview-first installer that writes nothing without `--apply`, a read-only doctor, and clean uninstall.
* Five reproducible distributions with SHA-256 checksums. They are **unsigned**.
* A Grok Bot text kit: written briefs a Bot can save as skills.
* A static website generated from the repository's own records, with a routing playground, a contrast lab that runs in your browser and a context lab.

**What is not verified**

* No Grok host has been observed loading GrokTitan. Skill discovery is documented by Grok's docs, not tested here.
* No benchmark has been run against an agent, so there is no evidence that results improve. "Same model. Greater power." is a brand line, not a measurement.
* Only Linux was tested. Remote CI has never produced a result.
* Three of eight measured routes exceed their advisory context targets: both APEX routes (17,758 and 18,710 estimated tokens against 14,000) and one BALANCED bug-fix route (5,990 against 5,500). Estimates are characters ÷ 4, not provider tokens. This is listed as open work, not hidden.

**Try it**

Read the getting-started guide in the repository, preview an install, and run the doctor. Everything is reversible.

**Help wanted:** a first live load in Grok Build, Windows and macOS runs, and blinded benchmark runs with imported evidence. See CONTRIBUTING.md.

Independent community project. Not affiliated with, endorsed by or supported by xAI or SpaceXSI.

Repository: https://github.com/avivgerz-hue/GrokTitan
