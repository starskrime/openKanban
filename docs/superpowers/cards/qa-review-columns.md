# Scratchpad: i do not see QA and ready for

## Card line

- ~~**i do not see QA and ready for**~~ (asked 2026-11-28) — user: "i do not see QA and ready for review columns in kanban board where already existing agents will pick and work". Size: project. Phase: review. Spec: `docs/superpowers/specs/2026-11-29-qa-review-columns-design.md`. Plan: `docs/superpowers/plans/2026-11-29-qa-review-columns.md`. Branch: `feat/qa-review-columns`. Scratchpad: `docs/superpowers/scratchpads/qa-review-columns.md`.
  Prompt: The web board shows Ready for review and QA columns; a card moves into them as its work reaches review and testing, and the existing agents (review and final_review roles for Ready for review, tests role for QA) pick cards from those columns and work them. Scope: the columns on the web board and in backlog.md and board.py status; a card moves Doing, Ready for review, QA, Shipped, and goes back to Doing on findings. Keep the WIP limit of 1 meaningful by counting one card in flight across Doing, Ready for review and QA; existing boards and stories still load and work; Blocked and pause still work. Done when a card visibly passes through both new columns, the matching agent picks it up there, a finding returns it to Doing, and an old backlog.md still opens.

## Card

user: "i do not see QA and ready for review columns in kanban board where already existing agents will pick and work" (asked 2026-11-28). Size: project. Spec: docs/superpowers/specs/2026-11-29-qa-review-columns-design.md . Plan: docs/superpowers/plans/2026-11-29-qa-review-columns.md (6 tasks).

## Prompt

The web board shows Ready for review and QA columns; a card moves into them as its work reaches review and testing, and the existing agents (review and final_review roles for Ready for review, tests role for QA) pick cards from those columns and work them. Scope: the columns on the web board and in backlog.md and board.py status; a card moves Doing, Ready for review, QA, Shipped, and goes back to Doing on findings. Keep the WIP limit of 1 meaningful by counting one card in flight across Doing, Ready for review and QA; existing boards and stories still load and work; Blocked and pause still work. Done when a card visibly passes through both new columns, the matching agent picks it up there, a finding returns it to Doing, and an old backlog.md still opens.

## Steps

- 1 brainstorming — 2026-11-29T09:58:35 — spec docs/superpowers/specs/2026-11-29-qa-review-columns-design.md committed 0ab863b (questions opted out, calls marked)
- 2 builder-check — 2026-11-29T09:59:12 — 5 questions, all settled as my calls in the spec (archive enforces QA; Doing->QA edge; pausing vs paused; message wording; no step checks in move); none theirs
- 3 writing-plans — 2026-11-29T10:00:27 — plan docs/superpowers/plans/2026-11-29-qa-review-columns.md committed fa4deb4, 6 tasks; drift check vs verbatim words: columns + agents pick there, nothing extra beyond spec calls
- 4 using-git-worktrees — 2026-11-29T10:00:28 — worktree .claude/worktrees/qa-review-columns on feat/qa-review-columns from main b6f69c5
- 5 subagent-driven-development — 2026-11-29T10:40:04 — 6/6 tasks done b6f69c5..a9cabd3, one review each; task 4 one fix round (column id mismatch, 6fe1bda); ledger .superpowers/sdd/2026-11-29-qa-review-columns/progress.md
- 6 tests — 2026-11-29T10:41:28 — selftest; node --check; plugin validate; plugin test -> selftest passed; node --check clean; validate passed; test 23 pass 0 fail on a9cabd3
- 7 requesting-code-review — 2026-11-29T10:48:00 — final_review opus b6f69c5..a9cabd3: Must 0; Should 2 (S1 approval re-entry lands in Doing not review/qa + archive msg lacks slug; S2 two-in-flight not refused/warned in move/gate); Nice 3 (N1 blank line lost in Blocked block, N2 old wording README/board.js/register.tsx, N3 SKILL.md:77 review role column)
- 8 receiving-code-review — 2026-11-29T10:55:48 — one fix wave 22418e4: all 5 accepted after checking final-review.md against board.py/SKILL.md — S1 re-entry move by Phase + archive msg slug, S2 two-in-flight refused/warned, N1 raw block lines, N2 wording README/board.js/register.tsx, N3 SKILL.md roles
- 9 tests — 2026-11-29T10:57:33 — selftest; node --check; plugin validate; plugin test -> selftest passed; node --check clean; validate passed; plugin test 23 pass 0 fail on d3d193b
- 10 verification-before-completion — 2026-11-29T10:58:12 — on d3d193b: throwaway copy of real backlog.md (no new sections) -> move review/doing/review/qa each committed, status In flight: 1/1 (<column>), sections added on first move; archive-only-from-QA pinned by selftest board.py:3843; board.html col-review/col-qa; no innerHTML; tests role green on d3d193b; parked: README.md:68 wording
- 11 finishing-a-development-branch — 2026-11-29T10:58:25 — merge locally: main fast-forwarded to d3d193b

## Done

- T1 board model 651f6d3; T2 move + archive QA guard c95a3df; T3 status/pane/metrics/paths 062d16f; T4 web columns 9398b60 + fix 6fe1bda (column id mismatch); T5 mod band 7b7aaf7; T6 SKILL.md + flows a9cabd3 — why: plan tasks 1-6

## Decisions

- my call: Size project — ~40 board.doing callers, SKELETON, status, metrics, approval, web board (html/js/css/drag guards), register.tsx band, SKILL.md + 4 flows.
- my call: approach (a) real sections `## Ready for review` and `## QA` in backlog.md, not columns derived from Phase — why: the user's words are columns "where already existing agents will pick and work", which needs the card to really be there; the next-but-one card (parallel N) needs real sections too. (b) derived view dropped: the card would never leave Doing.
- my call: one in-flight accessor (Board.doing returns the single card in Doing, Ready for review or QA, plus which column); WIP 1 counts all three.
- my call: old backlog.md without the new sections opens unchanged (cards() returns [] for the two new names; status/web show them empty); never rewrite a user's file just to add them; they are added when a card first moves there.
- my call: moves: Doing -> Ready for review when the build is done (final review: review/final_review roles); -> QA after the review fix wave (tests role full run, verification); QA -> Shipped at ship. A finding in review or a red QA run sends the card back to Doing (prompt's rule kept: it is how "existing agents pick and work" round-trips; it is small).
- drift: prompt's extras (WIP across columns, old file opens, Blocked/pause work) are safety for the same change, kept; nothing the user asked was dropped.

## Open findings

Parked after the one fix wave: N2 partly — README.md:68 still says "Doing and Shipped are run by Claude" / "(Doing and Shipped are read-only)"; should name Ready for review and QA too. Task minors judged harmless by the final review.

## Tests

none

## External state

main at d3d193b; release v0.26.0 by scripts/release.sh

## Notes

- Research (2026-11-29): SKELETON board.py:118; sections parse :349-352; cards() raises on missing :374; Board.doing :394 (~40 callers: pause/stop :402,:451,:542-584; title/recall :601-616; pane_data :697-715; lead lock :873,:893,:959,:2331; follow-up :1962,:1971; approval :3033-3082; steps gate :2256; board_cards :2845; web guards :2687-2698,:2881; web start :3280,:3321); status :505-530 'DOING %d/1'; METRICS_COLS :2363, cycle time :2480-2506, label :2574; SKILL.md :23,45,70-77,131; flows x4 'still in Doing'; board.html :41-46; board.js renderNow :384, drag guards :724-789,:887, COLNAME :942, scan :1002, pane :1049, :1118; app.css :206-231; hooks/register.tsx :11,105,133-134,226-234.
- Card "also i want to have ability to setup (parallel N)" is later in Backlog; this card keeps WIP 1 across the three columns.

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed; node --check clean; validate passed; plugin test 23 pass 0 fail on d3d193b (on d3d193b)
- Diff: 12 files changed, 661 insertions(+), 111 deletions(-)
- Commits: d3d193b fix: approval re-entry keeps the column; two in flight refused; review wording; 6241628 docs: kanban skill and flows use Ready for review and QA; e597f16 hooks: pane and band show the in-flight column; 3a264ce fix: web board matches the in-flight column by its id; 909a6b8 web: Ready for review and QA columns, read-only for the user; 7d39cd4 board: status, pane, metrics and approval know the in-flight columns; dc61640 board: move command, transitions, archive only from QA; b53e181 board: Ready for review and QA sections, in-flight accessor
- Open findings: Parked after the one fix wave: N2 partly — README.md:68 still says "Doing and Shipped are run by Claude" / "(Doing and Shipped are read-only)"; should name Ready for review and QA too. Task minors judged harmless by the final review.
- [x] card visibly passes through both new columns — move review -> qa on a copy of the real backlog.md; status In flight: 1/1 (Ready for review) then (QA); web board.html col-review, col-qa
- [x] a finding returns it to Doing — move doing from Ready for review and from QA (transition table, selftest)
- [x] matching agent picks it up there — SKILL.md + 4 flows: final_review works Ready for review, tests role works QA
- [x] old backlog.md still opens — real backlog.md without the sections: status/json work; cards() [] for missing new sections

## Retro

- Slowed us: Task 4 shipped a web board that never matched the in-flight card (server sent section names, page compared ids); no test drove the JS. The final review then found approval re-entry losing the column.
- Fix waves: 0
- Open findings at ship: Parked after the one fix wave: N2 partly — README.md:68 still says "Doing and Shipped are run by Claude" / "(Doing and Shipped are read-only)"; should name Ready for review and QA too. Task minors judged harmless by the final review.
Lesson candidate: When the server and the page share a value, assert the exact value the page compares against in a selftest.

## Release

v0.26.0, 2026-11-29, commits 651f6d3..d3d193b (rebased ids on main)
