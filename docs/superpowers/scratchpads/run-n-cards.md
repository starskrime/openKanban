# Scratchpad: Run only N cards

## Card
user (asked 2026-11-30): "I want ro have option to resume only N number ticket . I can have start button ticket which will run only that ticket or i can have commnds /kanban resume 2 which means run 2 tickets only". Size: small (no spec/plan doc).

## Prompt
Let the user limit how many cards a kanban run takes: add a per-card Start button on the web board that runs only that one card, and add a `/kanban resume <N>` command that runs N cards and then stops, instead of running until the backlog is empty or on HOLD; keep the existing `/kanban start`, `resume` and whole-board Start button behavior unchanged, and check that Start on a card runs only that card, and that `/kanban resume 2` runs exactly 2 cards and then stops.

## Branch
feat/run-n-cards

## Worktree
/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/run-n-cards

## Head
none

## Step
8 Ship

## Steps
none

## Plan
Design (my calls, from the code):
- Run budget lives in the Board line: `running (YYYY-MM-DD) — cards left: N`. State word stays `running`, so every reader of state is unchanged; paused_cards regexes do not match it.
- `board.py resume --cards N` (N>=1): resumes as plain resume does (same gaps check), also on a running board; then left = N - cards in flight; left>0 -> `running (today) — cards left: left`; else pausing after the in-flight cards.
- `_pick` (flow.py ~160): each card it moves into Doing takes one off; at 0 it writes pausing after the in-flight cards, so the loop stops and the existing stale-pausing path pauses the board after they ship.
- Web: POST /api/start with {slug} = per-card Start: card in Backlog, not HOLD, not waiting on After/blocked pad (refuse with a message); same in-flight refusal as whole Start; resume if paused; move it to Backlog top (move_card backlog-top); budget 1; event `start (the user pressed Start on "<title>": run only that card; run /kanban start)`; add_start. board.js: "Start" button on each non-HOLD Backlog tile when no card blocks a start.
- SKILL.md: route `resume <N>` (a whole number) -> `board.py resume --cards <N>`, then step 2; argument-hint; base.py usage line.
- No mod (hooks/register.tsx) change: its Start prompt runs /kanban start and pick enforces the budget.
Steps:
1. Lead: isolate (feat/run-n-cards).
2. 1 implementer (sonnet, TDD): flow.py, cli.py, base.py, web.py, board.js, SKILL.md + tests in board/web/parallel groups.
3. 1 review (sonnet `review`): risk triggers (backlog.md state writes, web board, hook concurrency).
4. Lead: rebase, QA with `selftest board web parallel locks`, ship.

## Done
- [x] Size + Accept + plan (card lead)
- [x] Isolate
- [x] Build: budget in board.py + resume --cards + pick (implementer) — e4a2ffa
- [x] Build: per-card Start (web.py, board.js) + SKILL.md route (implementer) — e4a2ffa
- [x] Review (one, risk trigger) — fix 57e1e1b
- [x] QA: targeted selftest groups — 03c6eaa (board, web, parallel, locks passed)
- [ ] Ship

## In flight
none

## Next action
Ship: board.py ship run-n-cards, push, Shipped line, cleanup, notify.

## Decisions
- my call: drift check done by the lead (prompt vs verbatim): the prompt adds the "keep existing start/resume/whole Start unchanged" constraint and the checks only; nothing dropped — why: a one-line comparison, no agent needed.
- my call (run lead): user typed this in chat, not via /kanban backlog add; carded verbatim and started since the board was idle and the user asked for the feature.
- my call: Size small — a few files, design settled in ## Plan, no spec doc — why: one mechanism (budget on the Board line) used by two entry points.
- my call: cards already in flight count toward N — why: "run 2 tickets only" means 2 cards run, resumed ones included.
- my call: budget kept in the Board line, not prompt text — why: pick and gate enforce it, and the Board line is already board.py's one switch.
- my call: per-card Start refuses HOLD cards (release first) and cards waiting on After — why: pick would skip them and run a different card.

## Open findings
- review #3 (accepted, my call): a card Start on a board with a `resume --cards 5` budget resets it to 1 — why: the user pressed run-only-this-card.
- review #1 fixed (57e1e1b): card Start refuses a card whose scratchpad says blocked. review #2 fixed: card moved to top only after resume succeeds.
- implementer: board.js Start button test is a source-text check only (no browser run).
- implementer: a slug-started card whose scratchpad says blocked is still skipped by pick (as any card).

## Tests
QA on 03c6eaa: selftest board, web, parallel, locks all "selftest passed".
implementer on e4a2ffa: selftest board, web, parallel each "selftest passed (<group>)". New test: selftest_parallel_run_n (tests/test_parallel.py).

## External state
none

## Notes
- Board.state reads the first word of the line (model.py:344); stop_reason/pausing_over model.py:409-424; Board.set model.py:434 (board_lock is re-entrant).
- resume/_resume flow.py:113-145; _pick flow.py:160-218; /api/start web.py:219-242; Backlog tile actions board.js:450-468; header actions board.js:274-288.
- Mod Start prompt hooks/register.tsx:113 (unchanged).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest board; selftest web; selftest parallel; selftest locks (on 03c6eaa)` -> board.py: selftest passed (locks) (on 03c6eaa)
- Diff: 9 files changed, 206 insertions(+), 21 deletions(-)
- Commits: 03c6eaa Card Start: refuse a card whose scratchpad says blocked; move it only once the board runs; cc4b7ee Run only N cards: resume --cards N, per-card Start on the web board
- Open findings: - review #3 (accepted, my call): a card Start on a board with a `resume --cards 5` budget resets it to 1 — why: the user pressed run-only-this-card. - review #1 fixed (57e1e1b): card Start refuses a card whose scratchpad says blocked. review #2 fixed: card moved to top only after resume succeeds. - implementer: board.js Start button test is a source-text check only (no browser run). - implementer: a slug-started card whose scratchpad says blocked is still skipped by pick (as any card).
- [x] resume --cards 2 starts exactly 2 cards, then pauses and pick refuses — selftest_parallel_run_n (tests/test_parallel.py): resume --cards 2, two picks, ship both, third pick refuses and Board is paused; in-flight cards count
- [x] a card's Start moves it to the top, runs only that card, then pauses — selftest_parallel_run_n: /api/start {slug} on running, paused and pausing boards moves it first and sets cards left: 1; refuses unknown, HOLD, After and blocked-scratchpad cards
- [x] plain resume, start and whole-board Start unchanged — selftest board/web/parallel/locks pass unchanged; /api/start without slug leaves no budget and the order as is

## Retro

- Slowed us: The review found the card Start could run a different card (a blocked-scratchpad card is skipped by pick); one fix round.
- Fix waves: 0
- Open findings at ship: - review #3 (accepted, my call): a card Start on a board with a `resume --cards 5` budget resets it to 1 — why: the user pressed run-only-this-card. - review #1 fixed (57e1e1b): card Start refuses a card whose scratchpad says blocked. review #2 fixed: card moved to top only after resume succeeds. - implementer: board.js Start button test is a source-text check only (no browser run). - implementer: a slug-started card whose scratchpad says blocked is still skipped by pick (as any card).
Lesson candidate: A per-card action that relies on pick must refuse every card pick would skip (HOLD, After, blocked scratchpad).

## Release
- `/kanban resume <N>` (`board.py resume --cards N`) runs N cards, the ones in flight included, then the board pauses; the budget is kept on the Board line (`running (date) — cards left: N`) and pick takes one off per card it starts.
- A Start button on each Backlog card of the web board runs only that card: it moves to the top, the board runs one card, then pauses. Cards on HOLD, waiting on an `After:` card or blocked are refused with a reason.
- `/kanban start`, plain `resume` and the whole-board Start are unchanged.

## Ledger
none
