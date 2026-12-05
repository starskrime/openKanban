# Scratchpad: Web board: the top right says Pausing while a started run works

## Card
user: "i see some problms on web ui. also i see on top right pausing but i did ask start and he did run agents to develop" Asked 2026-12-05. Size: small. Spec and plan: none yet.

## Prompt
On the web board, the top-right status said Pausing even though the user started the board and agents were developing cards; find why and make the status match the real board state; done when a started run shows Running in the top right while it works, and Pausing only after the user asks to pause.

## Branch
`fix/web-board-the-top-right-says-pausing-while-a-started-run-works`

## Worktree
.claude/worktrees/web-board-the-top-right-says-pausing-while-a-started-run-works

## Head
52790b8

## Step
6 Build done

## Steps
none

## Done
- [x] size
- [x] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Review: move review, reviewer then final-reviewer from git diff main...

## Decisions
- Root cause (my call, git-verified): every budgeted run (web per-card Start c86feb6, /kanban start 261062e) writes `running — cards left: 1`; flow._pick then writes `pausing after "<card>"` the moment it starts the last budgeted card (7a101f1, 40bc09a), so the header reads Pausing all the while that card works.
- Fix: a spent budget is `running (date) — cards left: 0`; pick loop stops at 0; pick with 0 left and nothing in Doing sets paused and prints "Paused:"; _budget with N <= in flight writes cards left: 0; stop_reason treats spent-and-empty as stop; resume lifts a spent budget. Web JS unchanged.
- my call: the build changed flow._budget/_resume/_pick, model.stop_reason and selftest_parallel_run_n; kept _pausing for pause only — why: it is the only writer pause needs.
- Drift (researcher): Prompt adds nothing beyond the words; drops the vague "some problms on web ui" (no detail given), out of scope. Size small: flow.py, model.py, test_parallel.py.

## Open findings
none

## Tests
python3 skills/kanban/board.py selftest parallel && python3 skills/kanban/board.py selftest board && python3 skills/kanban/board.py selftest web -> all three "selftest passed".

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
