# Scratchpad: Web board still shows claude-kanban

## Card
user: "kanban web still shows claude-kanban." (asked 2026-11-28). Size: small. No spec or plan.
(The rest of that card's words, about Start/Running and the toggle, shipped in v0.24.0; this card is only the name.)

## Prompt
The web board header shows claude-kanban, not openKanban. The project name comes from os.path.basename(root) in board.py, so it shows the folder name; derive it from the git remote's repo name (origin URL, minus any .git suffix) and fall back to the folder name when there is no remote. No folder rename; works for any user's project. Done when, with this folder still named claude-kanban and origin pointing at starskrime/openKanban, the header reads openKanban, and a repo with no remote shows its folder name.

## Steps

- 1 using-git-worktrees — 2026-11-29T09:22:44 — worktree .claude/worktrees/web-project-name on fix/web-project-name from main 29bd9cb

## Branch
fix/web-project-name

## Worktree
.claude/worktrees/web-project-name

## Head
none

## Step
6 Build, task 1 of 1

## Done
none

## In flight
implementer (sonnet): project_name(root) helper from origin URL + selftest, in the worktree

## Next action
Wait for the implementer (sonnet, TDD), then log test-driven-development and send the tests role.

## Decisions
- my call: Size small — one helper in board.py plus two call sites (board.py:3209, 3223) and a selftest; no new design.
- my call: fix/ branch — the user reported it as wrong output.
- my call: drift check native — the prompt adds only the mechanism (origin URL) and the fallback, both implied by "still shows claude-kanban"; nothing dropped.

## Open findings
none

## Tests
none

## External state
none

## Notes
- Name set at skills/kanban/board.py:3209 and :3223 as os.path.basename(root); selftest asserts it at :4105.

## Release
none

## Ledger
none
