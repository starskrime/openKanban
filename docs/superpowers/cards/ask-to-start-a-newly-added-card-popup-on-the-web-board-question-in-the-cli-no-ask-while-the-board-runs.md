# Scratchpad: Ask to start a newly added card: popup on the web board, question in the CLI, no ask while the board runs

## Card line

- **Ask to start a newly added card: popup on the web board, question in the CLI, no ask while the board runs** (asked 2026-12-06) — user: "i want kanban board ask to start the added ticket to process, i want popup on web ui and intereative ask on cli in claude code . if board already in progress then no needs to ask because board will grab and work on it automatically". Size: small. Phase: intake. Scratchpad: `docs/superpowers/scratchpads/ask-to-start-a-newly-added-card-popup-on-the-web-board-question-in-the-cli-no-ask-while-the-board-runs.md`. Branch: `feat/ask-to-start-a-newly-added-card-popup-on-the-web-board-question-in-the-cli-no-ask-while-the-board-runs`.
  Prompt: When a card is added (backlog add in Claude Code, or Add on the web board) and the board is paused or idle, ask the user whether to start it now: a popup on the web board after Add, and an interactive question (AskUserQuestion) in Claude Code after /kanban backlog add; yes starts the board on that card as the web card Start does, no leaves it in Backlog; when the board is already running, ask nothing because the board picks the card up by itself; done when both asks appear only on a paused or idle board, yes starts that card, no changes nothing, and a running board shows no ask.
  Accept: after web Add on a board with nothing in flight a popup asks to start the new card (Start runs it as card Start does, Not now changes nothing); /kanban backlog add with nothing in flight has the Lead ask with AskUserQuestion (yes: board.py move "<title>" top, Resume --cards 1, step 2; no: the existing line); a board with a card in flight shows no ask

## Card

user: "i want kanban board ask to start the added ticket to process, i want popup on web ui and intereative ask on cli in claude code . if board already in progress then no needs to ask because board will grab and work on it automatically" Asked 2026-12-05. Size: small. Spec and plan: none yet.

## Prompt

When a card is added (backlog add in Claude Code, or Add on the web board) and the board is paused or idle, ask the user whether to start it now: a popup on the web board after Add, and an interactive question (AskUserQuestion) in Claude Code after /kanban backlog add; yes starts the board on that card as the web card Start does, no leaves it in Backlog; when the board is already running, ask nothing because the board picks the card up by itself; done when both asks appear only on a paused or idle board, yes starts that card, no changes nothing, and a running board shows no ask.

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [x] tests
- [ ] ship

## Decisions

- Ask only when nothing is in flight (Doing, Ready for review, QA empty) and the Lead is not mid-turn: that is the paused or idle board where Start can take the card now; a paused board holding a card needs Resume, and web Start refuses it, so no ask there.
- Web: /api/add returns the new card's slug; after Add the board.js confirm popup offers Start (act /api/start {slug}) or Not now.
- CLI yes: `board.py move "<title>" top` (new, reuses move_card backlog-top), then **Resume** --cards 1 and step 2; same order and cards count as web Start on an idle board.
- my call: title_slug helper in web.py shared by /api/edit and /api/add — why: one slug rule, no copy.
- my call: web popup keeps focus on Not now (the safe button), Escape closes — why: same as the pause-now confirm.
- Size small: one popup, one server field, one CLI arg, two doc lines.

## Open findings

none (review and final review: pass, no findings; web asks also when RUNNING with nothing in flight and the Lead idle, which the header shows as idle and no one would pick the card, so that is correct)

## Tests

selftest moves, web, parallel, git: passed (a3bfc51). moves and web went red first.

## External state

none

## Notes

- Web Add already exists (board.js Add button, web.py add); web card Start exists (v0.50.2 always shows Start on Backlog cards; it sends start (...) to the session via the band mod in hooks/register.tsx).
- CLI ask: the Lead runs /kanban backlog add in the main session, so the ask is an AskUserQuestion by the Lead after intake (a rule in skills/kanban/SKILL.md Route row and reference.md § Route cells), not by board.py.
- Board running = Board: RUNNING (pick takes cards by itself); paused or pausing, or running with nothing pickable = ask. Use data.working (v0.50.1) if it helps.
- Card Ship gaps runs in parallel; it touches ship.py, card-lead SKILL.md and maybe skills/kanban/SKILL.md; rebase before review and ship.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest moves && python3 skills/kanban/board.py selftest web && python3 skills/kanban/board.py selftest parallel && python3 skills/kanban/board.py selftest git` -> selftest passed (moves, web, parallel, git) at 808a48e (on 808a48e)
- Diff: 8 files changed, 52 insertions(+), 11 deletions(-)
- Commits: 808a48e Ask to start a newly added card on an idle board
- Open findings: none (review and final review: pass, no findings; web asks also when RUNNING with nothing in flight and the Lead idle, which the header shows as idle and no one would pick the card, so that is correct)
- Note: branch not rebased on main
- [x] after web Add with nothing in flight a popup asks to start the new card (Start runs card Start, Not now changes nothing) — test_web_server: /api/add returns the slug; askStartAdded posts /api/start {slug}, Not now and Escape only close
- [x] /kanban backlog add with nothing in flight: the Lead asks with AskUserQuestion; yes runs board.py move "<title>" top, Resume --cards 1, step 2 — test_moves: move Beta top reorders in one commit, unknown title refuses; SKILL.md Route row and reference.md Route cell carry the ask
- [x] no: the existing line — reference.md: Not now changes nothing and prints the existing Added line
- [x] a board with a card in flight shows no ask — test_web_server: the Add path asks only under data && !flying().length && !data.working; reference.md: a running board or a card in flight gets no ask

## Retro

- Slowed us: The page_js slice asserts needed two tries (anchor and length); nothing else slowed the card.
- Fix waves: 0
- Open findings at ship: none (review and final review: pass, no findings; web asks also when RUNNING with nothing in flight and the Lead idle, which the header shows as idle and no one would pick the card, so that is correct)

## Release

Adding a card to an idle board now asks whether to start it: a popup on the web board after Add, and a question in Claude Code after /kanban backlog add.
