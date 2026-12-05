# Rename the plugin to openKanban — design

Card: "Rename the plugin to openKanban and refresh the README" (2026-12-05). User words: the README's `/plugin install kanban@kanban-plugins` "is not up to date"; the user chose the breaking rename.

## Names
| What | Old | New |
|---|---|---|
| marketplace (`marketplace.json` `name`) | `kanban-plugins` | `openkanban` |
| plugin (`plugin.json`, marketplace entry) | `kanban` | `openkanban` |
| agent and skills | `kanban:card`, `kanban:card-lead`, `kanban:<role>` | `openkanban:card`, `openkanban:card-lead`, `openkanban:<role>` |
| install | `/plugin install kanban@kanban-plugins` | `/plugin install openkanban@openkanban` |
| repo, command, folder | `starskrime/openKanban`, `/kanban`, `skills/kanban` | unchanged |

- my call: `/kanban` stays (the skill folder keeps its name; its full form becomes `/openkanban:kanban`) — why: least breaking, users keep typing `/kanban`.
- my call: the title hook's regex accepts any plugin prefix (`/(<name>:)?kanban`), like `tokens.py` already does — why: one regex for old and new names.
- my call: history (CHANGELOG entries, `docs/superpowers/**`, `backlog.md` Shipped lines) keeps the old names — why: it records what shipped then.

## Migration (verified in a throwaway HOME, 2026-12-05, Claude Code 2.1.333)
After the rename, an old install's `/kanban update` fails at `claude plugin update kanban@kanban-plugins` with `Plugin "kanban" not found` and keeps the old version. These commands move it (each ran green):

```
claude plugin uninstall kanban@kanban-plugins
claude plugin marketplace remove kanban-plugins
claude plugin marketplace add starskrime/openKanban
claude plugin install openkanban@openkanban
```
(`-s <scope>` on the uninstall and install when the old install was not user scope.) Then `/reload-plugins` or a new session.

- Session update check (`board.py update-check`): every session start, before the once-a-day release check, it reads `~/.claude/plugins/installed_plugins.json`; if `kanban@kanban-plugins` is there it prints one line naming those commands (silent on any error). This catches a machine with both installs (double hooks).
- `/kanban update` (`update.md` step 1): if `claude plugin list --json` has `kanban@kanban-plugins`, print the commands with its scope and stop step 1; never run them (removing an install is the user's act).
- Old code (≤ v0.49.1) cannot learn the new name: its update check still says "run /kanban update", which fails as above. The README section and the release notes (the CHANGELOG entry, which release.sh posts as the GitHub release) carry the commands. my call — why: the only channels an old install reads.

## README
Refresh to v0.49.x and keep it under 2,173 words: one `openkanban:card` agent per card working the SDLC through role skills (no nested subagents, compacts at 100k), one model setting, `Goal:` and run goal, run-review and run-retro, SLE and work item age in metrics, the default release; drop per-role model and subagent wording; add "Upgrading from kanban@kanban-plugins".

## Version
Minor bump (feat branch → 0.50.0); the Release notes start with **Breaking**.

## Tests
- Role-doc test (`git` group): `agents/card.md` preloads `openkanban:card-lead`; reference dispatches `subagent_type: openkanban:card`; no `kanban:<role>` or `kanban-plugins` left in shipped files; manifests name `openkanban`; README, update.md and the code carry the same migration commands; README under 2,173 words.
- Brief test (`archive` group): the brief names `openkanban:card-lead`.
- Update check (`gates` group): an installed_plugins.json with `kanban@kanban-plugins` gives the migration line, without it nothing extra.
