# Scratchpad: Context limit: split big cards at sizing

## Card
user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: S. Spec and plan: none yet.

## Prompt
At sizing, when the plan exceeds about 5 tasks or 15 files, the card agent does not build it but splits it into child cards chained with After:, and the board works them in order; done when a test shows a too-big plan produces chained child cards.

## Branch
feat/context-limit-split-big-cards-at-sizing

## Worktree
.claude/worktrees/context-limit-split-big-cards-at-sizing

## Head
acffaf1

## Step
7 Ship

## Steps
none

## Done
- [x] size
- [x] build (f16a76b)
- [x] review
- [x] tests
- [ ] ship

## In flight
none

## Next action
Waits on the Lead: finish release v0.55.0 (scripts/release.sh 0.55.0), then rerun ship with --tests "python3 skills/kanban/board.py selftest parallel".

## Decisions
- my call: Option A (Lead's call) — narrow the card to slice 1 and rewrite its Accept:, later slices go in via add --after, chained in order.
- my call: --after writes the canonical card title in backticks — why: waits_on matches Shipped titles case-insensitively, and a slug may differ from the story slug.
- my call: --after with --follow-up is refused — why: the follow-up path would silently drop it.

## Open findings
- review: base.py:39 usage line omitted --after: fixed in d1687aa.
- final review: pass, no findings.
- selftest parallel fails at selftest_parallel_real_state (len(cards)==2) on the base commit too: it reads the live board's in-flight state, not this card's change.

## Tests
selftest git, selftest locks pass; parallel pick/hook/pause/status/run_n/web/ship pass; real_state fails on base too.

## External state
Ship refused: half-done release v0.55.0 (CHANGELOG has [0.55.0], no v0.55.0 tag). Branch rebased on main, not merged.

## Notes
Parallel with 3 sibling context-limit cards; they touch hooks.py, the Lead SKILL.md and card-lead SKILL.md, so rebase before ship. The thrash that motivated this: one oversized read made autocompact thrash 3 times.

## Evidence

- Tests: `board.py selftest git; board.py selftest locks; tests.test_parallel.selftest_parallel_pick` -> selftest passed (git), selftest passed (locks), pick ok (on acffaf1)
- Diff: 5 files changed, 49 insertions(+), 18 deletions(-)
- Commits: acffaf1 board: help lists add --after; df9ff82 board: add --after chains split slices; card lead splits a too-big plan at sizing
- Open findings: - review: base.py:39 usage line omitted --after: fixed in d1687aa. - final review: pass, no findings. - selftest parallel fails at selftest_parallel_real_state (len(cards)==2) on the base commit too: it reads the live board's in-flight state, not this card's change.
- Note: branch not rebased on main
- [x] add --after writes After: and refuses an unknown card: selftest_parallel_pick asserts both — checked
- [x] card-lead SKILL.md rule 7 splits a plan over about 5 tasks or 15 files into slice 1 plus chained add --after children — checked
- [x] selftest_parallel_pick ships Big Plan then picks Big Plan 2, then Big Plan 3 — checked

## Retro

- Slowed us: selftest parallel's real_state check reads the live board's in-flight count, so it fails while sibling cards are in flight; run the touched selftest function directly instead.
- Fix waves: 0
- Open findings at ship: - review: base.py:39 usage line omitted --after: fixed in d1687aa. - final review: pass, no findings. - selftest parallel fails at selftest_parallel_real_state (len(cards)==2) on the base commit too: it reads the live board's in-flight state, not this card's change.

## Release
`board.py add --after <card>` chains a new Backlog card after another card, so pick waits until that card ships; the card lead splits a plan over about 5 tasks or 15 files into slice 1 plus chained child cards.

## Ledger
none
