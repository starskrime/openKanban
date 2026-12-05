# Scratchpad: Web board: Pause in the top right while a run works; Pause and Pause now as one button with options

## Card line

- **Web board: Pause in the top right while a run works; Pause and Pause now as one button with options** (asked 2026-12-05) — user: "i see some problms on web ui. first of all i see start button on top right during active agent running but should be pause also my ask was pause and pause now shold be single button and on clikc opens options.". Size: small. Phase: intake. Branch: `fix/web-board-pause-top-right`. Scratchpad: `docs/superpowers/scratchpads/web-board-pause-in-the-top-right-while-a-run-works-pause-and-pause-now-as-one-button-with-options.md`.
  Prompt: On the web board, while the board is running (agents working cards), the top-right control shows Pause, not Start; Pause and Pause now become one Pause button that opens a menu with both options on click; done when a running board shows the Pause button, its menu offers Pause and Pause now, and each does what board.py pause / pause now do.
  Accept: my call: while a Claude Code session works the board (band mod heartbeat says busy) the top right shows the Pause button and no lone Start, even with nothing in Doing; the Pause button opens a menu with Pause (on next ticket) and Pause now, which post /api/pause now false / true like board.py pause / pause now; an idle running board and a paused board still show Start; selftest web passes

## Card

user: "i see some problms on web ui. first of all i see start button on top right during active agent running but should be pause also my ask was pause and pause now shold be single button and on clikc opens options." Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt

On the web board, while the board is running (agents working cards), the top-right control shows Pause, not Start; Pause and Pause now become one Pause button that opens a menu with both options on click; done when a running board shows the Pause button, its menu offers Pause and Pause now, and each does what board.py pause / pause now do.

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [x] tests
- [ ] ship

## Decisions

- The combined Pause menu (Pause on next ticket / Pause now) already exists in board.js pauseMenu. The bug: a running board with nothing in flight and a pickable Backlog counts as idle (readyToStart) and shows Start, which is what happens while the Lead does intake or between cards. Fix: the band mod heartbeat writes its busy flag; /api/board returns working (fresh heartbeat and busy); board.js treats a working board as not idle and shows the Pause menu.

## Open findings

none blocking. Review (c2d39c5): approve. Minor, not fixed: busy is the mod's in-memory flag; if a main-loop turn ever ends without turn.complete the beat stays busy and the header keeps Pause, the same flag that already holds web Start submits (register.tsx L108), so no new risk.
Final review (c2d39c5): approve, no findings. Whole diff is the heartbeat busy flag -> /api/board working -> board.js header; nothing removed, nothing extra; Pause menu (pre-existing pauseMenu) posts now false, Pause now confirms then posts now true; paused and idle running keep Start.

## Tests

selftest web: passed (new /api/board working check, red first). claude plugin test .: 37 pass (new busy heartbeat test, red first). node --check board.js ok.

## External state

none

## Notes

Related Backlog cards (not this card's scope): "Web board: the top right says Pausing while a started run works" and "Web board: the Start button on Backlog cards shows only sometimes".
- Pausing cause: flow._pause sets "pausing" when a card is in Doing and nothing in board.js reads a working Lead, so after the card ships the Lead stops and the board stays "pausing" until pause completes; the header then reads Pausing.
- Card Start cause: board.js L466 shows a card Start only when flying().length < limit and (state running or nothing flying); between polls flying() flips as cards move, and while paused/pausing with a card in flight it hides.

## Evidence

- Tests: `board.py selftest web; claude plugin test .` -> selftest passed (web); 37 pass 0 fail (on c2d39c5)
- Diff: 8 files changed, 48 insertions(+), 11 deletions(-)
- Commits: c2d39c5 fix(web): show the Pause menu, not Start, while a session works the board
- Open findings: none blocking. Review (c2d39c5): approve. Minor, not fixed: busy is the mod's in-memory flag; if a main-loop turn ever ends without turn.complete the beat stays busy and the header keeps Pause, the same flag that already holds web Start submits (register.tsx L108), so no new risk. Final review (c2d39c5): approve, no findings. Whole diff is the heartbeat busy flag -> /api/board working -> board.js header; nothing removed, nothing extra; Pause menu (pre-existing pauseMenu) posts now false, Pause now confirms then posts now true; paused and idle running keep Start.
- Note: branch not rebased on main
- [x] while a session works (heartbeat busy) the top right shows Pause and no lone Start, even with nothing in Doing — board.js L213 readyToStart needs !data.working, L291 working -> [pauseMenu]; register.test.tsx busy heartbeat test; test_web_server working cases
- [x] the Pause button opens a menu with Pause (on next ticket) and Pause now posting /api/pause now false/true — board.js pauseMenu L300-308 posts {now:false}; Pause now -> askPauseNow posts {now:true}, same handler as board.py pause / pause now
- [x] an idle running board and a paused board still show Start — board.js L291 working false + pickable + nothing flying -> else branch Start; paused -> else branch Start (resume); test_web_server stale/idle beat gives working false
- [x] selftest web passes — board.py: selftest passed (web)

## Retro

- Slowed us: The heartbeat already ran every 5 s; adding one busy flag was the whole fix, no new endpoint or file.
- Fix waves: 0
- Open findings at ship: none blocking. Review (c2d39c5): approve. Minor, not fixed: busy is the mod's in-memory flag; if a main-loop turn ever ends without turn.complete the beat stays busy and the header keeps Pause, the same flag that already holds web Start submits (register.tsx L108), so no new risk. Final review (c2d39c5): approve, no findings. Whole diff is the heartbeat busy flag -> /api/board working -> board.js header; nothing removed, nothing extra; Pause menu (pre-existing pauseMenu) posts now false, Pause now confirms then posts now true; paused and idle running keep Start.

## Release

0.50.1 (patch). Fixed: while a Claude Code session works the board, the web board's top right shows the Pause menu (Pause on next ticket / Pause now), not a lone Start; the band mod heartbeat now carries busy and /api/board returns working.
