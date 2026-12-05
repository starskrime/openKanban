# Scratchpad: Web board: a card in Doing still shows in Backlog

## Card line

- **Web board: a card in Doing still shows in Backlog** (asked 2026-12-05) — user: "also found that card was in doing but web still was in backlog". Size: small. Phase: build. Branch: `fix/web-board-a-card-in-doing-still-shows-in-backlog`. Scratchpad: `docs/superpowers/scratchpads/web-board-a-card-in-doing-still-shows-in-backlog.md`.
  Prompt: On the web board, a card that backlog.md has in Doing still showed in the Backlog column; find why the web board shows a stale column (missed refresh, cached /api/board, the served board.js version, or the pick's move not reaching the page) and fix it at the root; done when a card moved to Doing by board.py pick shows in Doing on the open web board within one refresh, with a test for it.
  Accept: a card that changes column redraws on the next poll even while focus sits on its card buttons (the Start just pressed); open forms and the open Pause menu still hold the redraw; a test checks it.

## Card

user: "also found that card was in doing but web still was in backlog" Asked 2026-12-05. Size: small. Spec and plan: none yet.

## Prompt

On the web board, a card that backlog.md has in Doing still showed in the Backlog column; find why the web board shows a stale column (missed refresh, cached /api/board, the served board.js version, or the pick's move not reaching the page) and fix it at the root; done when a card moved to Doing by board.py pick shows in Doing on the open web board within one refresh, with a test for it.

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: Size small, no spec or plan — why: one function in board.js plus a test.
- my call: root cause is board.js draw()'s card-actions focus hold, not caching — why: /api/board is no-store and rebuilt per call; after Start, focus is restored onto the same Start button while the card is still in Backlog, so later polls redraw only the header.
- my call: release the hold when any card's column changes (placeOf signature), keep it for open forms and the Pause menu — why: smallest change that fixes the stale column without stealing focus on ordinary polls.

## Open findings

none (review and final review: pass, no findings)

## Tests

`python3 skills/kanban/board.py selftest web` — board.py: selftest passed (web). Files: skills/kanban/web/board.js, skills/kanban/tests/test_web_server.py.

## External state

none

## Notes

- The user reported it on 2026-12-05 while card Detect stuck card agents was in Doing; they started this card from the web board.
- Possible causes (Lead's guesses, unverified): the page missed a poll; /api/board or board.js cached; the web board served by the installed plugin copy 0.50.0 (cache) while main has newer code; the pick commit not seen by the server's board read.
- Another card agent (Detect stuck card agents) works in parallel in its own worktree; it touches hooks.py, SKILL.md, reference.md and may touch skills/kanban/web/board.js (stuck badge). Keep this card's diff small and rebase before ship.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on 0488c88)
- Diff: 2 files changed, 14 insertions(+), 3 deletions(-)
- Commits: 0488c88 fix(web): a card that changes column redraws even while focus sits on its buttons
- Open findings: none (review and final review: pass, no findings)
- [x] a card that changes column redraws on the next poll even while focus sits on its card buttons: draw() releases the hold when placeOf(data) differs; test_web_server check_08 runs placeOf in node (Backlog vs Doing differ) — checked
- [x] open forms and the open Pause menu still hold the redraw: formOpen() || menuOpen() branches kept; test asserts the condition string — checked
- [x] a test checks it: check_08_setup in skills/kanban/tests/test_web_server.py, red before the fix, green after — checked

## Retro

- Slowed us: nothing slowed us; the cause (draw() focus hold) was found by reading board.js, not by caching guesses
- Fix waves: 0
- Open findings at ship: none (review and final review: pass, no findings)

## Release

- Web board: a card the Lead picks now moves to Doing on the next poll, even when focus is still on its Start button.
