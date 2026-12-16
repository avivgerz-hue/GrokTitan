# Grok Build Terminal UI

**Documented** (`/build/features/skills-plugins-marketplaces`, inspected 2026-12-16): skills load from `./.grok/skills/` (walking up to the repo root), `~/.grok/skills/`, enabled plugins' `skills/`, `[skills] paths` in `~/.grok/config.toml`, and `~/.agents/skills/`. **Locally validated:** installer into those folders on synthetic directories. **Live-tested:** no. The page does not document the plugin manifest or `commands/` for the Terminal UI, so the native plugin there is **experimental**.

## Install skills (recommended)

Preview first; nothing is written without `--apply`.

```bash
python3 tools/install.py plan --scope terminal-project --project .
python3 tools/install.py install --scope terminal-project --project . --apply
python3 tools/doctor.py check --scope terminal-project --project .
```

User-wide: `--scope terminal-user` (uses `$GROK_HOME` if set, else `~/.grok`; pass `--grok-home` to override). Cross-surface user install: `--scope agents-user`.

## Choose what loads

Install fewer skills with `--skills groktitan,titan-design --with-uses`, or disable some through the host's documented `[skills] disabled` setting. GrokTitan does not edit `config.toml`.

## Verify discovery yourself

Ask the host to list skills (the page mentions `grok inspect` for config sources). If you record what you saw, save an evidence file; see [runtime-validation.md](../runtime-validation.md).

## Remove

```bash
python3 tools/install.py uninstall --scope terminal-project --project . --apply
```

Only files in the manifest and unchanged are removed; edited files stay and are listed.

Project hooks need `/hooks-trust` per the docs; GrokTitan ships none.
