# Scratchpad: Lead and card instructions apart

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

A card agent is pointed at about 6k tokens of plugin text, Lead-only parts included; give each phase only the steps it needs, and measure the saving.

## Branch

feat/lead-and-card-instructions-apart

## Worktree

.claude/worktrees/lead-and-card-instructions-apart

## Head

001ad00960a2a718ace76355a04b71f55d1a96b8

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 001ad00
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship lead-and-card-instructions-apart

## Decisions

- my call: one new file, `card.md`, instead of one per step

## Open findings

Three findings from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes



## Release

The Lead and the card agent each get only their own instructions. A card agent is now sent about half as much text as before.

## Ledger

none
