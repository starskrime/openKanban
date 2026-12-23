# Scratchpad: QA checks each Accept item for real

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

QA exercises each Accept item in the running product (a browser for UI cards, the real command for CLI cards) and records what it saw, instead of only rerunning tests.

## Branch

feat/qa-checks-each-accept-item-for-real

## Worktree

.claude/worktrees/qa-checks-each-accept-item-for-real

## Head

037df2a2e83babadaa53b04be07ee6caea02ccff

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 037df2a
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship qa-checks-each-accept-item-for-real

## Decisions

- my call: only empty phrases are refused; whether a described check is true is still the agent's word

## Open findings

One finding from the separate review (weak phrases still accepted), fixed.

## Tests

python3 skills/kanban/board.py selftest archive -> board.py: selftest passed (archive)

## External state

none

## Notes



## Release

QA has to show the feature working. For each Accept item the agent now uses it the way you would and writes down what it saw; `board.py evidence` refuses proofs like "tests pass" or "OK".

## Ledger

none
