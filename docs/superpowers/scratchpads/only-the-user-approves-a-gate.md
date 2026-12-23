# Scratchpad: Only the user approves a gate

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The PreToolUse hook refuses board.py approve and /api/approve from an agent, as it does for lessons, and a CLI approval is not labelled (web) in git; done when a selftest shows the hook refusing both and the user's own terminal still working.

## Branch

fix/only-the-user-approves-a-gate

## Worktree

.claude/worktrees/only-the-user-approves-a-gate

## Head

10513ce3bc827d3d4279022759ce36a5b0976384

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 10513ce
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship only-the-user-approves-a-gate

## Decisions

- my call: the guard reads shell words, so prose in commit messages and greps passes
- my call: Edit and Write of backlog.md are hooked too, filtered by the hook's if field so other edits cost nothing

## Open findings

One review by a separate agent: 5 findings, all fixed (prose refused, read-only greps refused, line continuation missed, tool names near /api/approve, Edit and Write not covered). The fixes were checked by tests, not by a second review.

## Tests

python3 skills/kanban/board.py selftest board gates git paths web -> board.py: selftest passed (board, gates, git, paths, web)

## External state

none

## Notes

It is a guard against a well-meaning agent, not a sandbox.

## Release

Only you can approve a gate now. Claude's hook refuses `board.py approve`, the web board's approve address, and writing the Approved line into backlog.md, and tells you the two ways to approve: the web board, or your own terminal. Git also says where an approval came from: (terminal) or (web).

## Ledger

none
