# Scratchpad: One main button per card

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Web board cards show up to five buttons; keep one main action and put the rest in a keyboard-friendly menu.

## Branch

feat/one-main-button-per-card

## Worktree

.claude/worktrees/one-main-button-per-card

## Head

dcec9e4c7e2ae59a4d88d1e4fdb0630180b4c90b

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — dcec9e4
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship one-main-button-per-card

## Decisions

- my call: the browser's own popover, so a scrolling column cannot cut the menu off; it needs a browser from 2024 or later

## Open findings

One finding from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest web -> board.py: selftest passed (web)

## External state

none

## Notes



## Release

Each card on the web board has one main button; the rest sit under More, which works from the keyboard. The header's Pause menu uses the same code.

## Ledger

none
