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

- Separate read-only review: `it works` and `12 passed` still counted as proof. Fixed, with a test for each.
- Verdict: ship after that fix.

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
