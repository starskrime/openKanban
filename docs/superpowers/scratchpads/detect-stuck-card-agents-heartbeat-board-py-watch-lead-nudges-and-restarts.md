# Scratchpad: Detect stuck card agents: heartbeat, board.py watch, Lead nudges and restarts

## Card
user: "we need to have some solution to check subagents statuses for stucking" Asked 2026-12-05. Size: project. Spec: docs/superpowers/specs/2026-12-05-detect-stuck-card-agents-design.md. Plan: docs/superpowers/plans/2026-12-05-detect-stuck-card-agents.md.

## Prompt
Add a stuck check for card agents: the existing PreToolUse hook (board.py hook) records per in-flight card (found by its worktree cwd) the time and a hash of each tool call in the git common dir; a new board.py watch prints per in-flight card its Phase, minutes since the last tool call, last commit and scratchpad change, and one verdict ok / idle (no tool call for 10 min, not while a command still runs) / looping (same command or same failing test 3 times in a row) / over SLE; the Lead runs board.py watch every few minutes while it waits on card agents: first stuck verdict sends the agent a nudge, second stops it and dispatches a fresh card agent from the scratchpad, third sends the card to Blocked as Waits on you: stuck in <phase>; the web board shows last activity per in-flight card and a stuck badge; the thresholds are kanban.json settings with these defaults; done when tests show each verdict, the Lead rule is in SKILL.md and reference.md, and the web board shows the badge.

## Branch
feat/detect-stuck-card-agents-heartbeat-board-py-watch-lead-nudges-and-restarts

## Worktree
.claude/worktrees/detect-stuck-card-agents-heartbeat-board-py-watch-lead-nudges-and-restarts

## Head
f4fc37e

## Step
5 Build

## Steps
none

## Done
- [x] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Build: selftest web, watch, parallel; commit web badge; SKILL.md Lead watch rule + reference.md § Card lead line; build-done commit; then review.

## Decisions
- my calls are in the spec: attribution by cwd/command path/card: prefix; running = within timeout; looping = same command hash x loop_count; only hooked tools count.

## Open findings
none

## Tests
selftest watch passed (after f4fc37e); node --check board.js passed; web and parallel not yet run.

## External state
none

## Notes
- The user approved this design on 2026-12-05 (the Lead's proposal; the user replied add and start).
- Existing pieces: hooks/hooks.json PreToolUse matcher Agent|Task|SendMessage|Workflow|Bash runs board.py hook (skills/kanban/kanban/hooks.py); board.py metrics has the SLE and work item age with ALERT; the band mod heartbeat (hooks/register.tsx) carries busy since v0.50.1.
- Unverified: whether hook input identifies a subagent (agent_id) or only cwd; check while sizing.
- The Lead's watch loop can use the Monitor tool or ScheduleWakeup; card agents are background Agent tasks, stop with TaskStop, nudge with SendMessage.
- Separate card next: Ship gaps (Branch field, Shipped entry, archive push); not this card's scope.
- Done in build: watch.py, hook heartbeat, config watch defaults, cli watch, usage line, pane_data last_activity/stuck, test_watch.py (group watch, bad-config cases); web badge in board.js renderInflight and .badge--warn in app.css.
- Pausing taken as paused (2026-12-05): the injected context said "The Kanban board is pausing. The card in Doing is <this card>; its scratchpad ... is your memory of it", which reads like the Pause now handoff; with card-lead rule 3 ("on a pause save the card") and the brief's "stop when a gate or hook says the board is paused" I saved and stopped without running `board.py gate`, which said "Go on. The card is in Doing." Fix: the pausing text should say "finish this card; start no new one".

## Release
none

## Ledger
none
