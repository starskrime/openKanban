# Scratchpad: Scrum loop leftovers: goals on the web board, pre-run Blocked cards

## Card
user (asked 2026-12-05): "wokr on these: Not done yet: - The web board doesn't show the goals. - run-review also lists cards that were Blocked before the run started. - run-retro has only been checked on test data and on this run's single card (1 fix round), not on a full run." Size: small. Spec: none (plan approved by the user in plan mode). Plan: none.

## Prompt
(1) Show the Product Goal and run goal on the web board: pane_data (kanban/flow.py) adds goal and run_goal; board.html/board.js show one display-only line under the header with textContent, hidden when both are empty. (2) board.py run-review: Blocked cards that entered Blocked before run_start move from Not shipped to a separate Still blocked from before this run list with their reason (use metrics_events, kanban/metrics.py). (3) run-retro was checked on a real 3-card scratch run on 2026-12-05 and its numbers matched the stories (3 shipped, 1 fix wave in 1 of 3, 0 blocked): no change needed. (4) Found in that run: 2 of 3 card agents lost a retry because board.py brief --role takes implement/review while the skills are named implementer/reviewer/final-reviewer; make brief accept the skill names too. Failing selftests first (scrum, web groups).

## Branch
feat/scrum-loop-leftovers

## Worktree
.claude/worktrees/scrum-loop-leftovers-goals-on-the-web-board-pre-run-blocked-cards

## Head
20ee39b

## Step
8 Ship

## Steps
none

## Done
- [x] run-retro checked on a real 3-card run — scratch repo, see Notes
- [x] goals on the web board — 20ee39b
- [x] run-review pre-run Blocked split — 20ee39b
- [x] brief accepts skill role names — 20ee39b
- [x] review — reviewer and final reviewer: no findings, 0 fix rounds
- [ ] tests
- [ ] ship

## In flight
none

## Next action
QA, evidence, Release, retro, ship.

## Decisions
- my call: Accept = 3 items (goals line, pre-run Blocked split, brief aliases); run-retro needs no change — why: the trial matched.
- my call: brief aliases map to the canonical role, and the three role skills name `--role <skill name>` — why: one spelling, the one agents guess.
- my call: a Blocked card with no Blocked event in git counts as this run — why: uncommitted means it happened now.
- user approved plan (2026-12-05): display-only goals line on the web board; pre-run Blocked cards go to a separate list with their reason, not dropped.

## Open findings
none (reviewer: pane_data/run_review/brief diff read with callers — renderAll redraws on any /api/board change, events missing for a title count as this run; final reviewer: all 4 Prompt items covered, nothing extra, no guard removed)

## Tests
red first then green in the worktree: board.py selftest scrum / web / archive / git -> each 'board.py: selftest passed (<group>)'

## External state
none

## Notes
- Trial 2026-12-05 (scratch repo okb3, /kanban resume 3 <goal>, $2.51, 3 card agents, 9 Skill calls, 0 nested Agent): run-retro printed 3 shipped, Fix waves 1 (in 1 of 3), Blocked waits 0 — matches the 3 archived Retro blocks exactly. run-review listed 'Old blocked card' (Blocked in the init commit, before the run) under Not shipped: gap 2 confirmed.
- Two of three card retros: 'brief role names (implement, review) differ from skill names, cost one retry'. BRIEF_ROLES at kanban/steps.py:323; cli.py:178 brief --role.
- pane_data at kanban/flow.py:366; board.goal/run_goal at kanban/model.py:354; run_review at kanban/run.py:35; metrics_events at kanban/metrics.py:90; run_start at kanban/run.py:15.

## Release
none
