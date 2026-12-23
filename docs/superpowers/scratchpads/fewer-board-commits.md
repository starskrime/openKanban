# Scratchpad: Fewer board commits

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

About 530 commits only update the board; combine board bookkeeping per phase without losing the pause and resume safety or the flow metrics that read this history.

## Branch

feat/fewer-board-commits

## Worktree

.claude/worktrees/fewer-board-commits

## Head

44599311de748a2aa7cd4b912b4cbb29b74414a9

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 4459931
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship fewer-board-commits

## Decisions

- my call: `resume --goal` still makes its own commit, since it happens once per run

## Open findings

none

## Tests

python3 skills/kanban/board.py selftest moves -> board.py: selftest passed (moves)

## External state

none

## Notes



## Release

Fewer bookkeeping commits: a card now takes five from start to QA instead of nine. Starting a run is one commit, picking a card and lowering the budget is one, and a move commits the card's notes with it.

## Ledger

none
