# Scratchpad: Fewer board commits

## Card line

- **Fewer board commits** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/fewer-board-commits.md`. Branch: `feat/fewer-board-commits`.
  Prompt: About 530 commits only update the board; combine board bookkeeping per phase without losing the pause and resume safety or the flow metrics that read this history.
  Accept: a card needs fewer bookkeeping commits, counted before and after; pause, resume and the metrics that read git history work as before

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

About 530 commits only update the board; combine board bookkeeping per phase without losing the pause and resume safety or the flow metrics that read this history.

## Steps

none

## Done

- [x] size
- [x] build — 4459931
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: `resume --goal` still makes its own commit, since it happens once per run

## Open findings

none

## Tests

python3 skills/kanban/board.py selftest moves -> board.py: selftest passed (moves)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest moves` -> board.py: selftest passed (moves) (on 7c95b48)
- Diff: 5 files changed, 15 insertions(+), 8 deletions(-)
- Commits: 7c95b48 feat: fewer board commits
- Open findings: none
- Note: branch not rebased on main
- [x] a card needs fewer bookkeeping commits, counted before and after — counted commits for one sample card from start to QA: 9 before, 5 now
- [x] pause, resume and the metrics that read git history work as before — starting a run, pausing and resuming passed their tests with a failed commit in the middle; the run start is still found by its commit, and the metrics read the same column changes

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

Fewer bookkeeping commits: a card now takes five from start to QA instead of nine. Starting a run is one commit, picking a card and lowering the budget is one, and a move commits the card's notes with it.
