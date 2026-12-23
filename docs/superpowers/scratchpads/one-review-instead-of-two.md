# Scratchpad: One review instead of two

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Merge the reviewer and final reviewer into one review; a second review only for risky cards, with a short written rule for what is risky.

## Branch

feat/one-review-instead-of-two

## Worktree

.claude/worktrees/one-review-instead-of-two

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

- Two separate read-only reviews covered this change together with card 12.
- First: Risk: on its own line was missed, the old role was still named in steps.py, instructions contradicted each other. Fixed.
- Second: `Risk: none` asked for two reviewers. Fixed.
- Verdict: ship after those fixes; the full test groups pass on the fixed branch.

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
