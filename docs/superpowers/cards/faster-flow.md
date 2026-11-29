# Scratchpad: Faster flow, same checks

## Card line

- ~~**Faster flow, same checks**~~ (asked 2026-11-29) — user: "add 1, 2, 3 and 5 as a card on top" / "at 6 also". Size: project. Phase: review. Spec: `docs/superpowers/specs/2026-11-29-faster-flow-design.md`. Plan: `docs/superpowers/plans/2026-11-29-faster-flow.md`. Branch: `feat/faster-flow`. Scratchpad: `docs/superpowers/scratchpads/faster-flow.md`.
  Prompt: In the openKanban plugin (repo /Users/bakirtalibov/Desktop/claude-kanban; skills/kanban/SKILL.md, skills/kanban/flows/*.md, skills/kanban/board.py) make the flow faster without weakening any check, by doing five things: (1) run the final review and the tests in parallel, since both are read-only on the branch and the opus final review need not wait for the tests; (2) run the tests once after the rebase and the fix wave, by rebasing before the fix wave so that one full run replaces today's runs after build, after the fix wave and after rebase, while the step log still requires a green run on the exact shipped sha; (3) remove the fixed waits in the selftest (the 6 s pre-commit hook in the pause test, the 8 x 0.2 s pings, and any other fixed sleep) by polling with a short deadline, keeping the same coverage; they total about 8 s of a 74 s run, so expect about 66 s (research found the 5 s notify and 30 s child waits do not really wait); (5) cut bookkeeping commits (a small card makes about 11 backlog.md commits, one per Phase change) by committing the card and scratchpad only at real checkpoints (build done, review done, ship) while keeping crash resume working; (6) on project cards, review small related plan tasks in batches of 2-3 instead of one review per task, keeping batches small, keeping the review gate, and keeping the final whole-branch review that catches what crosses tasks; do NOT do suggestion 4 (a smaller review model on small cards), and keep exactly as is that only the tests role runs tests, the step log, the final review on every card, one fix wave, and verification on the shipped commit; acceptance: measure the selftest wall time before and after, the step order and the enforcement still pass their checks, and one small card through the new flow logs a single post-fix test run on the shipped sha.

## Card

user: "add 1, 2, 3 and 5 as a card on top" / "at 6 also" (asked 2026-11-29). The numbers refer to the lead's six speed suggestions, given in chat right after the report "Why the board got slower" (docs/superpowers/cards/slowdown-report.md). Size: project. Spec: docs/superpowers/specs/2026-11-29-faster-flow-design.md . Plan: docs/superpowers/plans/2026-11-29-faster-flow.md (Item 1a, 1b, 2, 3, 5, 6).

## Prompt

In the openKanban plugin, make the flow faster without weakening any check. Five changes:
1. Run the final review and the tests in parallel. Both are read-only on the branch.
2. Run the tests once after the rebase and the fix wave. Rebase before the fix wave. The step log still requires a green run on the exact shipped sha.
3. Remove the fixed waits in the selftest: the 6 s hook, the 8 x 0.2 s pings, and any other fixed sleep. Use polling with a short deadline and keep the same coverage. They total about 8 s of a 74 s run, so expect about 66 s.
5. Cut bookkeeping commits. Commit the card and scratchpad only at checkpoints (build done, review done, ship), and keep crash resume working.
6. On project cards, review small related plan tasks in batches of 2-3. Keep the review gate and the final whole-branch review.

Not in scope: 4 (a smaller review model on small cards).

Keep as is:
- only the tests role runs tests
- the step log
- the final review on every card
- one fix wave
- verification on the shipped commit

Acceptance:
- selftest wall time measured before and after
- step order and enforcement still pass
- one small card through the new flow logs a single post-fix test run on the shipped sha

## Steps

- 1 brainstorming — 2026-11-29T11:16:50 — spec docs/superpowers/specs/2026-11-29-faster-flow-design.md committed 2f2cd36 (questions opted out, calls marked)
- 2 builder-check — 2026-11-29T11:17:27 — 2 questions settled as my calls in the spec: slow-hook test = 1.5 s hook + instant timeout>=60 assert; all STEPS consumers use one pair-aware helper; none theirs
- 3 writing-plans — 2026-11-29T11:18:57 — plan docs/superpowers/plans/2026-11-29-faster-flow.md committed 0da79a0: Item 1a,1b,2,3,5,6; drift check vs user items 1,2,3,5,6: all present, 4 excluded, nothing extra
- 4 using-git-worktrees — 2026-11-29T11:18:58 — worktree .claude/worktrees/faster-flow on feat/faster-flow from main 0c9e73b
- 5 subagent-driven-development — 2026-11-29T12:12:26 — 6/6 items done 0c9e73b..254285f, one review each; Item 1b and Item 6 one fix round each; ledger .superpowers/sdd/2026-11-29-faster-flow/progress.md
- 6 tests — 2026-11-29T12:14:11 — selftest; node --check; plugin validate; plugin test -> selftest passed 1:19 wall; node --check all ok; validate passed; plugin test 23 pass 0 fail; start-state all True on 254285f
- 7 requesting-code-review — 2026-11-29T12:18:40 — final_review opus 0c9e73b..254285f (in parallel with tests): Must 1 (M1 speckit cannot ship: QA tests line breaks final-review-after-pair :1410); Should 3 (S1 verify ignores uncommitted backlog.md :481; S2 order docs say strict order; S3 speckit parallel wording); Nice 6
- 8 receiving-code-review — 2026-11-29T12:28:23 — one fix wave 543122c: all accepted after verifying M1 at board.py:1410 — M1 pair slot takes latest line (speckit ships with QA run, per-framework cases), S1 gaps reports uncommitted backlog.md, S2/S3 docs, N1-N3,N5
- 9 tests — 2026-11-29T12:30:07 — selftest; node --check; plugin validate; plugin test -> selftest pass, node --check clean, validate pass, plugin test 23/23 pass on 1b7e359
- 10 verification-before-completion — 2026-11-29T12:30:32 — on 1b7e359: item1 pairs per framework (sp tests+requesting-code-review, speckit tests+analyze-final, bmad tests+code-review, plain tests+final-review), SKILL.md 'in one message'; item2 rebase before fix wave, one QA tests run on shipped sha (this card did it); item3 6 s hook -> 1.5 s + timeout assert (board.py:6617), gain within noise; item5 checkpoint commits SKILL.md:84; item6 batch review superpowers.md:32, SKILL.md:129; tests role green 23/23 on 1b7e359
- 11 finishing-a-development-branch — 2026-11-29T12:30:33 — merge locally: main fast-forwarded to 1b7e359

## Done

- Item 1a unordered pair c5dafd1; Item 1b parallel wording 8c66061 + fix 5ef671d; Item 2 rebase before fix wave 6836f14; Item 3 polls 9f81474 (~5 s removed, gain within noise: 89.0 -> 89.7 s); Item 5 checkpoint commits 3134844; Item 6 batch review b8ba83e + fix 254285f — why: the user's items

## Decisions

- my call: Size project — STEPS order in board.py for 4 frameworks, enforcement + selftest fixtures, SKILL.md + 4 flows, selftest waits.
- correction (told the user 2026-11-29): item 3's 71 -> 30-40 s target was my wrong estimate; real fixed waits ~8 s (6 s hook at board.py:6400, 8x0.2 s pings :5430; 5 s notify really 0.3 s :6133; 30 s child killed at once :5097). Card target corrected to ~66 s. Cutting git calls in fixtures is NOT in scope unless the user asks.
- my call: item 1 — the step order accepts tests and the final review in either order (each framework's review step and its tests step become one unordered pair); the lead dispatches both at once.
- my call: item 2 — superpowers STEPS keeps one `tests` before review (it is the same run as item 1's parallel run) and one after the fix wave on the shipped (rebased) sha; rebase happens before the fix wave, so no third run. Shipped-sha check unchanged (branch_tip_ok :1637, evidence/approval :1272-1282).
- my call: item 5 — commit card + scratchpad at checkpoints only: intake, pick, spec+plan, build done, review done, ship; pause now / verify / resume rules unchanged (they already read git state: gaps :466-500).
- my call: item 6 — wording only (flows/superpowers.md:26,:32; SKILL.md ~:123): project tasks reviewed in batches of 2-3 small related tasks; final whole-branch review unchanged.
- drift: prompt's "rebase before the fix wave" comes from the lead's item 2 text the user picked; kept.

## Open findings

Plan notes: speckit-small group asserts have an 'or' fallback (tighten); Item 5 board_state_ok is a stand-in for the existing per-state fixtures.

## Tests

none

## External state

main at 1b7e359; release v0.27.0 by scripts/release.sh

## Notes

- Research 2026-11-29: STEPS board.py:1326-1355, STAGE_FIRST :1347, _steps_satisfied :1387-1397, step cmd :1747, tests proof :1728-1735, INVOKE ~:1515, order fixtures ~:5773; SKILL.md:84 (commit every step), :130-131 (steps 7/8), :142-164 pause now; flows superpowers.md:26,32,35-37,43,45,51-60; plain.md:20, speckit.md:22, bmad.md:22. Selftest baseline 1:13.9 wall (20.5 user, 32.5 sys).
- Baseline from the report: selftest 71 s at v0.26.0 (53 s at v0.22.0); small card ~11 backlog.md commits; tests run twice per card.

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest pass, node --check clean, validate pass, plugin test 23/23 pass on 1b7e359 (on 1b7e359)
- Diff: 6 files changed, 303 insertions(+), 54 deletions(-)
- Commits: 1b7e359 fix: speckit ships with the QA run; verify sees backlog.md; pair-order docs; 580fcb5 docs: one fix wave cap, review order, QA test run; efc9fec docs: batch review on project cards; 78eeaa7 docs: commit bookkeeping at checkpoints; 973ff90 test: replace fixed waits with polls; 6fa8f61 docs: rebase before the fix wave, one post-fix run; 9c1b1fe docs: drop duplicate move qa; Review wording; 79b86f0 docs: dispatch review and tests together; +1 more
- Open findings: Plan notes: speckit-small group asserts have an 'or' fallback (tighten); Item 5 board_state_ok is a stand-in for the existing per-state fixtures.
- [x] 1 review and tests in parallel — unordered pair per framework in board.py steps_groups; SKILL.md step 7 dispatch in one message
- [x] 2 one post-fix test run on the shipped sha — rebase before fix wave; one QA tests run on 1b7e359 logged
- [x] 3 fixed selftest waits removed — 6 s hook -> 1.5 s + timeout>=60 assert, pings polled; ~5 s saved, within run noise (89.0 vs 89.7 s)
- [x] 5 fewer bookkeeping commits — SKILL.md:84 checkpoints only; verify reports uncommitted scratchpad and backlog.md
- [x] 6 batched task reviews on project cards — superpowers.md:32, SKILL.md:129, one fix round per batch

## Retro

- Slowed us: Item 3's premise was wrong (fixed waits were ~8 s, not 40 s) and the saving was lost in run noise; the final review found speckit could not ship under the new step order.
- Fix waves: 1
- Open findings at ship: Plan notes: speckit-small group asserts have an 'or' fallback (tighten); Item 5 board_state_ok is a stand-in for the existing per-state fixtures.
Lesson candidate: Measure before promising a speed-up: time the thing first, then size the gain.

## Release

v0.27.0, 2026-11-29, commits c5dafd1..1b7e359 (rebased ids on main)
