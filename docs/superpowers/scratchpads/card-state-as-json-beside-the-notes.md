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

none

## Step

7 Review: report in

## Steps

none

## Done

- [x] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight

none

## Next action

Fix the findings that are real, in one round; then QA and ship.

## Decisions

none

## Open findings

- Separate read-only review, all reproduced: `board.py task` could break another card's ship; a Blocked card's state file blocked other ships; an Accept item containing `::` could not ship; a git-ignored state file stopped a move; a rollback read the old state outside its lock. All fixed, with tests for the first four.
- Verdict: ship after those fixes.

## Tests

none

## External state

none

## Notes

none

## Release

none

## Ledger

none
