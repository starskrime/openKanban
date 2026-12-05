# Scratchpad: Scrum loop: Product Goal, run goal, run review, run retro

## Card
user (asked 2026-12-05): "add the scrum follow-up card and run it" (the follow-up proposed after the Scrum research: Goal line, run goal, run review, run retro, work item age/SLE). Size: project. Spec: none yet. Plan: none.

## Prompt
Close the Scrum gaps from the 2026-12-05 research (user = Product Owner and accountable Scrum Master; a run = the sprint): (1) a user-written Goal: line under Board: in backlog.md, which the drift check and card lead judge cards against; (2) a run goal: /kanban resume N with an optional goal, written to the board for the run; (3) at the end of a run, a short run review for the user: shipped vs the goal, what did not ship and why, a proposed backlog reorder that changes nothing without the user; (4) a run retro that adds up the run's card retros (fix rounds, blocked time, repeated lessons) into at most 2 improvements offered as cards or lesson candidates; (5) work item age and a service level expectation line (85th percentile cycle time) in board.py metrics, with an age alert for a card in flight past it. Skip Daily Scrum, story points, velocity, burndown and calendar timeboxes. Keep the one security rule and the role skills short; logic in board.py, not prose.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size (project)

## Steps
none

## Done
- [ ] spec
- [ ] plan
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Write the spec from the Prompt, then the plan.

## Decisions
- user chose (2026-12-05 research reply) Scrumban: a run is the sprint; user is Product Owner and accountable Scrum Master; skip Daily Scrum, points, velocity, burndown, calendar timeboxes.

## Open findings
none

## Tests
none

## External state
none

## Notes
- Current metrics (board.py metrics): cycle time median 13 min, p85 28 min; fix rounds 28 of 59.
- Existing: card retros + lessons (kanban/retro.py, lessons.py), metrics (kanban/metrics.py flow_metrics), resume --cards N (kanban/flow.py).
- SKILL.md word cap 2,000; keep logic in board.py.

## Release
none
