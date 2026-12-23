# Scratchpad: Evals for the plugin's prompts

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Add a small claude plugin eval suite for the main journeys (add a card, status, a paused board, size a card, review finds a planted bug), with its cost stated; it runs only when asked, since each run costs model calls.

## Branch

feat/evals-for-the-plugin-s-prompts

## Worktree

.claude/worktrees/evals-for-the-plugin-s-prompts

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

- Separate read-only review: the add-a-card case would pass if code was written with Write or Bash. Fixed: it now checks that orders.py is unchanged and no code file appears.
- Verdict: ship.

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
