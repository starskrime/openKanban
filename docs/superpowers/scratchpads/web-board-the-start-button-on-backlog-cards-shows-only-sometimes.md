# Scratchpad: Web board: the Start button on Backlog cards shows only sometimes

## Card
user: "i see some problms on web ui. 2nd start button sometimes i see on backlog card sometimes no." Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
On the web board, find why the Start button on a Backlog card appears for some cards or at some times and not others, and make it show consistently by one clear rule; done when the rule is stated and every Backlog card that rule covers shows Start, checked across board states (running, pausing, paused).

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
- [ ] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Size the card (step 3).

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- Cause found by the previous card (v0.50.1, unverified): board.js (~L466) shows a card Start only when flying().length < limit and (state running or nothing flying); between polls flying() flips as cards move, and while paused/pausing with a card in flight it hides.
- v0.50.1 added data.working (/api/board) and the header Pause menu; reuse it if it helps.
- Related Backlog card, not this card's scope: "Web board: the top right says Pausing while a started run works".

## Release
none

## Ledger
none
