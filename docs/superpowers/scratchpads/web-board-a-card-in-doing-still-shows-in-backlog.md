# Scratchpad: Web board: a card in Doing still shows in Backlog

## Card
user: "also found that card was in doing but web still was in backlog" Asked 2026-12-05. Size: small. Spec and plan: none yet.

## Prompt
On the web board, a card that backlog.md has in Doing still showed in the Backlog column; find why the web board shows a stale column (missed refresh, cached /api/board, the served board.js version, or the pick's move not reaching the page) and fix it at the root; done when a card moved to Doing by board.py pick shows in Doing on the open web board within one refresh, with a test for it.

## Branch
`fix/web-board-a-card-in-doing-still-shows-in-backlog`

## Worktree
`.claude/worktrees/web-board-a-card-in-doing-still-shows-in-backlog`

## Head
16a0358

## Step
7 QA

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
Rebase on main, run `selftest web`, approval ship, evidence, retro, ship.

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

## Release
none

## Ledger
none
