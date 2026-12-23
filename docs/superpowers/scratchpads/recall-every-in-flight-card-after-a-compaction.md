# Scratchpad: Recall every in-flight card after a compaction

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

board.py recall restores only the first in-flight card; give one short line per in-flight card (title, slug, column, phase, next action, scratchpad path) instead of one whole scratchpad.

## Branch

feat/recall-every-in-flight-card-after-a-compaction

## Worktree

.claude/worktrees/recall-every-in-flight-card-after-a-compaction

## Head

643ed48d7e6c6fed1f3e3bd28e351551eb9bea9a

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 643ed48
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship recall-every-in-flight-card-after-a-compaction

## Decisions

- my call: the lead gets the path, not the scratchpad, because it only reads card reports

## Open findings

I read the diff myself; no separate reviewer. No open findings.

## Tests

python3 skills/kanban/board.py selftest parallel & a=$!; python3 skills/kanban/board.py selftest board & b=$!; wait $a && wait $b -> board.py: selftest passed (parallel); board.py: selftest passed (board)

## External state

none

## Notes

none

## Release

After a compaction your session remembers every card in flight. It used to get back only the first card, with that card's whole scratchpad. It now gets one short line per card: title, column, phase, next action and where its scratchpad is.

## Ledger

none
