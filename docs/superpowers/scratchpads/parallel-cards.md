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
c085a50 (full sha: see git -C .claude/worktrees/parallel-cards rev-parse HEAD); worktree clean, no WIP commit needed

## Step
7 Review (one final_review, lean flow)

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

## In flight
final review (opus, final_review role) of the whole branch

## Next action
On the final review: one fix round if needed (lead checks the fixes), lead runs the tests, ship with the new ship flow or release.sh.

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
- Task 11 left out: `parallel` field on pick events, KANBAN_CARD / port-base wording in briefs (judge in the final review).
- Selftest +25 s (90 -> 116 s, ee4722f vs 56ecc21): git_retry 20x0.25 s sleeps ~10 s over 39 index.lock collisions in the new race tests (board.py:180-193), _board_lock_take polling ~2 s (:284-307), selftest_board_lock 12.9 s alone. For the final fix wave: fewer race iterations, a short retry inside the selftest, keep the long retry for real use.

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
# SDD ledger — plan: docs/superpowers/plans/2026-11-29-parallel-cards.md

## Pre-flight

Scan of plan vs spec ("Builder check: settled" binding) vs skills/kanban/board.py (7354 lines). Line numbers checked with sed -n.

### Stale line numbers and names (the implementer reads the code first, as the plan says)
- Task 1: config dict is B:3303-3307, not 3299-3304; `check_setup` def is B:3271. Other cites hold (DEFAULTS 80-89, selftest config==DEFAULTS 4267-4280, git_retry 178-192).
- `Board.doing_all` is new, but `Board.inflight_all()` (B:402) already returns `[(card, column)]`. Name clash risk only; `doing_all` must return cards, `inflight_all` stays.
- Task 11: `notify` is B:3153 (NOTIFY_EVENTS = shipped, blocked, gate, B:3122). It has no pick or move events and no slug argument. Pick/move events are written by add_event and metrics (B:2541-2760, B:3016 style callers).
- Task 2: `move_card_set_note` does not exist. `Board.set` (B:430) writes only the `Board:` line, not a card field.
- All other cites in Tasks 3-10 (hook 964-1000, lead_reason 902, write_lead 923, drop_lead 936, pick 600, move_inflight 1023-1038, status 516, pane_data 726, pause/resume 568-596, last_card 377, stop_reason 415, pad_reason 423, gate 2425-2434, prompt write 2503-2508, `/api/start` 3523-3529, step_brief 1587, _steps_lock 1706, web/board.js and register.tsx lines, SKILL.md :23 :70-77 :149) are correct to within 2 lines. `selftest()` def is B:4197 (plan: 4198, fine); its call list is B:7346+.

### Table
| # | Row | Produces vs consumes / own-text check | Found |
|---|-----|------------------------------------------|-------|
| 1 | T1 own | tests vs code | OK. check_setup/config dict lines stale (above). |
| 2 | T2 own | race test vs code | PROBLEM: test calls a nonexistent setter; two cards in Doing at N=1 would hit the S2 refusal before Task 6. "40 commits" and "a-0 ... all 40 values" are muddled. |
| 3 | T3 own | tests vs code | OK. Same-rank re-entry (board in board, ship->board) must be allowed; rank check is lower-after-higher only. |
| 4 | T4 own | files vs later files | PROBLEM: new `.claude/kanban-lead.d/` is not in the gitignore block (B:828; asserted exactly at B:4462, 4469). Untracked dir makes main dirty. |
| 5 | T5 own | tests vs code | PROBLEM: test says one card's pausing/paused state denies only that card, but pause state is global until Task 8 (`resume <slug>`). Only Blocked is per-card in Task 5. |
| 6 | T6 own | text vs Review Focus | PROBLEM: S2 text contradicts Review Focus (see ruling). |
| 7 | T7 own | steps vs SKILL flow | PROBLEMS: empty `tests` in kanban.json; "main HEAD unchanged by ship" wording; board lock window wider than spec; what ship leaves to the lead. |
| 8 | T8 own | tests vs code | OK. Old `after "X"` regex at B:377 must keep matching. |
| 9 | T9 own | tests vs code | OK. Asserts at B:4074-4094 hold at N=1. |
| 10 | T10 own | tests vs code | OK. No innerHTML today in board.js, setup.js, register.tsx (0 each). |
| 11 | T11 own | tests vs code | PROBLEM: event/notify names (above). |
| 12 | T1 -> T6, T9, T10 | `Board.limit` | OK. T1 must land the property; T6, T9, T10 read it. |
| 13 | T2 -> T3 | `board_lock`; `_order_check` | OK. T3 adds the rank check inside T2's helper. |
| 14 | T2 -> T6, T7, T8 | mutators under lock | PROBLEM: T2's mutator list is vague; actual save_board callers are B:438 (Board.set), 1097 (move), 2922 edit, 2965 add, 3016 hold_card, 3034 remove_card, 3105 move_card, 3267 approval-block, plus pick/pause/resume. `require_clean` (B:2856) must be inside the lock too. |
| 15 | T3 -> T7 | ship_lock, board_lock, _steps_lock | PROBLEM: T2 default `timeout=60`, but ship holds the board lock for minutes. |
| 16 | T4 -> T5 | read_leads, lead_reason(slug) | Both edit `hook`. T4 alone must pass the first in-flight card's slug (N=1 identical). |
| 17 | T4 -> T11 | gitignore block | See row 4. |
| 18 | T5 -> T8 | per-card pause | See row 5. |
| 19 | T6 -> T8 | `pick` pausing branch (B:600-606) uses `last_card` | At N=1 fine. At N>=2 Tasks 6 and 8 leave pick's pausing branch stale in between; acceptable only because default N=1. |
| 20 | T6 -> T9 | `doing_all` vs `inflight_all` | See name note. |
| 21 | T6 -> T10 | `/api/start` count vs N | OK. |
| 22 | T9 -> T10 | `pane_data()["cards"]` | OK. |
| 23 | T7 -> T11 | events carry slug | See row 11. |

### Review batches
- [2,3]: Task 2 is not in the plan's small list and wraps ~11 mutator bodies in `with` (indent changes count as changed lines) plus helper plus a multi-process test: well over 100 lines. Fails the rule.
- [4,5]: same file and same function (`hook`), but neither is small; together well over 200 lines. Fails the size rule.
- [9,10] unbatched, [6] alone, others alone: fine.

### Rulings
Ruling: Review batches [2,3] and [4,5] are dropped; review Tasks 2, 3, 4, 5 each alone — each of 2, 4, 5 is over ~100 changed lines, and a big batched diff is where review quality drops — cost if wrong: four reviews instead of two.
Ruling: S2 follows spec section 5 (binding text): move refuses with "more than one card in flight" only when len(inflight) > limit, and the first in-flight card always moves (today's exemption). The plan's Review Focus line "no S2 refusal on move" is read as "nothing already in flight is stopped or paused, and the first card still moves"; Task 6's test asserts the S2 text on a non-first card after lowering N, and a move of the first card works — the spec contradicts itself at line 45 vs line 73, and N=1 identity (B:4094 test) needs the refusal at len>limit — cost if wrong: after lowering N mid-flight the user cannot move cards 2 and 3 until card 1 leaves; tell the user in the final report.
Ruling: Task 2's race test uses `hold_card` notes on two held Backlog cards (distinct note per iteration, one commit each), not a nonexistent setter; assert 40 notes present and exactly 40 new commits and backlog.md parses — move() at N=1 with two cards in Doing would hit S2 before Task 6; hold_card goes through `require_clean` + `save_board`, which is the lost-update path — cost if wrong: test passes without proving the lock.
Ruling: Task 2 wraps every `save_board` caller listed in row 14 including `require_clean` and `find_editable`, plus pick, pause, resume; the implementer greps `save_board(` and `Board.set(` to be complete — cost if wrong: an unlocked mutator loses an update under parallel cards.
Ruling: `board_lock` waits `timeout=60` for a normal holder, but when the holder is a ship (holder record names it) waiters wait up to the ship timeout (1800 s) and print `waiting: <title> is shipping` — spec settled #1 says blocking up to the ship-lock timeout; the plan's 60 s would fail every mutator during a long retest — cost if wrong: BoardError "board lock busy" mid-ship.
Ruling: ship keeps the plan's wider board-lock window (rebase, retest, merge, release, archive), not the spec's merge-to-release only — other board commits land on main and would move the tip between retest and fast-forward — cost if wrong: longer waits for other cards' bookkeeping; a narrower window needs a re-rebase loop.
Ruling: Task 4 adds `.claude/kanban-lead.d/` to the gitignore block (B:828) and updates the exact-block asserts at B:4462 and B:4469 — an untracked dir dirties main and `release.sh` refuses a dirty tree — cost if wrong: first two-card run blocks release.
Ruling: Task 4 `write_lead` still takes the card title; it derives the slug with `card_slug(card, set())` over the board's in-flight cards (card_slug needs a Card, B:677) — cost if wrong: claim file named differently from the scratchpad slug, so the hook finds no claim.
Ruling: Task 5's test drops "pausing/paused for one card denies only that card"; it keeps per-card Blocked. The per-card pause case moves to Task 8's test (`resume card-a` leaves B paused) — pause state is global until Task 8 — cost if wrong: Task 5 implementer invents per-card pause state that Task 8 then rewrites.
Ruling: Task 6 may add `Board.doing_all` as a thin list of cards over `inflight_all()`; do not change `inflight_all`'s return shape — B:1023 and existing selftests use the tuples — cost if wrong: broken old asserts at B:3847-3880.
Ruling: Task 7 `ship` with an empty kanban.json `tests` and no argument refuses ("no tests command") instead of skipping the retest — spec requires a retest on the rebased sha and "never skip" is safer than a silent green — cost if wrong: one extra config line for users without a tests command.
Ruling: Task 7 runs the tests command as a subprocess inside board.py (it is the retest the spec requires, not the lead running tests); the "Only the tests role runs tests" constraint stays true for implementers, reviewers and the lead — spec line 77 says "via the tests role", which a board.py process cannot dispatch — cost if wrong: SKILL text must say ship runs it.
Ruling: Task 7 ship does only spec line 77 steps; evidence, retro, Shipped entry, cleanup, commit and notify stay with the lead before and after `ship` as in SKILL.md line 133. `ship` prints `Shipped <slug> as vX.Y.Z` so the lead can write the Shipped line; archive runs after release (spec order) and leaves its changes uncommitted for the lead's commit — cost if wrong: Task 11 docs must spell the order out.
Ruling: Task 7 "main HEAD unchanged by ship" on release failure means "ship does not reset main" (the merge already moved it); test asserts no reset, the half-done message, and the tag/CHANGELOG state — spec line 78 — cost if wrong: an unsatisfiable assert.
Ruling: spec line 78 ("failure -> Blocked") is superseded by settled item 5 (back to Doing as a finding), which the plan follows — cost if wrong: none, settled section is binding.
Ruling: Task 11 slug in events: add an optional `slug` to `notify` (derived from the title when omitted) and to add_event/metrics events; the test iterates the real event kinds (shipped, blocked, gate, plus add_event moves and picks), not "notify for a pick" — cost if wrong: an assert over events that notify never writes.

Ruling: all 15 pre-flight rulings accepted as proposed; batches [2,3],[4,5] dropped (each task reviewed alone) — they follow the spec and the batch rule — cost if wrong: one task rework.
Task 1: dispatched (base ee4722f)
Task 1 fix round 1: Important ERR_FIELDS missing parallel -> 67a5ea0; tests rerun on a detached copy in parallel with task 2
Task 1: complete (commits ee4722f..67a5ea0, 1 fix round)
Task 2: dispatched (base 67a5ea0)
Task 2 fix round 1: Important ship-wait git spawn per poll + stale shipping file (pid check), minor pick under lock -> d39ebe6; tests rerun on detached copy in parallel with task 3
Task 2: complete (commits 67a5ea0..d39ebe6, 1 fix round)
Task 3: dispatched (base d39ebe6). Note for task 7: write_shipping(title) + remove kanban-shipping in finally.
Task 3: complete (commits d39ebe6..55f8baa, review clean; notes: task 7 must pass the card title to ship_lock; two step slugs in opposite order not refused (never nested today))
Task 4: dispatched (base 55f8baa)
Task 4 fix round 1: Important claims keyed by title not card_slug + legacy claim mapped by position -> 56ecc21 (also drops claim at archive); selftest >120 s reported — timing check in rerun
Task 4: complete (commits 55f8baa..56ecc21, 1 fix round)
Task 5: dispatched (base 56ecc21)
Task 5 fix round 1: Important Bash cwd claim-check regression at N=1 + 4 minors -> ec01dd7; tests rerun on detached copy in parallel with task 6
Task 5: complete (commits 56ecc21..ec01dd7, 1 fix round)
Task 6: dispatched (base ec01dd7)
Task 6 fix round 1: Important pad_blocked false positive + pick no restore -> 4972f43
Task 6: complete (commits ec01dd7..4972f43, 1 fix round)
Task 7: dispatched (base 4972f43)
Ruling: task 7 ship commits its archive output (overrides pre-flight "leave it uncommitted") — release.sh and the next ship need a clean main — cost if wrong: one extra commit per ship.
Task 7 fix round 1: 4 Important ship-safety bugs -> 1a772ea
Task 7: complete (commits 4972f43..1a772ea, 1 fix round)
Task 8: dispatched (base 1a772ea)
User instruction 2026-11-29: skip per-task test reruns; batch reviews -> [8,9], [10,11]. Task 7 rerun stopped (covered by the full pre-ship run).
Task 8: built c085a50 (pause/verify/resume for N cards), NOT reviewed yet — review batched with task 9.
Card paused by the user 2026-11-29 ("Pause, then fix speed"): stepped out of Doing to Backlog #2; the speed follow-up goes first.
