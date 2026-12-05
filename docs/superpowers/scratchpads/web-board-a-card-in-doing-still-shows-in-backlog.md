# Scratchpad: Web board: a card in Doing still shows in Backlog

## Card
user: "also found that card was in doing but web still was in backlog" Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
On the web board, a card that backlog.md has in Doing still showed in the Backlog column; find why the web board shows a stale column (missed refresh, cached /api/board, the served board.js version, or the pick's move not reaching the page) and fix it at the root; done when a card moved to Doing by board.py pick shows in Doing on the open web board within one refresh, with a test for it.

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
- The user reported it on 2026-12-05 while card Detect stuck card agents was in Doing; they started this card from the web board.
- Possible causes (Lead's guesses, unverified): the page missed a poll; /api/board or board.js cached; the web board served by the installed plugin copy 0.50.0 (cache) while main has newer code; the pick commit not seen by the server's board read.
- Another card agent (Detect stuck card agents) works in parallel in its own worktree; it touches hooks.py, SKILL.md, reference.md and may touch skills/kanban/web/board.js (stuck badge). Keep this card's diff small and rebase before ship.

## Release
none

## Ledger
none
