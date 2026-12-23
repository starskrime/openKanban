# Scratchpad: Faster hook on Read and Bash

## Card line

- **Faster hook on Read and Bash** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/faster-hook-on-read-and-bash.md`. Branch: `feat/faster-hook-on-read-and-bash`.
  Prompt: The PreToolUse hook adds about 0.1 s to each Read and Bash call; run the heartbeat part async and keep only the guards blocking; measure before and after.
  Accept: the hook takes less time on each Bash and Read, measured before and after; every guard still blocks what it blocked

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The PreToolUse hook adds about 0.1 s to each Read and Bash call; run the heartbeat part async and keep only the guards blocking; measure before and after.

## Steps

none

## Done

- [x] size
- [x] build — 279f8c1
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: the heartbeat stays in the same process instead of an async one, since starting Python twice would cost more than it saves

## Open findings

Two findings from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest board -> board.py: selftest passed (board)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest board` -> board.py: selftest passed (board) (on 200bb31)
- Diff: 7 files changed, 35 insertions(+), 20 deletions(-)
- Commits: 200bb31 feat: a faster hook on Read and Bash
- Open findings: Two findings from the separate review, fixed.
- Note: branch not rebased on main
- [x] the hook takes less time on each Bash and Read, measured before and after — timed the hook on this Mac: a Bash call went from 116 to 81 ms and a Read from 124 to 80 ms, of which about 40 ms is Python starting
- [x] every guard still blocks what it blocked — the tests for every guard (paused board, big reads, lessons, approvals) pass unchanged

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: Two findings from the separate review, fixed.

## Release

The hook that runs before each Read and Bash is about 40 ms faster, because it loads only what it needs and starts git less often.
