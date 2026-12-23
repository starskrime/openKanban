# Scratchpad: Empty orange pill and double progress

## Card line

- **Empty orange pill and double progress** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/empty-orange-pill-and-double-progress.md`. Branch: `fix/empty-orange-pill-and-double-progress`.
  Prompt: The header shows an empty orange pill when nothing needs the user (the hidden attribute loses to .badge), and a card shows its progress twice; fix both.
  Accept: no empty pill shows on the board; a card shows its progress once

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The header shows an empty orange pill when nothing needs the user (the hidden attribute loses to .badge), and a card shows its progress twice; fix both.

## Steps

none

## Done

- [x] size
- [x] build — 2e6325d
- [x] review
- [x] tests
- [ ] ship

## Decisions



## Open findings

none

## Tests

python3 skills/kanban/board.py selftest web -> board.py: selftest passed (web)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on 28018b1)
- Diff: 3 files changed, 8 insertions(+), 11 deletions(-)
- Commits: 28018b1 fix: no empty pill, one progress line
- Open findings: none
- Note: branch not rebased on main
- [x] no empty pill shows on the board — looked for visible empty pills on the board: none left; `hidden` now always hides
- [x] a card shows its progress once — opened a card in Doing with three tasks: one bar and one line, 1 of 3 tasks done

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

The empty pill in the header is gone, and a card shows its progress once.
