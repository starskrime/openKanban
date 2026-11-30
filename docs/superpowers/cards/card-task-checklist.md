# Scratchpad: when ticket has multiple tasks it should create

## Card line

- **when ticket has multiple tasks it should create** (asked 2026-11-28) — user: "when ticket has multiple tasks it should create them in ticket and mark them accordingly during the process". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/card-task-checklist.md`.
  Prompt: A card whose work splits into tasks shows them as a checklist on the card: plan tasks for projects, build steps for small cards; each task is pending, in progress or done, ticked by the lead as it finishes; the tile shows n of m and the modal lists the tasks. The repo stays the source of truth (scratchpad or card), updated only by board.py, never hand-edited; cards without tasks are unchanged. Done when finishing one task on a multi-task card changes the tile and the modal from the repo file alone.
  Accept: a card with a task checklist shows it in the card window and n of m on the tile; ticking one task in the scratchpad file alone changes both; a card without a checklist shows no count.

## Card

user (asked 2026-11-28): "when ticket has multiple tasks it should create them in ticket and mark them accordingly during the process". Size: small. No spec or plan doc (small).

## Prompt

A card whose work splits into tasks shows them as a checklist on the card: plan tasks for projects, build steps for small cards; each task is pending, in progress or done, ticked by the lead as it finishes; the tile shows n of m and the modal lists the tasks. The repo stays the source of truth (scratchpad or card), updated only by board.py, never hand-edited; cards without tasks are unchanged. Done when finishing one task on a multi-task card changes the tile and the modal from the repo file alone.

## Steps

none

## Done

- [x] Size + Accept + plan (card lead) — on disk
- [x] Drift check (research, sonnet) — on disk
- [x] Verify tile and window count from the scratchpad alone (lead) — on disk
- [x] Evidence, retro, archive, Shipped line (lead) — ship commit

## Decisions

- my call (run lead): run this card through a card lead — why: v0.38.0 design.
- my call: Size small, verify-only, ship nothing new — why: the scratchpad ## Done checklist (SKILL.md:84), the tile "n of m done" (board.js:413, flow.py:313-320) and the window checklist (board.js:1037-1060, 1252) shipped in a5cc46e and match the verbatim words "create them in ticket and mark them accordingly during the process".
- my call: drop the prompt's "updated only by board.py, never hand-edited" — why: the verbatim words do not ask for it; the shipped design (SKILL.md:84) has the lead write the file, the board reads it.
- my call: no separate "in progress" mark — why: the verbatim words do not name three states; the tile and the window already show the in-progress work as Step and Next action next to the count. A follow-up card can add `- [~]` if the user wants it.

## Open findings

- No "in progress" checklist state: only `[ ]` and `[x]` (board.js:1041 regex, flow.py:315). Not built, by my call above.

## Tests

`python3 skills/kanban/board.py selftest board` -> passed, on main at the sizing commit

## External state

none

## Notes

none

## Evidence

- Branch: none (verify-only card, nothing new built; `board.py evidence` refuses without a branch, so the lead wrote this block - my call, as hide-ponytail-band).
- Tests: `python3 skills/kanban/board.py selftest board` -> board.py: selftest passed (board) (covers done_checked/done_total in running, pausing and paused, and 0 of 0 without boxes: tests/test_board_basics.py ~335-349).
- [x] a card with a task checklist shows it in the card window and n of m on the tile — on this card, `board.py json` gave done 2 of 4 and card_story's Done had 4 boxes; board.js:413 draws "n of m done" on the tile, board.js:1037-1060 and 1252 draw the boxes in the window.
- [x] ticking one task in the scratchpad file alone changes both — one `- [ ]` -> `- [x]` edit on disk, no commit: the tile went from 2 of 4 to 3 of 4 and the window from 2 ticked boxes to 3 (measured by reading board.py json and card_story before and after).
- [x] a card without a checklist shows no count — test_board_basics.py:343 asserts (0, 0) with no checklist lines; the tile shows the count only when done_total > 0 (board.js:413).
- Drift check (research, sonnet): the prompt adds board.py-only writes and an in-progress state; the verbatim words win, so neither was built (Decisions). Nothing dropped.

## Retro

- Slowed us: The ask had already shipped in a5cc46e; sizing found it, so nothing was built.
- Fix waves: 0
- Open findings at ship: - No "in progress" checklist state: only `[ ]` and `[x]` (board.js:1041 regex, flow.py:315). Not built, by my call above.
Lesson candidate: Before sizing, search git log and CHANGELOG for the feature: it may already have shipped.

## Release

No release: nothing changed in the plugin. The ask shipped in a5cc46e ("Live progress on the card", CHANGELOG.md:61).
