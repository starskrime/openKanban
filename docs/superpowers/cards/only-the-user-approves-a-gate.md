# Scratchpad: Only the user approves a gate

## Card line

- **Only the user approves a gate** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/only-the-user-approves-a-gate.md`. Branch: `fix/only-the-user-approves-a-gate`.
  Prompt: The PreToolUse hook refuses board.py approve and /api/approve from an agent, as it does for lessons, and a CLI approval is not labelled (web) in git; done when a selftest shows the hook refusing both and the user's own terminal still working.
  Accept: the hook refuses board.py approve and /api/approve from any agent and says how the user approves; the same command in the user's own terminal still approves; git names a CLI approval (terminal) and a web one (web)

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The PreToolUse hook refuses board.py approve and /api/approve from an agent, as it does for lessons, and a CLI approval is not labelled (web) in git; done when a selftest shows the hook refusing both and the user's own terminal still working.

## Steps

none

## Done

- [x] size
- [x] build — 10513ce
- [x] review
- [x] tests
- [ ] ship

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest board gates git paths web` -> board.py: selftest passed (board, gates, git, paths, web) (on 9a794bc)
- Diff: 7 files changed, 88 insertions(+), 8 deletions(-)
- Commits: 9a794bc Approve guard: judge the shell words, not prose; Edit and Write of backlog.md too; e2b665e Only the user approves a gate: the hook refuses approve from agents
- Open findings: One review by a separate agent: 5 findings, all fixed (prose refused, read-only greps refused, line continuation missed, tool names near /api/approve, Edit and Write not covered). The fixes were checked by tests, not by a second review.
- Note: branch not rebased on main
- [x] the hook refuses board.py approve and /api/approve from any agent and says how the user approves — selftest board: 10 approve commands, a localhost curl, a python urlopen, and Edit and Write of an Approved line are all denied, for the main session and a card agent, with the user's two ways named; the real hook command run by hand denies too
- [x] the same command in the user's own terminal still approves — selftest gates and paths: board.py approve run as a plain process still approves; the hook only sees Claude's tool calls
- [x] git names a CLI approval (terminal) and a web one (web) — selftest gates: git log says (terminal); selftest web: the web route still says (web)

## Retro

- Slowed us: The first guard was a regex that refused ordinary commit messages; the reviewer's list of everyday commands found it, my own tests did not.
- Fix waves: 0
- Open findings at ship: One review by a separate agent: 5 findings, all fixed (prose refused, read-only greps refused, line continuation missed, tool names near /api/approve, Edit and Write not covered). The fixes were checked by tests, not by a second review.
Lesson candidate: A guard on commands needs a list of everyday commands it must let through, not only the ones it must refuse.

## Release

Only you can approve a gate now. Claude's hook refuses `board.py approve`, the web board's approve address, and writing the Approved line into backlog.md, and tells you the two ways to approve: the web board, or your own terminal. Git also says where an approval came from: (terminal) or (web).
