# Troubleshooting

Start with `python3 tools/doctor.py check --scope <scope> [--project DIR]`. It never writes or makes network calls.

| Symptom | Likely cause | Action |
|---|---|---|
| Install exits 3, "already present and not managed" | A skill folder with the same name exists | Review it; rerun with `--on-conflict skip`, or `overwrite` (keeps `*.groktitan-bak`) |
| Update exits 3 for a modified file | You edited a managed file | Keep it, or `--on-conflict overwrite` |
| "corrupted manifest" | `.groktitan-manifest.json` damaged | Nothing is changed. Fix or delete it and reinstall with `--on-conflict` set deliberately |
| Doctor: "did not finish" | Install interrupted | Rerun `install --apply`; it completes |
| "update would downgrade" | Installed version is newer | `--allow-downgrade` only if intended |
| Skill listed twice in a host | Installed in two scopes | Uninstall one (`doctor --also DIR` finds duplicates) |
| Helper script not found | Siblings not installed together | Reinstall the full set or use `--with-uses` |
| Host does not list the skill | Wrong folder for that surface, or a host quirk | See the surface page; record an evidence file; do not assume it works |
| Doctor says optional helper absent | Standalone install | Informational |
| `python3` not found | Not on PATH | Helpers are optional; skills still load |

Destinations `/` and your home folder are refused. The installer never edits shell startup files, PATH, config files or plugin settings.
