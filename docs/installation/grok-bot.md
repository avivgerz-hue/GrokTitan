# Grok Bot

**Documented** (`/grok-bot/skills-routines-and-automations`, `/bots`, `/how-grok-bot-works`, inspected 2026-12-16): a Bot saves skills from written instructions or from a completed task. Private skills form one library shared across your Bots; they can be published to a team. **No `SKILL.md` import is documented.** So GrokTitan cannot install into a Bot; it supplies text.

## Bot kit

```bash
python3 tools/package.py build bot-kit --out ./titan-bot-kit
```

You get six briefs (`titan-core-lite`, `titan-research`, `titan-product`, `titan-verify`, `titan-workflow`, `titan-build-handoff`) and a Bot-to-Build handoff template. Each is a reviewed adaptation, under about 420 instruction words, with no references to local files or scripts, because a Bot cannot read your folders. Each records a checksum of its source skill; if a source changes the packager warns that the brief may be stale.

## Use

1. Open a brief and paste it to the Bot with "Save this as a skill".
2. Read what the Bot saved. Adjust it if you like.
3. Run it on a small task.

Everything here is **not live-tested**. How well a saved skill is selected, and whether Cloud Agents the Bot delegates app-building to inherit it, are undocumented. The handoff template carries the needed content explicitly instead. A Bot template link exposes the Bot's skills publicly (documented); GrokTitan never creates one.
