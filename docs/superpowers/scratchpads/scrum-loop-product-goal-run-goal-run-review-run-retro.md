# Scratchpad: Scrum loop: Product Goal, run goal, run review, run retro

## Card
user (asked 2026-12-05): "add the scrum follow-up card and run it" (the follow-up proposed after the Scrum research: Goal line, run goal, run review, run retro, work item age/SLE). Size: project. Spec: `docs/superpowers/specs/2026-12-05-scrum-loop-design.md`. Plan: `docs/superpowers/plans/2026-12-05-scrum-loop.md`.

## Prompt
Close the Scrum gaps from the 2026-12-05 research (user = Product Owner and accountable Scrum Master; a run = the sprint): (1) a user-written Goal: line under Board: in backlog.md, which the drift check and card lead judge cards against; (2) a run goal: /kanban resume N with an optional goal, written to the board for the run; (3) at the end of a run, a short run review for the user: shipped vs the goal, what did not ship and why, a proposed backlog reorder that changes nothing without the user; (4) a run retro that adds up the run's card retros (fix rounds, blocked time, repeated lessons) into at most 2 improvements offered as cards or lesson candidates; (5) work item age and a service level expectation line (85th percentile cycle time) in board.py metrics, with an age alert for a card in flight past it. Skip Daily Scrum, story points, velocity, burndown and calendar timeboxes. Keep the one security rule and the role skills short; logic in board.py, not prose.

## Branch
feat/scrum-loop-product-goal-run-goal-run-review-run-retro

## Worktree
.claude/worktrees/scrum-loop-product-goal-run-goal-run-review-run-retro

## Head
none

## Step
7 QA

## Steps
none

## Done
- [x] spec — written
- [x] plan — written
- [x] Task 1 Failing tests — 18fe3c7
- [x] Task 2 Goal and run goal — 06ad8f0
- [x] Task 3 Metrics SLE and age — e32ee00
- [x] Task 4 Run review and run retro — 6d1a39b
- [x] review fix round — R1 (web Start keeps the Run goal)
- [x] Task 5 Prose — 1451a1e
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
QA: rebase, targeted groups, evidence, retro, ship.

## Decisions
- user chose (2026-12-05 research reply) Scrumban: a run is the sprint; user is Product Owner and accountable Scrum Master; skip Daily Scrum, points, velocity, burndown, calendar timeboxes.
- my call: Size project, Accept line as written on the card — why: five features across metrics, flow, CLI and prose.
- my call: the design's other calls are in the spec's ## My calls.
- my call: new selftest group `scrum` (tests/test_scrum.py) — why: one fast group covers all five items.
- drift check (researcher): Prompt matches the proposed follow-up; spec covers items 1-5 and the skips; nothing added beyond them.

## Open findings
- R1 fixed in the review fix round (web per-card Start keeps the Run goal; test added). Was: R1 (reviewer, medium) skills/kanban/kanban/flow.py:159: `if cards: board.set_run_goal(goal)` also runs for the web board's per-card Start (web.py:240 `resume(..., cards=len(held) + 1)`), so clicking Start on one card erases the user's Run goal mid-run. Fix: clear only when the CLI asks (`--cards N` without `--goal` passes ""); None leaves the line alone.
- Final review: pass; items 1-5 of the Prompt covered, skips respected, security rule and role rule counts unchanged, no guard removed.
- R2 (reviewer, low, my call: keep) run-review lists every Blocked card, also ones blocked before the run: the "why" is still what the user needs.

## Tests
- `python3 skills/kanban/board.py selftest scrum gates parallel groups board archive git` -> board.py: selftest passed (archive board gates git groups parallel scrum)

## External state
none

## Notes
- Current metrics (board.py metrics): cycle time median 13 min, p85 28 min; fix rounds 28 of 59.
- Existing: card retros + lessons (kanban/retro.py, lessons.py), metrics (kanban/metrics.py flow_metrics), resume --cards N (kanban/flow.py).
- SKILL.md word cap 2,000; keep logic in board.py.

## Release
none
