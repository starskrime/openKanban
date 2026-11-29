# Scratchpad: also i want to have ability to setup

## Card line

- ~~**also i want to have ability to setup**~~ (asked 2026-11-28) — user: "also i want to have ability to setup count of parallel running tickets and we need to have all that ecosystem to make sure it is really isolated and doe snot afecting each other". Size: project. Phase: review. Spec: `docs/superpowers/specs/2026-11-29-parallel-cards-design.md`. Plan: `docs/superpowers/plans/2026-11-29-parallel-cards.md`. Branch: `feat/parallel-cards`. Scratchpad: `docs/superpowers/scratchpads/parallel-cards.md`.
  Prompt: Add a setting for how many cards run in parallel (default 1). Doing holds up to N cards, each worked by its own subagents in its own worktree and branch, and the lead dispatches them; the setting lives in kanban.json and on the setup/configuration page. Isolation: shared files on main (backlog.md, CHANGELOG.md, plugin.json) change only under the board lock or at ship; per-card worktree, branch, ports (already ephemeral), caches and env; per-card scratchpads; board.py writes serialized under its lock; merges and releases one at a time, each branch rebased on the latest main and retested before merge; version numbers claimed at ship, not at pick; one card's failure or pause leaves the others intact; pause and pause now stop all. Done when, with N=2, two cards build at once in separate worktrees and both ship cleanly in order with no cross-card file or version clash, and N=1 behaves as today. Likely project size (spec and plan).

## Card

user: "also i want to have ability to setup count of parallel running tickets and we need to have all that ecosystem to make sure it is really isolated and doe snot afecting each other" (asked 2026-11-28). Size: project. Spec: docs/superpowers/specs/2026-11-29-parallel-cards-design.md . Plan: docs/superpowers/plans/2026-11-29-parallel-cards.md (11 tasks).

## Prompt

Add a setting for how many cards run in parallel (default 1). Doing holds up to N cards, each worked by its own subagents in its own worktree and branch, and the lead dispatches them; the setting lives in kanban.json and on the setup/configuration page. Isolation: shared files on main (backlog.md, CHANGELOG.md, plugin.json) change only under the board lock or at ship; per-card worktree, branch, ports (already ephemeral), caches and env; per-card scratchpads; board.py writes serialized under its lock; merges and releases one at a time, each branch rebased on the latest main and retested before merge; version numbers claimed at ship, not at pick; one card's failure or pause leaves the others intact; pause and pause now stop all. Done when, with N=2, two cards build at once in separate worktrees and both ship cleanly in order with no cross-card file or version clash, and N=1 behaves as today. Likely project size (spec and plan).

## Steps

- 1 brainstorming — 2026-11-29T13:00:10 — spec docs/superpowers/specs/2026-11-29-parallel-cards-design.md committed 092ab01 (questions opted out, calls marked)
- 2 builder-check — 2026-11-29T13:01:01 — 6 questions settled as my calls: ship holds board lock (others wait), lock order ship->board->step, kind from Kind:/branch prefix, card:<slug> prefix for dispatch, rebase conflict -> abort + back to Doing, hand edits out of scope; none theirs
- 3 writing-plans — 2026-11-29T13:02:49 — plan docs/superpowers/plans/2026-11-29-parallel-cards.md committed 1d2d338: 11 tasks, review batches [2,3] [4,5]; drift check vs verbatim words: parallel count setting + isolation, nothing extra beyond spec calls
- 4 using-git-worktrees — 2026-11-29T13:02:49 — worktree .claude/worktrees/parallel-cards on feat/parallel-cards from main ee4722f

## Done

- [x] Task 1 parallel setting (1-4, default 1) — cb07fc9 + fix 67a5ea0 (error cleared on the setup page)
- [x] Task 2 board lock, no lost backlog.md updates — 31410b3 + fix d39ebe6 (ship-wait poll, stale shipping file)
- [x] Task 3 ship lock + lock order ship -> board -> step — 55f8baa
- [x] Task 4 per-card lead claims — 326dbf1 + fix 56ecc21 (claims keyed by card_slug)
- [x] Task 5 card identity in the hook, gate <slug>, briefs — cd876f6 + fix ec01dd7 (Bash cwd only identifies at N>=2; conflicting card names denied)
- [x] Task 6 pick up to N, two-in-flight refusal only above N — a62e331 + fix 4972f43 (restore on failed commit; Blocked marker narrowed)
- [x] Task 7 ship <slug>: rebase, retest, version, CHANGELOG, release, one at a time — 0522418 + fix 1a772ea (merges the tested sha, refuses a half-done release, checks archive first)
- [x] Task 8 pause / pause now / verify / resume for N cards — c085a50 (rebased), reviewed in the final review
- [x] Task 9 status and pane_data list all cards — b3ff70b (after rebase onto v0.28.1, tip before it 93e8f3d)
- [x] Task 10 web board tiles, start and band for N cards — 170f5cb (mod tests 36/36)
- [x] Task 11 docs, notify slugs, real starting-state test, flaky test fixed — a543e7b

## Decisions

- v0.28.1 (user chose "Revert v0.23.0"): the rest of this card runs the lean flow: tasks 9-11 one implementer each, one whole-branch final_review (opus, per config), lead runs the tests.
- user's choice (2026-11-29): "Pause, then fix speed" — this card steps out of Doing to Backlog #2 with Branch and Phase kept; the speed follow-up card is worked first. Resume from Backlog via pick's Resume path (Phase: build).
- my call: Size project — ~10-14 tasks; every WIP-1 path (research file below).
- drift fix (verbatim wins): the prompt's "no shared files outside a card's worktree" is impossible (backlog.md, CHANGELOG.md, plugin.json live on main by design); corrected to "change only under the board lock or at ship". Nothing the user asked was dropped.
- my call: setting `parallel` (int, default 1, max 4) in kanban.json, check_setup and the setup/Configuration page; N=1 behaves exactly as today (all existing selftests stay green unchanged except wording).
- my call: one board lock (flock on a file in the git common dir) around every backlog.md read-modify-commit; git_retry waits longer on index.lock.
- user's instruction (2026-11-29): "skip the per-task test reruns and batch reviews" — from task 8 on: no per-task test reruns after a fix round (the full tests run before ship covers every task), and the remaining tasks are reviewed in batches: [8, 9] and [10, 11]. Task 7's rerun was stopped.
- my call (task 7): ship commits its own archive output (`ship: archive <slug>`) so main stays clean for release.sh and the next ship; overrides the pre-flight ruling to leave it to the lead.
- my call (task 6 review): pick moves the Backlog head into Doing itself, also at N=1, as spec section 4 says; SKILL.md updated in task 11. Lowering N mid-flight: cards past N cannot move until the first leaves (told the user).
- my call: review batches per the plan: [2,3], [4,5]; every other task alone (batch rule: same files or module, each <100 lines).
- my call: per-card lead claims (`kanban-lead.d/<slug>`); the hook and gate identify the card from the worktree cwd (`.claude/worktrees/<slug>`) or a `card:<slug>` description prefix; `gate` takes an optional slug.
- my call: `pick` fills up to N in-flight cards; the S2 two-in-flight refusal applies only when count > N.
- my call: ship is serialized by a ship lock held across rebase, tests rerun, merge and release; the version is computed at ship inside the lock (next minor/patch from the latest tag) and the CHANGELOG section is written there; release.sh unchanged.
- my call: pause waits for all in-flight cards; pause now stops all; one card's failure or Blocked leaves the others running.
- my call: status, pane_data (keeps `doing` = first, adds `cards` list), web board tiles per column, band list all in-flight cards.

## Open findings

- Not fixed (Nice): N2 partly paused status does not name still-paused cards; N3 a title with quotes and ", " splits wrongly; N4 no parallel field on pick events; N6 band Start prompt wording at limit>1; N7 `resume --repaired <slug>` order.
- Selftest is 133-139 s (about 90 s before this card) because of the new concurrency tests.

## Tests

selftest passed (139 s); node --check clean; validate passed with warnings; plugin test 36/0 — on b87a748 (lead)

## External state

none

## Notes

- Research: /private/tmp/claude-501/-Users-bakirtalibov-Desktop-claude-kanban/106d23df-dcad-48fd-847d-b84002bcb590/scratchpad/parallel-research.md (WIP-1 points with file:line, isolation risks). Key: doing :402-413, move S2 :1038, gate :2429, status :550, pick :600-620, lead lock :903-938/:990/:2505, hook :964-1000, pause last_card :377/:419, pane_data :726-752, web start :3525, no board write lock (save at :214), git_retry 5x0.2s.
- Related shipped: v0.26.0 qa-review-columns (Board.inflight()/inflight_all(), move, WIP 1 across Doing/RfR/QA; S2 refuses a second in-flight card), v0.28.0 config-button (Configuration page, /api/config).

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed (139 s); node --check clean; validation passed with warnings; 36 tests 0 fail on b87a748 (on b87a748)
- Diff: 13 files changed, 2055 insertions(+), 157 deletions(-)
- Commits: b87a748 fix: real-state test independent of the live board; pause and push with paused cards; ship docs; faster selftest; 5f97b7d docs: parallel cards; notify slugs; real starting-state test; 23d7cba feat: web board, start and band for N cards; e3561d8 feat: status and pane list all cards; 9164274 feat: pause verify resume for N cards; 7a2b9cc fix: ship merges the tested sha, refuses half-done releases, checks archive first; 100f6a3 feat: ship under lock with version at ship; 33977eb fix: pick restores on a failed commit; Blocked marker narrowed; +10 more
- Open findings: - Final review (opus): Must M1 real-state test fails the release when the live board has 2 in flight or is pausing; Should S1-S4; Nice N1-N7 (N1, N5 in the fix round; N2-N4, N6, N7 left). In the fix round now.
- [x] setting for parallel count — parallel 1-4 (default 1) in kanban.json, setup and Configuration page
- [x] isolated, not affecting each other — board lock (no lost backlog.md update, race test), ship lock + version at ship (two ships distinct versions), per-card claims + card:<slug> identity, pause/verify/resume per card, real starting-state test
- [x] N=1 as today — all prior selftests green; status line only above N=1

## Retro

- Slowed us: The heavy per-task flow took ~4 hours and 40+ agents until the user cut it to the lean flow at task 8; the per-task reviews did catch real bugs (claims keyed by title, 4 ship-safety bugs).
- Fix waves: 0
- Open findings at ship: - Not fixed (Nice): N2 partly paused status does not name still-paused cards; N3 a title with quotes and ", " splits wrongly; N4 no parallel field on pick events; N6 band Start prompt wording at limit>1; N7 `resume --repaired <slug>` order. - Selftest is 133-139 s (about 90 s before this card) because of the new concurrency tests.

## Release

v0.29.0, 2026-11-29, commits on main up to b87a748 (17 commits + 1 fix round)
