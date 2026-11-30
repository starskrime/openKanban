# Scratchpad: sometimes i see disreptance on ticket: like this:

## Card line

- ~~**sometimes i see disreptance on ticket: like this:**~~ (asked 2026-11-29) — user: "sometimes i see disreptance on ticket: like this: 8 tasks planned 8 of 14 done Step: 6 Build, task 6 of 8. first of all mutiple tasks number and all these shows differetn". Size: small. Phase: build. Branch: fix/progress-counts-agree. Scratchpad: `docs/superpowers/scratchpads/progress-counts-agree.md`.
  Prompt: On the web board, make a card's progress numbers agree: the planned count (N tasks planned), the done count (n of m done) and the step line (Step: 6 Build, task 6 of 8) must all use the same task total and the same completed count, so a card never shows something like 8 planned, 8 of 14 done and task 6 of 8 at once; scope is only how these three figures are computed and shown on the card, with no new features and no redesign; done when a card with 8 planned tasks shows 8 as the total in all three places and the done count and current task number match the real progress.
  Accept: a Doing tile whose Done checklist has 8 Task items shows 8 as the total in the planned count, the done count and the Step line; the done count and the Step's task number (ticked + 1, capped at 8) come from the ticked Task items, whatever the plan file or the typed Step says; SKILL.md tells the lead to write each plan task in Done as Task <n> <name>.

## Card

user (asked 2026-11-29): "sometimes i see disreptance on ticket: like this: 8 tasks planned 8 of 14 done Step: 6 Build, task 6 of 8. first of all mutiple tasks number and all these shows differetn". Size: small (lead, my call). Kind: none on the card, branch fix/ (my call: it is a bug).

## Prompt

On the web board, make a card's progress numbers agree: the planned count (N tasks planned), the done count (n of m done) and the step line (Step: 6 Build, task 6 of 8) must all use the same task total and the same completed count, so a card never shows something like 8 planned, 8 of 14 done and task 6 of 8 at once; scope is only how these three figures are computed and shown on the card, with no new features and no redesign; done when a card with 8 planned tasks shows 8 as the total in all three places and the done count and current task number match the real progress.

## Steps

none

## Done

- [x] Size + Accept + plan (card lead) — on disk
- [x] Drift check (research, sonnet) — on disk; Accept corrected to keep the done count
- [x] Isolate fix/progress-counts-agree (lead) — worktree .claude/worktrees/progress-counts-agree
- [x] Build: flow.py + SKILL.md + test (lead, TDD; red then green, lead checked diff) — e40cc75
- [x] QA: selftest board on rebased tip (lead) — 9bcb62a passed
- [x] Drift re-check before ship (research) — no drift on 9bcb62a
- [ ] Evidence, retro, ship, push, Shipped line, cleanup (lead)

## Decisions

- my call: the scratchpad `## Done` is the one source for task progress (SKILL.md calls it the live checklist the board reads); plan-file ticks stay the fallback — why: the plan file is rarely ticked (that is why the tile said 8 tasks planned with 0 done).
- my call: plan tasks in Done are recognised by a leading `Task <n>` (the convention parallel-cards already used) — why: no new field, and non-task items (size, review, tests, ship) stay out of the task total.
- my call: when Done has Task items, the tile's done count uses the same task counts (k of N), so no figure is dropped and no board.js change — why: drift check said hiding the line is a redesign; the card window keeps the whole-checklist count beside its list. Dropped: hiding the n of m line.
- my call: the tile's `task k of N` in Step is rewritten from the same counts (k = ticked + 1, capped at N) — why: Step is free text and goes stale; the board must not show a third number.

## Open findings

none

## Tests

board.py selftest board (worktree, rebased 9bcb62a): board.py: selftest passed (board); red before the fix with plan 2/3, done 2/4, step task 6 of 8

## External state

none

## Notes

- Tile render: skills/kanban/web/board.js:404-416 (renderInflight): plan_done/plan_total line, done_checked/done_total line, Step line.
- Data: skills/kanban/kanban/flow.py:300-320 pane_data.fields; plan_progress flow.py:243-257 counts `### Task` sections fully ticked in the plan file.
- Window count: board.js:1037-1056 "x of y done" over all Done boxes (kept: it sits beside the full list).
- Tests: skills/kanban/tests/test_board_basics.py:327-360 (check_01_setup), selftest group `board`.
- The user's example: plan 8 tasks unticked (8 tasks planned), Done 8 of 14 (tasks + non-task items), Step typed task 6 of 8.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest board` -> board.py: selftest passed (board) (on 9bcb62a)
- Diff: 3 files changed, 16 insertions(+), 2 deletions(-)
- Commits: 9bcb62a fix: a card's task total, done count and Step task number come from the same Task lines
- Open findings: none
- Note: branch not rebased on main
- [x] 8 Task items give one total in planned count, done count and Step — test_board_basics.py check_01_setup asserts plan 1/2, done 1/2, step task 2 of 2 from Task lines while plan file says 2/3 and Step typed task 6 of 8
- [x] done count and Step task number come from ticked Task items (k+1 capped) — same test, all ticked -> plan_done 2, done_checked 2, step task 2 of 2; flow.py pane_data fields()
- [x] SKILL.md tells the lead to write plan tasks as Task <n> <name> — skills/kanban/SKILL.md Live checklist sentence and Step template line (commit 9bcb62a)

## Retro

- Slowed us: The first Accept hid the n of m done line; the drift check called that a redesign and it was changed before build.
- Fix waves: 0
- Open findings at ship: none

## Release

Fixed: a card tile's task total, done count and Step task number no longer disagree. When the scratchpad's Done checklist lists plan tasks as `Task <n> ...`, the board takes all three from those lines (the Step's `task k of N` is rewritten to match); SKILL.md tells the lead to write plan tasks that way.
