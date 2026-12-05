# Scratchpad: Web board: the Start button on Backlog cards shows only sometimes

## Card line

- **Web board: the Start button on Backlog cards shows only sometimes** (asked 2026-12-05) — user: "i see some problms on web ui. 2nd start button sometimes i see on backlog card sometimes no.". Size: small. Phase: build. Branch: `fix/web-board-start-on-backlog`. Scratchpad: `docs/superpowers/scratchpads/web-board-the-start-button-on-backlog-cards-shows-only-sometimes.md`.
  Prompt: On the web board, find why the Start button on a Backlog card appears for some cards or at some times and not others, and make it show consistently by one clear rule; done when the rule is stated and every Backlog card that rule covers shows Start, checked across board states (running, pausing, paused).
  Accept: my call: the rule is stated in the scratchpad Decisions: every Backlog card not on HOLD shows Start, in every board state (running, pausing, paused) and on every poll, and a HOLD card never does; board.js draws a card's Start from that rule alone; a card Start the board cannot take now is refused with a message that says why (running at the limit: it can start when the card in flight ships; paused or pausing with a card in flight: use Resume), checked by selftest parallel

## Card

user: "i see some problms on web ui. 2nd start button sometimes i see on backlog card sometimes no." Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt

On the web board, find why the Start button on a Backlog card appears for some cards or at some times and not others, and make it show consistently by one clear rule; done when the rule is stated and every Backlog card that rule covers shows Start, checked across board states (running, pausing, paused).

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [x] tests
- [ ] ship

## Decisions

- Rule (my call): every Backlog card not on HOLD shows Start, in every board state (running, pausing, paused) and on every poll; a HOLD card never does. The server stays the judge: a Start it cannot take now is refused with why (running at the limit: start it when the card in flight ships; otherwise use Resume). Reason: the button no longer flips with in-flight cards between polls, and no disabled buttons.
- Size small, no spec or plan.

## Open findings

- Review (inline, no subagent tool): approve. Accept items met: board.js draws Start from !c.hold alone (board.js:466); slug refusal on a running board at the limit says when it ships, paused/pausing says Resume (web.py:226-228); selftest parallel and web pass. Minor, not fixed: at N>1 the text 'A card is in Doing, QA: start this card when it ships' leaves 'it' loose; cosmetic.
- Final review: pass. Branch = web.py, board.js, test_parallel.py only; server guard kept (web.py:223) and tested per state; no test removed. No findings above minor.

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

## Evidence

- Tests: `board.py selftest parallel; board.py selftest web; node --check board.js` -> selftest passed (parallel); selftest passed (web); node --check ok (on 4466deb)
- Diff: 3 files changed, 12 insertions(+), 7 deletions(-)
- Commits: 4466deb web: every non-HOLD Backlog card shows Start; a refused card Start says why
- Open findings: - Review (inline, no subagent tool): approve. Accept items met: board.js draws Start from !c.hold alone (board.js:466); slug refusal on a running board at the limit says when it ships, paused/pausing says Resume (web.py:226-228); selftest parallel and web pass. Minor, not fixed: at N>1 the text 'A card is in Doing, QA: start this card when it ships' leaves 'it' loose; cosmetic. - Final review: pass. Branch = web.py, board.js, test_parallel.py only; server guard kept (web.py:223) and tested per state; no test removed. No findings above minor.
- Note: branch not rebased on main
- [x] the rule is stated in the scratchpad Decisions — Decisions: every Backlog card not on HOLD shows Start in every board state and poll; HOLD never
- [x] board.js draws a card's Start from that rule alone — board.js:466 if (!c.hold) row.appendChild(button("Start"...; test_parallel asserts that string
- [x] a card Start the board cannot take now is refused with why — test_parallel: running at limit -> 'A card is in Doing: start this card when it ships.'; paused with card in flight -> 'use Resume to continue it.'; slug Start accepted in running, paused, pausing with nothing in flight
- [x] checked by selftest parallel — selftest passed (parallel), plus selftest web

## Retro

- Slowed us: The card Start hid itself by mirroring server rules in the page; showing it by one rule and letting the server explain refusals removed the flicker.
- Fix waves: 0
- Open findings at ship: - Review (inline, no subagent tool): approve. Accept items met: board.js draws Start from !c.hold alone (board.js:466); slug refusal on a running board at the limit says when it ships, paused/pausing says Resume (web.py:226-228); selftest parallel and web pass. Minor, not fixed: at N>1 the text 'A card is in Doing, QA: start this card when it ships' leaves 'it' loose; cosmetic. - Final review: pass. Branch = web.py, board.js, test_parallel.py only; server guard kept (web.py:223) and tested per state; no test removed. No findings above minor.

## Release

0.50.2 (patch). Fixed: every Backlog card not on HOLD now shows Start in every board state (running, pausing, paused) and on every poll; when the board can't take it now, the click says why (running at the limit: start it when the card in flight ships; otherwise use Resume).
