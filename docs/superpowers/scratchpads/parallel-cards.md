# Scratchpad: also i want to have ability to setup

## Card
user: "also i want to have ability to setup count of parallel running tickets and we need to have all that ecosystem to make sure it is really isolated and doe snot afecting each other" (asked 2026-11-28). Size: project. Spec: docs/superpowers/specs/2026-11-29-parallel-cards-design.md . Plan: docs/superpowers/plans/2026-11-29-parallel-cards.md (11 tasks).

## Prompt
Add a setting for how many cards run in parallel (default 1). Doing holds up to N cards, each worked by its own subagents in its own worktree and branch, and the lead dispatches them; the setting lives in kanban.json and on the setup/configuration page. Isolation: shared files on main (backlog.md, CHANGELOG.md, plugin.json) change only under the board lock or at ship; per-card worktree, branch, ports (already ephemeral), caches and env; per-card scratchpads; board.py writes serialized under its lock; merges and releases one at a time, each branch rebased on the latest main and retested before merge; version numbers claimed at ship, not at pick; one card's failure or pause leaves the others intact; pause and pause now stop all. Done when, with N=2, two cards build at once in separate worktrees and both ship cleanly in order with no cross-card file or version clash, and N=1 behaves as today. Likely project size (spec and plan).

## Branch
feat/parallel-cards

## Worktree
.claude/worktrees/parallel-cards

## Head
none

## Step
6 Build, task 1 of 11

## Steps

- 1 brainstorming — 2026-11-29T13:00:10 — spec docs/superpowers/specs/2026-11-29-parallel-cards-design.md committed 092ab01 (questions opted out, calls marked)
- 2 builder-check — 2026-11-29T13:01:01 — 6 questions settled as my calls: ship holds board lock (others wait), lock order ship->board->step, kind from Kind:/branch prefix, card:<slug> prefix for dispatch, rebase conflict -> abort + back to Doing, hand edits out of scope; none theirs
- 3 writing-plans — 2026-11-29T13:02:49 — plan docs/superpowers/plans/2026-11-29-parallel-cards.md committed 1d2d338: 11 tasks, review batches [2,3] [4,5]; drift check vs verbatim words: parallel count setting + isolation, nothing extra beyond spec calls

## Done
none

## In flight
none

## Next action
SDD: pre-flight scan, then task 1.

## Decisions
- my call: Size project — ~10-14 tasks; every WIP-1 path (research file below).
- drift fix (verbatim wins): the prompt's "no shared files outside a card's worktree" is impossible (backlog.md, CHANGELOG.md, plugin.json live on main by design); corrected to "change only under the board lock or at ship". Nothing the user asked was dropped.
- my call: setting `parallel` (int, default 1, max 4) in kanban.json, check_setup and the setup/Configuration page; N=1 behaves exactly as today (all existing selftests stay green unchanged except wording).
- my call: one board lock (flock on a file in the git common dir) around every backlog.md read-modify-commit; git_retry waits longer on index.lock.
- my call: review batches per the plan: [2,3], [4,5]; every other task alone (batch rule: same files or module, each <100 lines).
- my call: per-card lead claims (`kanban-lead.d/<slug>`); the hook and gate identify the card from the worktree cwd (`.claude/worktrees/<slug>`) or a `card:<slug>` description prefix; `gate` takes an optional slug.
- my call: `pick` fills up to N in-flight cards; the S2 two-in-flight refusal applies only when count > N.
- my call: ship is serialized by a ship lock held across rebase, tests rerun, merge and release; the version is computed at ship inside the lock (next minor/patch from the latest tag) and the CHANGELOG section is written there; release.sh unchanged.
- my call: pause waits for all in-flight cards; pause now stops all; one card's failure or Blocked leaves the others running.
- my call: status, pane_data (keeps `doing` = first, adds `cards` list), web board tiles per column, band list all in-flight cards.

## Open findings
none

## Tests
none

## External state
none

## Notes
- Research: /private/tmp/claude-501/-Users-bakirtalibov-Desktop-claude-kanban/106d23df-dcad-48fd-847d-b84002bcb590/scratchpad/parallel-research.md (WIP-1 points with file:line, isolation risks). Key: doing :402-413, move S2 :1038, gate :2429, status :550, pick :600-620, lead lock :903-938/:990/:2505, hook :964-1000, pause last_card :377/:419, pane_data :726-752, web start :3525, no board write lock (save at :214), git_retry 5x0.2s.
- Related shipped: v0.26.0 qa-review-columns (Board.inflight()/inflight_all(), move, WIP 1 across Doing/RfR/QA; S2 refuses a second in-flight card), v0.28.0 config-button (Configuration page, /api/config).

## Release
none

## Ledger
none
