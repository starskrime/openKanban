# Scratchpad: Web board: the top right says Pausing while a started run works

## Card
user: "i see some problms on web ui. also i see on top right pausing but i did ask start and he did run agents to develop" Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
On the web board, the top-right status said Pausing even though the user started the board and agents were developing cards; find why and make the status match the real board state; done when a started run shows Running in the top right while it works, and Pausing only after the user asks to pause.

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
- Cause noted by card v0.50.1 (unverified): flow._pause sets pausing when a card is in Doing; after that card ships the Lead stops and the board stays pausing until pause completes, so the header reads Pausing.
- Observed by the Lead today: after v0.50.0 shipped the Board: line still read PAUSING after the card; the user then ran /kanban start (board.py resume) and agents worked. Check whether a web Start or /kanban start on a pausing board leaves pausing in place, and whether the header reads a stale state.
- v0.50.1 added data.working (/api/board) and the header Pause menu; v0.50.2 made Backlog Start always show.

## Release
none

## Ledger
none
