# Scratchpad: Card state as JSON beside the notes

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Keep a card's phase, tasks and Accept results in a small JSON state that board.py writes, and keep notes in the Markdown scratchpad; cards already in flight keep working.

## Branch

feat/card-state-as-json-beside-the-notes

## Worktree

.claude/worktrees/card-state-as-json-beside-the-notes

## Head

d6e6354836ee0e1606176ea385358d7b4a022fbb

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — d6e6354
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship card-state-as-json-beside-the-notes

## Decisions

- my call: the proofs match Accept items by their words, since counting them let one proof stand for another item
- my call: the notes stay in Markdown; the JSON file is removed when the card is archived

## Open findings

Five findings from the separate review, all fixed.

## Tests

python3 skills/kanban/board.py selftest archive -> board.py: selftest passed (archive)

## External state

none

## Notes



## Release

The board now keeps what it relies on (a card's phase, its tasks, the proof for each Accept item and the last test run) in a small file only `board.py` writes, so an agent rewriting its notes cannot lose it. `board.py task` adds and ticks tasks. A proof counts only for the Accept item it names. Cards already in flight keep working.

## Ledger

none
