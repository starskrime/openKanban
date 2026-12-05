# Scratchpad: Web board: the Start button on Backlog cards shows only sometimes

## Card
user: "i see some problms on web ui. 2nd start button sometimes i see on backlog card sometimes no." Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt
On the web board, find why the Start button on a Backlog card appears for some cards or at some times and not others, and make it show consistently by one clear rule; done when the rule is stated and every Backlog card that rule covers shows Start, checked across board states (running, pausing, paused).

## Branch
fix/web-board-start-on-backlog

## Worktree
.claude/worktrees/web-board-the-start-button-on-backlog-cards-shows-only-sometimes

## Head
4466deb

## Step
7 Final review

## Steps
none

## Done
- [x] size
- [x] build
- [x] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Final review of the whole branch, then move to qa.

## Decisions
- Rule (my call): every Backlog card not on HOLD shows Start, in every board state (running, pausing, paused) and on every poll; a HOLD card never does. The server stays the judge: a Start it cannot take now is refused with why (running at the limit: start it when the card in flight ships; otherwise use Resume). Reason: the button no longer flips with in-flight cards between polls, and no disabled buttons.
- Size small, no spec or plan.

## Open findings
- Review (inline, no subagent tool): approve. Accept items met: board.js draws Start from !c.hold alone (board.js:466); slug refusal on a running board at the limit says when it ships, paused/pausing says Resume (web.py:226-228); selftest parallel and web pass. Minor, not fixed: at N>1 the text 'A card is in Doing, QA: start this card when it ships' leaves 'it' loose; cosmetic.

## Tests
- selftest parallel: passed (red first on the new slug refusal text).
- selftest web: passed.
- node --check board.js: ok.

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
