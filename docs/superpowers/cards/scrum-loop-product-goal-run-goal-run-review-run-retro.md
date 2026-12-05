# Scratchpad: Scrum loop: Product Goal, run goal, run review, run retro

## Card line

- **Scrum loop: Product Goal, run goal, run review, run retro** (asked 2026-12-05) — user: "add the scrum follow-up card and run it". Size: project. Phase: build. Branch: feat/scrum-loop-product-goal-run-goal-run-review-run-retro. Spec: `docs/superpowers/specs/2026-12-05-scrum-loop-design.md`. Plan: `docs/superpowers/plans/2026-12-05-scrum-loop.md`. Scratchpad: `docs/superpowers/scratchpads/scrum-loop-product-goal-run-goal-run-review-run-retro.md`.
  Accept: board.py metrics prints an SLE line and alerts on an in-flight card older than it; resume --cards N --goal writes a Run goal line and status/brief show the Goal line; board.py run-review and run-retro print the run review and at most 2 retro proposals without changing any file.
  Prompt: Close the Scrum gaps from the 2026-12-05 research (user = Product Owner and accountable Scrum Master; a run = the sprint): (1) a user-written Goal: line under Board: in backlog.md, which the drift check and card lead judge cards against; (2) a run goal: /kanban resume N with an optional goal, written to the board for the run; (3) at the end of a run, a short run review for the user: shipped vs the goal, what did not ship and why, a proposed backlog reorder that changes nothing without the user; (4) a run retro that adds up the run's card retros (fix rounds, blocked time, repeated lessons) into at most 2 improvements offered as cards or lesson candidates; (5) work item age and a service level expectation line (85th percentile cycle time) in board.py metrics, with an age alert for a card in flight past it. Skip Daily Scrum, story points, velocity, burndown and calendar timeboxes. Keep the one security rule and the role skills short; logic in board.py, not prose.

## Card

user (asked 2026-12-05): "add the scrum follow-up card and run it" (the follow-up proposed after the Scrum research: Goal line, run goal, run review, run retro, work item age/SLE). Size: project. Spec: `docs/superpowers/specs/2026-12-05-scrum-loop-design.md`. Plan: `docs/superpowers/plans/2026-12-05-scrum-loop.md`.

## Prompt

Close the Scrum gaps from the 2026-12-05 research (user = Product Owner and accountable Scrum Master; a run = the sprint): (1) a user-written Goal: line under Board: in backlog.md, which the drift check and card lead judge cards against; (2) a run goal: /kanban resume N with an optional goal, written to the board for the run; (3) at the end of a run, a short run review for the user: shipped vs the goal, what did not ship and why, a proposed backlog reorder that changes nothing without the user; (4) a run retro that adds up the run's card retros (fix rounds, blocked time, repeated lessons) into at most 2 improvements offered as cards or lesson candidates; (5) work item age and a service level expectation line (85th percentile cycle time) in board.py metrics, with an age alert for a card in flight past it. Skip Daily Scrum, story points, velocity, burndown and calendar timeboxes. Keep the one security rule and the role skills short; logic in board.py, not prose.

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest scrum gates parallel groups board` -> board.py: selftest passed (board gates groups parallel scrum) (on 626f954)
- Diff: 11 files changed, 297 insertions(+), 18 deletions(-)
- Commits: 626f954 review fix: the web board's per-card Start keeps the Run goal; 8d4a789 prose: resume <N> <goal>, run review and retro at a run's end, Goal line in intake and sizing; 9c4c202 run-review and run-retro: the run's review and retro, read-only; dcc8b43 metrics: SLE line and work item age with an alert; 1467864 Goal and Run goal lines: status, brief, resume --cards N --goal; 4c70ced test: scrum selftest group (red)
- Open findings: - R1 fixed in the review fix round (web per-card Start keeps the Run goal; test added). Was: R1 (reviewer, medium) skills/kanban/kanban/flow.py:159: `if cards: board.set_run_goal(goal)` also runs for the web board's per-card Start (web.py:240 `resume(..., cards=len(held) + 1)`), so clicking Start on one card erases the user's Run goal mid-run. Fix: clear only when the CLI asks (`--cards N` without `--goal` passes ""); None leaves the line alone. - Final review: pass; items 1-5 of the Prompt covered, skips respected, security rule and role rule counts unchanged, no guard removed. - R2 (reviewer, low, my call: keep) run-review lists every Blocked card, also ones blocked before the run: the "why" is still what the user needs.
- Note: branch not rebased on main
- [x] board.py metrics prints an SLE line and alerts on an in-flight card older than it — tests/test_scrum.py asserts '85% of cards ship within 1.0 h' and 'A: 3.0 h in Doing  ALERT: past the SLE' in metrics_text, and sle/age in --json
- [x] resume --cards N --goal writes a Run goal line and status/brief show the Goal line — tests/test_scrum.py: resume --cards 2 --goal commits 'backlog.md: run goal', status shows Goal and Run goal, brief names the Goal; web per-card Start keeps it
- [x] board.py run-review and run-retro print the run review and at most 2 retro proposals without changing any file — tests/test_scrum.py: shipped-this-run, not-shipped reasons, proposed order, Improvement count == 2, backlog.md bytes and git status unchanged

## Retro

- Slowed us: One review fix round: the web board's per-card Start would have cleared the Run goal; the lessons hook matches command text, so files quoting the user-only lesson command went through Write.
- Fix waves: 1
- Open findings at ship: - R1 fixed in the review fix round (web per-card Start keeps the Run goal; test added). Was: R1 (reviewer, medium) skills/kanban/kanban/flow.py:159: `if cards: board.set_run_goal(goal)` also runs for the web board's per-card Start (web.py:240 `resume(..., cards=len(held) + 1)`), so clicking Start on one card erases the user's Run goal mid-run. Fix: clear only when the CLI asks (`--cards N` without `--goal` passes ""); None leaves the line alone. - Final review: pass; items 1-5 of the Prompt covered, skips respected, security rule and role rule counts unchanged, no guard removed. - R2 (reviewer, low, my call: keep) run-review lists every Blocked card, also ones blocked before the run: the "why" is still what the user needs.

## Release

- Product Goal: write a `Goal:` line under `Board:` in backlog.md; `board.py status` shows it, card briefs judge each card against it and the intake drift check reads it.
- Run goal: `/kanban resume <N> <goal>` (`board.py resume --cards N --goal "<text>"`) writes a `Run goal:` line for the run; `--cards N` without a goal clears it.
- `board.py run-review`: the run's review (Goal and Run goal, shipped this run, not shipped and why, age alerts, a proposed Backlog order); `board.py run-retro`: the run's fix waves, blocked waits and repeated lesson candidates with at most 2 improvements. Both change nothing; the Lead prints them when a run ends.
- `board.py metrics`: a service level expectation line (p85 cycle time) and each in-flight card's age, with `ALERT: past the SLE`.
