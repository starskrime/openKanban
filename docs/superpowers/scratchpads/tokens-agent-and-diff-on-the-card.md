# Scratchpad: Tokens, agent and diff on the card

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Show on a web board card the tokens used so far, the current agent and phase, and a way to see the branch diff; related to the held idea about a token budget.

## Branch

feat/tokens-agent-and-diff-on-the-card

## Worktree

.claude/worktrees/tokens-agent-and-diff-on-the-card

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

- Separate read-only review that drove the board in a browser at 1440, 1100 and 390 px, light and dark: an open Diff tab went stale; files new to git were missing; a huge diff held up the whole board; a card in QA could name the wrong agent; the diff could take the git lock from the agent. All fixed.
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
