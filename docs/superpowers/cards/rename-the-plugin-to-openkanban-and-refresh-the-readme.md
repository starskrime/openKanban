# Scratchpad: Rename the plugin to openKanban and refresh the README

## Card line

- **Rename the plugin to openKanban and refresh the README** (asked 2026-12-05) — user: "i see this inn resdme: /plugin marketplace add starskrime/openKanban /plugin install kanban@kanban-plugins which is not up to date". Size: project. Phase: build. Branch: `feat/rename-the-plugin-to-openkanban-and-refresh-the-readme`. Spec: `docs/superpowers/specs/2026-12-05-rename-openkanban-design.md`. Plan: `docs/superpowers/plans/2026-12-05-rename-openkanban.md`. Scratchpad: `docs/superpowers/scratchpads/rename-the-plugin-to-openkanban-and-refresh-the-readme.md`.
  Prompt: The user chose (2026-12-05) to rename the plugin to openKanban and refresh the README. (1) Rename the plugin to openkanban and the marketplace to openkanban (plugin.json, marketplace.json), so install reads /plugin marketplace add starskrime/openKanban then /plugin install openkanban@openkanban; every kanban:<agent or skill> reference becomes openkanban:<name> (agents/card.md, role skills, SKILL.md, flows, reference.md, flow.py, steps.py, config.py, base.py, tests); keep the /kanban command name (the skills/kanban folder) so users still type /kanban — my call, least breaking. (2) Migration: /kanban update and the session update check detect the old kanban@kanban-plugins install and print the exact commands to remove it and install openkanban@openkanban; README gets a short Upgrading from kanban@kanban-plugins section. (3) Refresh README.md to match v0.49.x: one card agent per ticket working the SDLC through role skills (no nested subagents, compacts at 100k), one model setting, Goal: and run goal, run-review, run-retro, SLE and work item age in metrics, the default release; drop the per-role models and subagent wording; keep it shorter than today (2,173 words). Breaking for existing installs: bump the minor version and say so in the CHANGELOG.
  Accept: `claude plugin validate .` passes, openkanban@openkanban installs in a throwaway HOME with its agent as `openkanban:card`, and no `kanban:<role>` or `kanban-plugins` name is left outside history; the session update check and `/kanban update` print the exact migration commands when kanban@kanban-plugins is installed; README is refreshed to v0.49.x, under 2,173 words, with an Upgrading from kanban@kanban-plugins section, and the CHANGELOG marks the minor bump as breaking.

## Card

user (asked 2026-12-05): "i see this inn resdme: /plugin marketplace add starskrime/openKanban /plugin install kanban@kanban-plugins which is not up to date"; asked to choose, the user picked "Also rename to openKanban" (over refreshing the README only). Size: project. Spec: `docs/superpowers/specs/2026-12-05-rename-openkanban-design.md`. Plan: `docs/superpowers/plans/2026-12-05-rename-openkanban.md`.

## Prompt

The user chose (2026-12-05) to rename the plugin to openKanban and refresh the README. (1) Rename the plugin to openkanban and the marketplace to openkanban (plugin.json, marketplace.json), so install reads /plugin marketplace add starskrime/openKanban then /plugin install openkanban@openkanban; every kanban:<agent or skill> reference becomes openkanban:<name> (agents/card.md, role skills, SKILL.md, flows, reference.md, flow.py, steps.py, config.py, base.py, tests); keep the /kanban command name (the skills/kanban folder) so users still type /kanban — my call, least breaking. (2) Migration: /kanban update and the session update check detect the old kanban@kanban-plugins install and print the exact commands to remove it and install openkanban@openkanban; README gets a short Upgrading from kanban@kanban-plugins section. (3) Refresh README.md to match v0.49.x: one card agent per ticket working the SDLC through role skills (no nested subagents, compacts at 100k), one model setting, Goal: and run goal, run-review, run-retro, SLE and work item age in metrics, the default release; drop the per-role models and subagent wording; keep it shorter than today (2,173 words). Breaking for existing installs: bump the minor version and say so in the CHANGELOG.

## Steps

none

## Done

- [x] spec — spec+plan commit
- [x] plan — spec+plan commit
- [x] Task 1 Failing tests — 1ca4432
- [x] Task 2 Rename — 97a1e7d
- [x] Task 3 Migration — 97a1e7d
- [x] Task 4 README and CHANGELOG notes — 97a1e7d
- [x] Task 5 Verify — 97a1e7d
- [x] review — reviewer and final reviewer passed, no fix round
- [x] tests — targeted groups green (archive board gates git locks paths)
- [ ] ship

## Decisions

- user chose the breaking rename (2026-12-05) after being told every existing install must reinstall.
- my call: the /kanban command name stays (skills/kanban folder), only plugin/marketplace/agent/skill namespaces change.
- my call: history (CHANGELOG, docs/superpowers, Shipped lines) keeps old names — why: records what shipped.
- my call: update check reads ~/.claude/plugins/installed_plugins.json (fast, no CLI) — why: SessionStart has a 5 s timeout.
- my call: never run the uninstall for the user; print the commands — why: security rule.
- drift check (researcher): Prompt adds the README refresh and rename the user chose; nothing dropped from the verbatim words (the stale install line is fixed).
- research: old install's update fails `Plugin "kanban" not found` after the rename; the 4 migration commands verified green in a throwaway HOME (CLI 2.1.333).

## Open findings

- low (not fixed): hooks.py:214 says "the kanban plugin's skills/kanban/SKILL.md"; the path is right, only the plugin's name is old wording.
- known limit: installs at v0.49.1 or older run their old update check, which still says "run /kanban update", and that fails with `Plugin "kanban" not found`. Only the README and the release notes reach those users.

## Tests

- red first: selftest gates/board/archive/git failed (MIGRATE import, old names) before the code.
- `board.py selftest gates board archive` passed; `selftest git` passed; `selftest paths locks tokens` passed.
- `claude plugin validate .`: Validation passed with warnings (marketplace folder note, hooks module note).
- throwaway HOME: openkanban@openkanban installs, details lists agent `card` and 7 skills; `claude -p --plugin-dir <branch clone>` lists `openkanban:card`, `openkanban:card-lead`, ...
- real machine `board.py update-check` prints the 4 migration commands (kanban@kanban-plugins installed, user scope).

## External state

none

## Notes

- Old names in ~25 tracked files (git grep 'kanban@kanban-plugins|kanban-plugins|kanban:(card|implementer|...)' outside docs/superpowers, CHANGELOG, backlog): README 6, SKILL.md 4, steps.py 3, flows/speckit 3, card-lead 3, update.md 2, test_git_safety 2, reference 2, flow.py 2, flows 2 each, docs/spec.md 2, agents/card.md 2, role skills 1 each, test_locks, test_archive_steps, setup.md, config.py, base.py, marketplace.json.
- The user's own machine has kanban@kanban-plugins 0.45.0 installed (user scope): the migration commands must work for that case.
- Plugin/marketplace names must be lowercase kebab-case; the repo stays starskrime/openKanban.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git gates board archive paths locks` -> board.py: selftest passed (archive board gates git locks paths) (on 4a60186)
- Diff: 28 files changed, 170 insertions(+), 90 deletions(-)
- Commits: 4a60186 feat: rename the plugin to openkanban; migration commands for kanban@kanban-plugins; README refresh; 47e43e4 test: the plugin is openkanban; migration commands for kanban@kanban-plugins
- Open findings: - low (not fixed): hooks.py:214 says "the kanban plugin's skills/kanban/SKILL.md"; the path is right, only the plugin's name is old wording. - known limit: installs at v0.49.1 or older run their old update check, which still says "run /kanban update", and that fails with `Plugin "kanban" not found`. Only the README and the release notes reach those users.
- Note: branch not rebased on main
- [x] validate and install as openkanban:card, no old role names — claude plugin validate . passed; throwaway HOME install of openkanban@openkanban lists agent card + 7 skills; claude -p --plugin-dir lists openkanban:card, openkanban:card-lead; git group asserts no kanban:<role> or stray kanban-plugins in shipped files
- [x] update check and /kanban update print the migration commands — gates group: installed_plugins.json with kanban@kanban-plugins gives the 4 commands (-s project kept); real machine board.py update-check prints them; update.md step 1 lists them (git group asserts README, update.md and config.MIGRATE agree)
- [x] README refreshed, under 2,173 words, Upgrading section, CHANGELOG breaking — README 1,552 words with ## Upgrading from kanban@kanban-plugins (git group asserts both); Release notes start with Breaking

## Retro

- Slowed us: Most of the work was finding every old name and proving the migration commands in a throwaway HOME; the throwaway HOME could not run a headless session because it had no login, so --plugin-dir was used for that check
- Fix waves: 1
- Open findings at ship: - low (not fixed): hooks.py:214 says "the kanban plugin's skills/kanban/SKILL.md"; the path is right, only the plugin's name is old wording. - known limit: installs at v0.49.1 or older run their old update check, which still says "run /kanban update", and that fails with `Plugin "kanban" not found`. Only the README and the release notes reach those users.
Lesson candidate: Verify plugin install and rename paths in a throwaway HOME (HOME=<tmp> claude plugin ...); use --plugin-dir for anything that needs a logged-in session

## Release

- **Breaking:** the plugin is now `openkanban@openkanban` (it was `kanban@kanban-plugins`), and its agent and skills are `openkanban:card`, `openkanban:card-lead` and `openkanban:<role>`. You still type `/kanban`. An old install cannot update itself to the new name. Move to it in a terminal: `claude plugin uninstall kanban@kanban-plugins` (add `-s <scope>` if it was not installed at user scope), `claude plugin marketplace remove kanban-plugins`, `claude plugin marketplace add starskrime/openKanban`, `claude plugin install openkanban@openkanban`, then `/reload-plugins`.
- While kanban@kanban-plugins is still installed, every session start prints those commands. `/kanban update` prints them too, and never removes the old install itself.
- README refreshed for v0.49.x: install, upgrading, one card agent per card working through role skills, one model setting, Goal and run goal, run-review and run-retro, the SLE and work item age, and the default release.
