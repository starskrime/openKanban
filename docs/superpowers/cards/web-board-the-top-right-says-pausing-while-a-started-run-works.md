# Scratchpad: Web board: the top right says Pausing while a started run works

## Card line

- **Web board: the top right says Pausing while a started run works** (asked 2026-12-05) — user: "i see some problms on web ui. also i see on top right pausing but i did ask start and he did run agents to develop". Size: small. Phase: build. Branch: `fix/web-board-the-top-right-says-pausing-while-a-started-run-works`. Scratchpad: `docs/superpowers/scratchpads/web-board-the-top-right-says-pausing-while-a-started-run-works.md`.
  Accept: a run started with a card budget (web Start, /kanban start) keeps Board: running while its last card works, so the header reads Running; only `pause` writes pausing; once the budget's cards are done pick stops with Paused: and the board reads paused.
  Prompt: On the web board, the top-right status said Pausing even though the user started the board and agents were developing cards; find why and make the status match the real board state; done when a started run shows Running in the top right while it works, and Pausing only after the user asks to pause.

## Card

user: "i see some problms on web ui. also i see on top right pausing but i did ask start and he did run agents to develop" Asked 2026-12-05. Size: small. Spec and plan: none yet.

## Prompt

On the web board, the top-right status said Pausing even though the user started the board and agents were developing cards; find why and make the status match the real board state; done when a started run shows Running in the top right while it works, and Pausing only after the user asks to pause.

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [ ] tests
- [ ] ship

## Decisions

- Root cause (my call, git-verified): every budgeted run (web per-card Start c86feb6, /kanban start 261062e) writes `running — cards left: 1`; flow._pick then writes `pausing after "<card>"` the moment it starts the last budgeted card (7a101f1, 40bc09a), so the header reads Pausing all the while that card works.
- Fix: a spent budget is `running (date) — cards left: 0`; pick loop stops at 0; pick with 0 left and nothing in Doing sets paused and prints "Paused:"; _budget with N <= in flight writes cards left: 0; stop_reason treats spent-and-empty as stop; resume lifts a spent budget. Web JS unchanged.
- my call: the build changed flow._budget/_resume/_pick, model.stop_reason and selftest_parallel_run_n; kept _pausing for pause only — why: it is the only writer pause needs.
- Drift (researcher): Prompt adds nothing beyond the words; drops the vague "some problms on web ui" (no detail given), out of scope. Size small: flow.py, model.py, test_parallel.py.

## Open findings

- F1 FIXED c021807 (test in selftest_parallel_run_n): web.py:244 whole-board Start on a spent-and-empty board (`running — cards left: 0`, nothing in flight) skips resume; the JS shows Start there (state running), so the Lead's pick pauses at once and Start does nothing. Fix: resume when `board.cards_left == 0` too; test in selftest_parallel_run_n.
- F2 (reviewer, minor, no fix): between the last card's ship and the next pick a spent board reads Running (was Pausing); the Lead picks right after ship, which pauses it.
- F3 (final-reviewer, minor, no fix): model.py:449 stop_reason spent-and-empty branch is unreachable from its only caller (flow._pick returns first); deletable, harmless.
- Final review: pass; all 3 Accept items have asserts in selftest_parallel_run_n; parallel, board, web green.

## Tests

python3 skills/kanban/board.py selftest parallel && python3 skills/kanban/board.py selftest board && python3 skills/kanban/board.py selftest web -> all three "selftest passed".

## External state

none

## Notes

- Cause noted by card v0.50.1 (unverified): flow._pause sets pausing when a card is in Doing; after that card ships the Lead stops and the board stays pausing until pause completes, so the header reads Pausing.
- Observed by the Lead today: after v0.50.0 shipped the Board: line still read PAUSING after the card; the user then ran /kanban start (board.py resume) and agents worked. Check whether a web Start or /kanban start on a pausing board leaves pausing in place, and whether the header reads a stale state.
- v0.50.1 added data.working (/api/board) and the header Pause menu; v0.50.2 made Backlog Start always show.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest parallel && python3 skills/kanban/board.py selftest board && python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on c021807)
- Diff: 4 files changed, 27 insertions(+), 17 deletions(-)
- Commits: c021807 fix: web Start resumes a spent run budget; 75daee2 fix: a started run reads running while its last card works; only pause writes pausing
- Open findings: - F1 FIXED c021807 (test in selftest_parallel_run_n): web.py:244 whole-board Start on a spent-and-empty board (`running — cards left: 0`, nothing in flight) skips resume; the JS shows Start there (state running), so the Lead's pick pauses at once and Start does nothing. Fix: resume when `board.cards_left == 0` too; test in selftest_parallel_run_n. - F2 (reviewer, minor, no fix): between the last card's ship and the next pick a spent board reads Running (was Pausing); the Lead picks right after ship, which pauses it. - F3 (final-reviewer, minor, no fix): model.py:449 stop_reason spent-and-empty branch is unreachable from its only caller (flow._pick returns first); deletable, harmless. - Final review: pass; all 3 Accept items have asserts in selftest_parallel_run_n; parallel, board, web green.
- [x] a budgeted run keeps Board: running while its last card works — selftest_parallel_run_n asserts state running, cards left 0 after pick B
- [x] only pause writes pausing — selftest_parallel_run_n pause -> pausing
- [x] spent budget then pick prints Paused: and board reads paused — selftest_parallel_run_n after ship B

## Retro

- Slowed us: Root cause was _pick writing pausing on the last budgeted card; a spent budget is now running with cards left 0, and the reviewer caught web Start not resuming it (one fix round).
- Fix waves: 0
- Open findings at ship: - F1 FIXED c021807 (test in selftest_parallel_run_n): web.py:244 whole-board Start on a spent-and-empty board (`running — cards left: 0`, nothing in flight) skips resume; the JS shows Start there (state running), so the Lead's pick pauses at once and Start does nothing. Fix: resume when `board.cards_left == 0` too; test in selftest_parallel_run_n. - F2 (reviewer, minor, no fix): between the last card's ship and the next pick a spent board reads Running (was Pausing); the Lead picks right after ship, which pauses it. - F3 (final-reviewer, minor, no fix): model.py:449 stop_reason spent-and-empty branch is unreachable from its only caller (flow._pick returns first); deletable, harmless. - Final review: pass; all 3 Accept items have asserts in selftest_parallel_run_n; parallel, board, web green.

## Release

fix: a started run reads Running in the top right while its last card works; only pause writes Pausing; web Start resumes a spent run budget.
