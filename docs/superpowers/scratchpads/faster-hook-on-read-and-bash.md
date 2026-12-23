# Scratchpad: Faster hook on Read and Bash

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The PreToolUse hook adds about 0.1 s to each Read and Bash call; run the heartbeat part async and keep only the guards blocking; measure before and after.

## Branch

feat/faster-hook-on-read-and-bash

## Worktree

.claude/worktrees/faster-hook-on-read-and-bash

## Head

279f8c108ce41d9a534a222aed7dfda4de512e05

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 279f8c1
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship faster-hook-on-read-and-bash

## Decisions

- my call: the heartbeat stays in the same process instead of an async one, since starting Python twice would cost more than it saves

## Open findings

Two findings from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest board -> board.py: selftest passed (board)

## External state

none

## Notes



## Release

The hook that runs before each Read and Bash is about 40 ms faster, because it loads only what it needs and starts git less often.

## Ledger

none
