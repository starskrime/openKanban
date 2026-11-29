# Scratchpad: agents not updating the ticket accordingly, i want

## Card
user: "agents not updating the ticket accordingly, i want ticket to be updated realtime and to always see latest progress on what is done and what is still pending ticket" (asked 2026-11-29). Size: small.

## Branch
feat/live-progress

## Worktree
.claude/worktrees/live-progress

## Head
none

## Step
6 Build

## Steps
none

## Done
- [ ] SKILL.md + flows: the lead keeps Done as a live checklist on disk after every subagent report (project: the plan tasks as the checklist from the start of Build)
- [ ] Web card window: refreshes while open; Done shows checkboxes and "x of y done"
- [ ] Selftests
- [ ] One review (review role)
- [ ] Lead runs the tests, ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: one review, then the lead runs the tests.

## Decisions
- my call: Size small — the board already reads the scratchpad from disk (pane_data board.py:758, card story ~:2140) and the page polls every 10 s (board.js:136); the gaps are the lead's habit and the open card window not refreshing / no checklist view.
- my call: no per-task sub-tickets (a separate card covers that); the checklist lives in the scratchpad's Done.
- my call: the lead writes the checklist on disk without a commit (checkpoint commits stay, v0.27.0); the board shows the file as it is on disk.

## Open findings
none

## Tests
none

## External state
none

## Notes
- board.js mdSection(:1036) renders Done via markdown(); stepsBlock(:1038) unrelated (steps off by default since v0.28.1).

## Release
none

## Ledger
none
