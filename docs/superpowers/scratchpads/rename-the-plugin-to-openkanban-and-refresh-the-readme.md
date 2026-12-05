# Scratchpad: Rename the plugin to openKanban and refresh the README

## Card
user (asked 2026-12-05): "i see this inn resdme: /plugin marketplace add starskrime/openKanban /plugin install kanban@kanban-plugins which is not up to date"; asked to choose, the user picked "Also rename to openKanban" (over refreshing the README only). Size: project. Spec: none yet. Plan: none.

## Prompt
The user chose (2026-12-05) to rename the plugin to openKanban and refresh the README. (1) Rename the plugin to openkanban and the marketplace to openkanban (plugin.json, marketplace.json), so install reads /plugin marketplace add starskrime/openKanban then /plugin install openkanban@openkanban; every kanban:<agent or skill> reference becomes openkanban:<name> (agents/card.md, role skills, SKILL.md, flows, reference.md, flow.py, steps.py, config.py, base.py, tests); keep the /kanban command name (the skills/kanban folder) so users still type /kanban — my call, least breaking. (2) Migration: /kanban update and the session update check detect the old kanban@kanban-plugins install and print the exact commands to remove it and install openkanban@openkanban; README gets a short Upgrading from kanban@kanban-plugins section. (3) Refresh README.md to match v0.49.x: one card agent per ticket working the SDLC through role skills (no nested subagents, compacts at 100k), one model setting, Goal: and run goal, run-review, run-retro, SLE and work item age in metrics, the default release; drop the per-role models and subagent wording; keep it shorter than today (2,173 words). Breaking for existing installs: bump the minor version and say so in the CHANGELOG.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size (project)

## Steps
none

## Done
- [ ] spec
- [ ] plan
- [ ] rename
- [ ] migration path
- [ ] README refresh
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Write a short spec (names, migration, what stays /kanban), then the plan.

## Decisions
- user chose the breaking rename (2026-12-05) after being told every existing install must reinstall.
- my call: the /kanban command name stays (skills/kanban folder), only plugin/marketplace/agent/skill namespaces change.

## Open findings
none

## Tests
none

## External state
none

## Notes
- Old names in ~25 tracked files (git grep 'kanban@kanban-plugins|kanban-plugins|kanban:(card|implementer|...)' outside docs/superpowers, CHANGELOG, backlog): README 6, SKILL.md 4, steps.py 3, flows/speckit 3, card-lead 3, update.md 2, test_git_safety 2, reference 2, flow.py 2, flows 2 each, docs/spec.md 2, agents/card.md 2, role skills 1 each, test_locks, test_archive_steps, setup.md, config.py, base.py, marketplace.json.
- The user's own machine has kanban@kanban-plugins 0.45.0 installed (user scope): the migration commands must work for that case.
- Plugin/marketplace names must be lowercase kebab-case; the repo stays starskrime/openKanban.

## Release
none
