# Scratchpad: On install, write a CLAUDE.md rule that sends dev tasks to /kanban

## Card line

- **On install, write a CLAUDE.md rule that sends dev tasks to /kanban** (asked 2026-12-06) — user: "when plugin installed it should update claude.md to lets chat always direct to kanban if it is dev task". Size: small. Phase: intake. Scratchpad: `docs/superpowers/scratchpads/on-install-write-a-claude-md-rule-that-sends-dev-tasks-to-kanban.md`. Branch: `feat/on-install-write-a-claude-md-rule-that-sends-dev-tasks-to-kanban`.
  Prompt: When openKanban is installed in a project, add a short rule to that project's CLAUDE.md telling Claude to route every development task (code change, fix, feature) through the kanban board (/kanban backlog add, then the board works it) instead of doing it directly in chat; write it once, idempotently, at the first point the plugin can (plugins have no install hook: /kanban setup or the first session after install), with the user's approval since it edits a project file; done when a fresh project gets the rule exactly once, a second run adds nothing, and the rule is short and removable.
  Accept: `board.py claude-md` adds a 2-3 line marked openKanban block to the project's CLAUDE.md (created if missing) and a second run adds nothing; /kanban setup asks the user before running it; selftest board passes. (my call)

## Card

user: "when plugin installed it should update claude.md to lets chat always direct to kanban if it is dev task" Asked 2026-12-05. Size: small. Spec and plan: none (small card).

## Prompt

When openKanban is installed in a project, add a short rule to that project's CLAUDE.md telling Claude to route every development task (code change, fix, feature) through the kanban board (/kanban backlog add, then the board works it) instead of doing it directly in chat; write it once, idempotently, at the first point the plugin can (plugins have no install hook: /kanban setup or the first session after install), with the user's approval since it edits a project file; done when a fresh project gets the rule exactly once, a second run adds nothing, and the rule is short and removable.

## Steps

none

## Done

- [x] size — scratchpad commit
- [x] build — f978e43
- [x] review — approve, no fixes
- [x] tests — selftest board on e18e817, evidence
- [ ] ship

## Decisions

- A `board.py claude-md` command mirroring `gitignore` (tested, idempotent) over prose-only setup text; run only from /kanban setup after the user says yes (a SessionStart hook cannot ask). Researcher: no drift, small.
- my call: the ask is a new setup step 5e (default yes), not part of step 4 — why: step 4 is tools; the rule is its own choice.
- my call: rule text is one line inside `<!-- openKanban -->` markers; presence of the open marker means already there — why: idempotent and removable by deleting the block.

## Open findings

- review (approve): minor — selftest covers an existing CLAUDE.md only; created-if-missing checked by hand in a temp git project (added, then 'rule already there', 3-line block). No fix.
- final review (pass): no guard or test removed (3 removed lines are the edited ones); writes only after the user's yes, never ~/.claude/CLAUDE.md. Minor: a setup re-run asks again even when the block exists (the command then adds nothing). No fix.

## Tests

selftest board, git, tokens: passed (worktree, f978e43); selftest board passed after rebase (e18e817)

## External state

none

## Notes

- Plugins have no install hook (Claude Code): the earliest points are /kanban setup (interactive; skills/kanban/setup.md) and the SessionStart hook (hooks/hooks.json, startup matcher runs board.py update-check). A SessionStart hook can also inject context without editing any file: compare it with writing CLAUDE.md, but the user asked for CLAUDE.md.
- Security rule: writing a project file needs the user's approval; setup is interactive (ask there). Never touch the user-level ~/.claude/CLAUDE.md.
- Keep the rule short (2-3 lines), in a marked block so it is found, not duplicated, and removable.
- The user started this card from the CLI ask on 2026-12-06.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest board` -> board.py: selftest passed (board) (on e18e817)
- Diff: 5 files changed, 33 insertions(+), 3 deletions(-)
- Commits: e18e817 feat: board.py claude-md adds the openKanban chat rule to CLAUDE.md; setup asks first
- Open findings: - review (approve): minor — selftest covers an existing CLAUDE.md only; created-if-missing checked by hand in a temp git project (added, then 'rule already there', 3-line block). No fix. - final review (pass): no guard or test removed (3 removed lines are the edited ones); writes only after the user's yes, never ~/.claude/CLAUDE.md. Minor: a setup re-run asks again even when the block exists (the command then adds nothing). No fix.
- [x] claude-md adds a 2-3 line marked block, creates CLAUDE.md if missing, second run adds nothing — selftest board (test_board_basics claude-md test) + temp git project: 'added', then 'rule already there', file is the 3-line block
- [x] setup asks the user first, never touches ~/.claude/CLAUDE.md — skills/kanban/setup.md step 5e (default yes, runs board.py claude-md only on yes)
- [x] targeted tests pass — selftest board passed on e18e817 (rebased on main)

## Retro

- Slowed us: board.py needs a git repo, so the created-if-missing check needed git init in the temp project; mirroring gitignore kept the card small.
- Fix waves: 0
- Open findings at ship: - review (approve): minor — selftest covers an existing CLAUDE.md only; created-if-missing checked by hand in a temp git project (added, then 'rule already there', 3-line block). No fix. - final review (pass): no guard or test removed (3 removed lines are the edited ones); writes only after the user's yes, never ~/.claude/CLAUDE.md. Minor: a setup re-run asks again even when the block exists (the command then adds nothing). No fix.

## Release

`/kanban setup` now offers to add a short marked openKanban rule to the project's CLAUDE.md (dev tasks go to the board); new `board.py claude-md` adds it once and never twice.
