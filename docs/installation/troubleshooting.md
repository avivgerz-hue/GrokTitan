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

## M11 messages

- *another GrokTitan operation may be running*: a `.groktitan-lock` file exists in the skills folder. If no install is running (for example after a crash) delete that file and re-run. Nothing was changed.
- *changed since the plan was made*: you or another program edited a managed file between the preview and `--apply`. Re-run `plan`, review, then apply. Your edit was not overwritten.
- *manifest ... has fields of the wrong type*: the manifest was edited by hand or corrupted. Fix or delete `.groktitan-manifest.json`; existing files are then treated as conflicts and none is overwritten without `--on-conflict overwrite` (which keeps a `.groktitan-bak` copy).
- *uninstall stopped at ...*: a removal failed (often permissions). The manifest lists what remains; fix the cause and re-run `uninstall --apply`.
