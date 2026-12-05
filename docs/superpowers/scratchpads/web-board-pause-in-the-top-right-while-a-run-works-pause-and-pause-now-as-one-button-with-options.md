# Scratchpad: Web board: Pause in the top right while a run works; Pause and Pause now as one button with options

## Card
user: "i see some problms on web ui. first of all i see start button on top right during active agent running but should be pause also my ask was pause and pause now shold be single button and on clikc opens options." Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt
On the web board, while the board is running (agents working cards), the top-right control shows Pause, not Start; Pause and Pause now become one Pause button that opens a menu with both options on click; done when a running board shows the Pause button, its menu offers Pause and Pause now, and each does what board.py pause / pause now do.

## Branch
fix/web-board-pause-top-right

## Worktree
/Users/bakirtalibov/Desktop/claude-kanban/.worktrees/web-board-pause-top-right

## Head
none

## Step
5 Build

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
Build: band mod heartbeat writes busy; /api/board adds working; board.js shows the Pause menu (not Start) while working.

## Decisions
- The combined Pause menu (Pause on next ticket / Pause now) already exists in board.js pauseMenu. The bug: a running board with nothing in flight and a pickable Backlog counts as idle (readyToStart) and shows Start, which is what happens while the Lead does intake or between cards. Fix: the band mod heartbeat writes its busy flag; /api/board returns working (fresh heartbeat and busy); board.js treats a working board as not idle and shows the Pause menu.

## Open findings
none

## Tests
none

## External state
none

## Notes
Related Backlog cards (not this card's scope): "Web board: the top right says Pausing while a started run works" and "Web board: the Start button on Backlog cards shows only sometimes".
- Pausing cause: flow._pause sets "pausing" when a card is in Doing and nothing in board.js reads a working Lead, so after the card ships the Lead stops and the board stays "pausing" until pause completes; the header then reads Pausing.
- Card Start cause: board.js L466 shows a card Start only when flying().length < limit and (state running or nothing flying); between polls flying() flips as cards move, and while paused/pausing with a card in flight it hides.

## Release
none

## Ledger
none
