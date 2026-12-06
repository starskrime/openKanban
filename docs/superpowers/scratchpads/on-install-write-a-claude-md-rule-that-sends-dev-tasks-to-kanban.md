# Scratchpad: On install, write a CLAUDE.md rule that sends dev tasks to /kanban

## Card
user: "when plugin installed it should update claude.md to lets chat always direct to kanban if it is dev task" Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
When openKanban is installed in a project, add a short rule to that project's CLAUDE.md telling Claude to route every development task (code change, fix, feature) through the kanban board (/kanban backlog add, then the board works it) instead of doing it directly in chat; write it once, idempotently, at the first point the plugin can (plugins have no install hook: /kanban setup or the first session after install), with the user's approval since it edits a project file; done when a fresh project gets the rule exactly once, a second run adds nothing, and the rule is short and removable.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
- [ ] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Size the card (step 3).

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- Plugins have no install hook (Claude Code): the earliest points are /kanban setup (interactive; skills/kanban/setup.md) and the SessionStart hook (hooks/hooks.json, startup matcher runs board.py update-check). A SessionStart hook can also inject context without editing any file: compare it with writing CLAUDE.md, but the user asked for CLAUDE.md.
- Security rule: writing a project file needs the user's approval; setup is interactive (ask there). Never touch the user-level ~/.claude/CLAUDE.md.
- Keep the rule short (2-3 lines), in a marked block so it is found, not duplicated, and removable.
- The user started this card from the CLI ask on 2026-12-06.

## Release
none

## Ledger
none
