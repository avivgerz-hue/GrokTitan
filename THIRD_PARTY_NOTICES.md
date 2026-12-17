# Third-party notices

GrokTitan currently includes **no third-party code, text, data, fonts or images**.
Every file in this repository is original project material under the MIT license.

Titan Design (M03) adds no third-party material. Its references and data are original
text. `skills/titan-design/data/typography.json` names open-licence font families as
**examples only**: no font files, CSS or URLs are included, and the data tells agents
to confirm each licence. The design projects studied, impeccable and
ui-ux-pro-max-skill among them, are analysed in
[docs/research/design-competitive-analysis.md](docs/research/design-competitive-analysis.md);
none of their text, data or code was copied.

Titan Engineering, Verify, Research and Product (M04) add no third-party material.
Their references, scripts and benchmark fixtures are original. The engineering
projects studied (superpowers, mattpocock/skills, anthropics/skills,
vercel-labs/agent-skills) are analysed in
[docs/research/engineering-research.md](docs/research/engineering-research.md); none
of their text or code was copied. Papers and documentation (SWE-bench Verified,
Nygard's ADR article, Hypothesis, the USENIX Security 2025 package-hallucination
study) are cited for facts only.

Titan Flux, Memory and Workflow (M05) add no third-party material. rtk
(Apache-2.0 CLI with a BUSL component) and context-mode (ELv2) were studied for
ideas only and are analysed in
[docs/research/context-engineering.md](docs/research/context-engineering.md); none
of their text or code was copied, and no ELv2 or BUSL material may be. Papers and
posts cited there (Chroma's context-rot study, arXiv 2505.00019, LLMLingua) are cited
for facts only.

Projects studied for research (not copied) are listed with their licenses in
[docs/research/licensing.md](docs/research/licensing.md). Specifications and documentation
cited as factual sources:

- Agent Skills specification: https://agentskills.io/specification (project repository
  `agentskills/agentskills`, Apache-2.0). GrokTitan's validator is an independent
  implementation of the published rules.
- Grok Build and Grok Bot documentation: https://docs.grok.com (cited for facts only).
- W3C WCAG 2.2 and its Understanding documents (relative luminance, contrast ratio,
  thresholds, target size): https://www.w3.org/WAI/ (cited for facts only;
  `contrast.py` is an independent implementation of the published formula).
- Playwright (Apache-2.0) is **not bundled**. The optional layout probe and the
  benchmark F acceptance script load it only if the user already has it installed.

### Agent Plugins specification (facts only)
- Source: https://agent-plugins.org/ (fetched 2026-12-16)
- Used: the field list and name rules of `plugin.json`, to write an independent validator
  (`tools/connect_lib.py`). The JSON Schema file was downloaded once for a local cross-check and is
  **not** included in this repository because its license was not established.
- Docs from docs.grok.com and agentskills.io were read for facts only; no text was copied.

M09 (unification): no third-party text or code was copied; the Agent Skills specification was read for facts only.

M08 (advanced capabilities): no third-party text or code was copied. Patterns, failure modes and checks are original and rest on general engineering practice.

## Template for future entries

```
### <component name>
- Files: <paths in this repo>
- Source: <URL> @ <commit>
- License: <SPDX id>; full text at <path>
- Copyright: <holder>
- Changes: <what was modified>
```
