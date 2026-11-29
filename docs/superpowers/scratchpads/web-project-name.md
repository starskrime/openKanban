# Scratchpad: Web board still shows claude-kanban

## Card
user: "kanban web still shows claude-kanban." (asked 2026-11-28). Size: small. No spec or plan.
(The rest of that card's words, about Start/Running and the toggle, shipped in v0.24.0; this card is only the name.)

## Prompt
The web board header shows claude-kanban, not openKanban. The project name comes from os.path.basename(root) in board.py, so it shows the folder name; derive it from the git remote's repo name (origin URL, minus any .git suffix) and fall back to the folder name when there is no remote. No folder rename; works for any user's project. Done when, with this folder still named claude-kanban and origin pointing at starskrime/openKanban, the header reads openKanban, and a repo with no remote shows its folder name.

## Steps

- 1 using-git-worktrees — 2026-11-29T09:22:44 — worktree .claude/worktrees/web-project-name on fix/web-project-name from main 29bd9cb
- 2 test-driven-development — 2026-11-29T09:24:43 — 73aee24: red NameError project_name -> green selftest passed (implementer report)
- 3 tests — 2026-11-29T09:26:05 — selftest; node --check; plugin validate; plugin test -> selftest passed; node --check clean; validate passed; plugin test 22 pass 0 fail on 73aee24

## Branch
fix/web-project-name

## Worktree
.claude/worktrees/web-project-name

## Head
none

## Step
7 Review

## Done
- project_name(root) from origin URL, used at /api/setup and /api/board, selftest cases — 73aee24 — why: header showed the folder name

## In flight
final review (opus) of 29bd9cb..73aee24

## Next action
On the final review's report: log requesting-code-review, then receiving-code-review with one fix wave.

## Decisions
- my call: Size small — one helper in board.py plus two call sites (board.py:3209, 3223) and a selftest; no new design.
- my call: fix/ branch — the user reported it as wrong output.
- my call: drift check native — the prompt adds only the mechanism (origin URL) and the fallback, both implied by "still shows claude-kanban"; nothing dropped.

## Open findings
none

## Tests
selftest; node --check; plugin validate; plugin test -> all green (22/0) on 73aee24 (tests role)

## External state
none

## Notes
- Name set at skills/kanban/board.py:3209 and :3223 as os.path.basename(root); selftest asserts it at :4105.

## Release
none

## Ledger
none
