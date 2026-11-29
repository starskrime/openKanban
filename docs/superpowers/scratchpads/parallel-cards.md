# Scratchpad: also i want to have ability to setup

## Card
user: "also i want to have ability to setup count of parallel running tickets and we need to have all that ecosystem to make sure it is really isolated and doe snot afecting each other" (asked 2026-11-28). Size: ?. Spec: none yet. Plan: none yet.

## Prompt
Add a setting for how many cards run in parallel (default 1). Doing holds up to N cards, each worked by its own subagents in its own worktree and branch, and the lead dispatches them; the setting lives in kanban.json and on the setup/configuration page. Isolation: no shared files outside a card's worktree; per-card ports, servers, caches and env; per-card scratchpads; board.py writes serialized under its lock; merges and releases one at a time, each branch rebased on the latest main and retested before merge; version numbers claimed at ship, not at pick; one card's failure or pause leaves the others intact; pause and pause now stop all. Done when, with N=2, two cards build at once in separate worktrees and both ship cleanly in order with no cross-card file or version clash, and N=1 behaves as today. Likely project size (spec and plan).

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
none

## In flight
research (sonnet): every WIP-1 assumption (in-flight accessor, pick, gate, lead lock, hooks, pane/web/band, approval, archive, release.sh, versions), isolation risks, drift check, size

## Next action
On the research report: size (expect project) and drift check.

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- Related shipped: v0.26.0 qa-review-columns (Board.inflight()/inflight_all(), move, WIP 1 across Doing/RfR/QA; S2 refuses a second in-flight card), v0.28.0 config-button (Configuration page, /api/config).

## Release
none

## Ledger
none
