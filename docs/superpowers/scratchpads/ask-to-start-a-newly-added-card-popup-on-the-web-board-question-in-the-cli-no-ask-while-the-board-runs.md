# Scratchpad: Ask to start a newly added card: popup on the web board, question in the CLI, no ask while the board runs

## Card
user: "i want kanban board ask to start the added ticket to process, i want popup on web ui and intereative ask on cli in claude code . if board already in progress then no needs to ask because board will grab and work on it automatically" Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
When a card is added (backlog add in Claude Code, or Add on the web board) and the board is paused or idle, ask the user whether to start it now: a popup on the web board after Add, and an interactive question (AskUserQuestion) in Claude Code after /kanban backlog add; yes starts the board on that card as the web card Start does, no leaves it in Backlog; when the board is already running, ask nothing because the board picks the card up by itself; done when both asks appear only on a paused or idle board, yes starts that card, no changes nothing, and a running board shows no ask.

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
- Web Add already exists (board.js Add button, web.py add); web card Start exists (v0.50.2 always shows Start on Backlog cards; it sends start (...) to the session via the band mod in hooks/register.tsx).
- CLI ask: the Lead runs /kanban backlog add in the main session, so the ask is an AskUserQuestion by the Lead after intake (a rule in skills/kanban/SKILL.md Route row and reference.md § Route cells), not by board.py.
- Board running = Board: RUNNING (pick takes cards by itself); paused or pausing, or running with nothing pickable = ask. Use data.working (v0.50.1) if it helps.
- Card Ship gaps runs in parallel; it touches ship.py, card-lead SKILL.md and maybe skills/kanban/SKILL.md; rebase before review and ship.

## Release
none

## Ledger
none
