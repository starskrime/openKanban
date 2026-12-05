# Scratchpad: Detect stuck card agents: heartbeat, board.py watch, Lead nudges and restarts

## Card line

- **Detect stuck card agents: heartbeat, board.py watch, Lead nudges and restarts** (asked 2026-12-05) — user: "we need to have some solution to check subagents statuses for stucking". Size: project. Phase: build. Branch: `feat/detect-stuck-card-agents-heartbeat-board-py-watch-lead-nudges-and-restarts`. Spec: `docs/superpowers/specs/2026-12-05-detect-stuck-card-agents-design.md`. Plan: `docs/superpowers/plans/2026-12-05-detect-stuck-card-agents.md`. Scratchpad: `docs/superpowers/scratchpads/detect-stuck-card-agents-heartbeat-board-py-watch-lead-nudges-and-restarts.md`.
  Prompt: Add a stuck check for card agents: the existing PreToolUse hook (board.py hook) records per in-flight card (found by its worktree cwd) the time and a hash of each tool call in the git common dir; a new board.py watch prints per in-flight card its Phase, minutes since the last tool call, last commit and scratchpad change, and one verdict ok / idle (no tool call for 10 min, not while a command still runs) / looping (same command or same failing test 3 times in a row) / over SLE; the Lead runs board.py watch every few minutes while it waits on card agents: first stuck verdict sends the agent a nudge, second stops it and dispatches a fresh card agent from the scratchpad, third sends the card to Blocked as Waits on you: stuck in <phase>; the web board shows last activity per in-flight card and a stuck badge; the thresholds are kanban.json settings with these defaults; done when tests show each verdict, the Lead rule is in SKILL.md and reference.md, and the web board shows the badge.
  Accept: selftest group watch shows each verdict: ok, idle, looping, over SLE; SKILL.md and reference.md carry the Lead watch rule: nudge, then restart, then Blocked; the web board shows last activity and a stuck badge per in-flight card.

## Card

user: "we need to have some solution to check subagents statuses for stucking" Asked 2026-12-05. Size: project. Spec: docs/superpowers/specs/2026-12-05-detect-stuck-card-agents-design.md. Plan: docs/superpowers/plans/2026-12-05-detect-stuck-card-agents.md.

## Prompt

Add a stuck check for card agents: the existing PreToolUse hook (board.py hook) records per in-flight card (found by its worktree cwd) the time and a hash of each tool call in the git common dir; a new board.py watch prints per in-flight card its Phase, minutes since the last tool call, last commit and scratchpad change, and one verdict ok / idle (no tool call for 10 min, not while a command still runs) / looping (same command or same failing test 3 times in a row) / over SLE; the Lead runs board.py watch every few minutes while it waits on card agents: first stuck verdict sends the agent a nudge, second stops it and dispatches a fresh card agent from the scratchpad, third sends the card to Blocked as Waits on you: stuck in <phase>; the web board shows last activity per in-flight card and a stuck badge; the thresholds are kanban.json settings with these defaults; done when tests show each verdict, the Lead rule is in SKILL.md and reference.md, and the web board shows the badge.

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my calls are in the spec: attribution by cwd/command path/card: prefix; running = within timeout; looping = same command hash x loop_count; only hooked tools count.

## Open findings

none (review: 1 low, fixed in 594a28d; final review: pass, no findings)

## Tests

selftest watch, web, parallel, git passed (002b8a9); node --check board.js passed.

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

## Evidence

- Tests: `selftest watch web parallel git` -> board.py: selftest passed (watch, web, parallel, git) (on 594a28d)
- Diff: 13 files changed, 258 insertions(+), 3 deletions(-)
- Commits: 594a28d fix(watch): name the background-command limit; 9db3bb6 docs(kanban): Lead stuck-watch rule and reference line; 3e08d2b feat(web): last activity and stuck badge per in-flight card; 0c612bb feat(watch): heartbeat in the hook, board.py watch verdicts, pane data
- Open findings: none (review: 1 low, fixed in 594a28d; final review: pass, no findings)
- Note: branch not rebased on main
- [x] selftest group watch shows each verdict: ok, idle, looping, over SLE — tests/test_watch.py asserts ok, idle, looping and over SLE verdicts; selftest watch passed
- [x] SKILL.md and reference.md carry the Lead watch rule: nudge, then restart, then Blocked — SKILL.md Lead rule 12 and reference.md § Card lead stuck-watch line; selftest git passed
- [x] the web board shows last activity and a stuck badge per in-flight card — pane_data last_activity/stuck (test_watch, test_board_basics) and board.js renderInflight badge; selftest web passed

## Retro

- Slowed us: The injected 'board is pausing' context read like a pause, so the card saved and stopped once before the Lead corrected it.
- Fix waves: 0
- Open findings at ship: none (review: 1 low, fixed in 594a28d; final review: pass, no findings)
Lesson candidate: The pausing context should tell a card agent to finish its card and start no new one.

## Release

- Stuck watch for card agents: the hook records each in-flight card's last tool call, `board.py watch` gives each card ok, idle, looping or over SLE (thresholds in kanban.json `watch`), the Lead nudges, restarts, then blocks a stuck card, and the web board shows last activity and a stuck badge.
