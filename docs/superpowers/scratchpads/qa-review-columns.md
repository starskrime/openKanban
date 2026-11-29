# Scratchpad: i do not see QA and ready for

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

## Branch
feat/qa-review-columns

## Worktree
.claude/worktrees/qa-review-columns

## Head
none

## Step
7 Review

## Done
- T1 board model 651f6d3; T2 move + archive QA guard c95a3df; T3 status/pane/metrics/paths 062d16f; T4 web columns 9398b60 + fix 6fe1bda (column id mismatch); T5 mod band 7b7aaf7; T6 SKILL.md + flows a9cabd3 — why: plan tasks 1-6

## In flight
tests role full run on a9cabd3; then final review (opus) b6f69c5..a9cabd3

## Next action
On green tests: final review (opus), receiving-code-review fix wave.

## Decisions
- my call: Size project — ~40 board.doing callers, SKELETON, status, metrics, approval, web board (html/js/css/drag guards), register.tsx band, SKILL.md + 4 flows.
- my call: approach (a) real sections `## Ready for review` and `## QA` in backlog.md, not columns derived from Phase — why: the user's words are columns "where already existing agents will pick and work", which needs the card to really be there; the next-but-one card (parallel N) needs real sections too. (b) derived view dropped: the card would never leave Doing.
- my call: one in-flight accessor (Board.doing returns the single card in Doing, Ready for review or QA, plus which column); WIP 1 counts all three.
- my call: old backlog.md without the new sections opens unchanged (cards() returns [] for the two new names; status/web show them empty); never rewrite a user's file just to add them; they are added when a card first moves there.
- my call: moves: Doing -> Ready for review when the build is done (final review: review/final_review roles); -> QA after the review fix wave (tests role full run, verification); QA -> Shipped at ship. A finding in review or a red QA run sends the card back to Doing (prompt's rule kept: it is how "existing agents pick and work" round-trips; it is small).
- drift: prompt's extras (WIP across columns, old file opens, Blocked/pause work) are safety for the same change, kept; nothing the user asked was dropped.

## Open findings
Task minors (for final review): status <75 cols overflow; move dup slug lookup; pause tests lack RfR/QA forward; web shows first card if two in flight; register.tsx column fallback duplicated/line() untested; move qa parenthetical in speckit/bmad/plain flows.

## Tests
none

## External state
none

## Notes
- Research (2026-11-29): SKELETON board.py:118; sections parse :349-352; cards() raises on missing :374; Board.doing :394 (~40 callers: pause/stop :402,:451,:542-584; title/recall :601-616; pane_data :697-715; lead lock :873,:893,:959,:2331; follow-up :1962,:1971; approval :3033-3082; steps gate :2256; board_cards :2845; web guards :2687-2698,:2881; web start :3280,:3321); status :505-530 'DOING %d/1'; METRICS_COLS :2363, cycle time :2480-2506, label :2574; SKILL.md :23,45,70-77,131; flows x4 'still in Doing'; board.html :41-46; board.js renderNow :384, drag guards :724-789,:887, COLNAME :942, scan :1002, pane :1049, :1118; app.css :206-231; hooks/register.tsx :11,105,133-134,226-234.
- Card "also i want to have ability to setup (parallel N)" is later in Backlog; this card keeps WIP 1 across the three columns.

## Release
none

## Ledger
none
