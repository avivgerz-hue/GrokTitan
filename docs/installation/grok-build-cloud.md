# Grok Build Cloud Agents

**Documented** (`/build/agents-window/skills`, `/help/ai-features/cloud-agents`, inspected 2026-12-16): project skills committed to the repository are always available to Cloud Agents. `~/.agents/skills` and unsynced local skills are **not** copied. "Sync Skills for Cloud Agents" syncs only `~/.cursor/skills`. **Locally validated:** the install layout. **Live-tested:** no.

## Route: commit the skills

```bash
python3 tools/install.py install --scope cursor-project --project . --apply
git add .cursor/skills
```

Review the diff, then commit and push yourself. GrokTitan does not run git. The manifest file `.groktitan-manifest.json` in that folder lets you update later; commit it too, or leave it out and use plain copies.

Cloud environments are ephemeral: anything written by `titan-memory` should be committed if you want it to persist. Hooks and environment config for Cloud Agents live in `.cursor/` files per the docs; GrokTitan ships neither.
