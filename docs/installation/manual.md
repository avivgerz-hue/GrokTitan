# Manual installation

Use this when you do not want the installer. Status words used on every installation page:

- **Documented**: an official page describes the path (cited).
- **Locally validated**: this repository's tests ran it on synthetic folders.
- **Live-tested**: run on a real Grok surface. **None yet.**
- **Experimental**: anything not in the first three.

1. Build the plain skills package (or use the `skills/` folder of a checkout):
   ```bash
   python3 tools/package.py build skills --out ./titan-skills
   python3 tools/package.py validate ./titan-skills
   ```
2. Copy the **whole** `skills/` contents (all `titan-*` folders and `groktitan`) into one skills directory. Keep siblings together: skills reference `../titan-verify/...` and similar.
3. Never rename a folder: `name` in `SKILL.md` must match it.
4. Do not leave copies or backups named `SKILL.md` elsewhere under a skills directory; the Agents Window walks recursively and picks up any `SKILL.md`.
5. Check: `python3 tools/doctor.py check --dest <skills-dir>`.

To undo a manual copy, delete the folders you copied. The installer's uninstall only works on installs it made (it has a manifest).

Skills directories (documented, inspected 2026-12-16): Terminal `./.grok/skills/` and `~/.grok/skills/` (`$GROK_HOME` overrides `~/.grok`); both surfaces `~/.agents/skills/`; Agents Window `.agents/skills/` and `.cursor/skills/`.
