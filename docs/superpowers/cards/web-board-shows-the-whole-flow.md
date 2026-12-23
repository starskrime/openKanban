# Scratchpad: Web board shows the whole flow

## Card line

- **Web board shows the whole flow** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/web-board-shows-the-whole-flow.md`. Branch: `feat/web-board-shows-the-whole-flow`.
  Prompt: At 1440px only three columns fit, so QA, Blocked and Shipped fall below Backlog; show all six on a laptop screen, with empty columns narrow, and keep phone and keyboard use working.
  Accept: all six columns show side by side on a laptop screen without sideways scroll; a phone still stacks them

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

At 1440px only three columns fit, so QA, Blocked and Shipped fall below Backlog; show all six on a laptop screen, with empty columns narrow, and keep phone and keyboard use working.

## Steps

none

## Done

- [x] size
- [x] build — 141c7ed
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

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on 9edac58)
- Diff: 3 files changed, 9 insertions(+), 3 deletions(-)
- Commits: 9edac58 feat: the web board shows the whole flow
- Open findings: none
- Note: branch not rebased on main
- [x] all six columns show side by side on a laptop screen without sideways scroll — opened a sample board in Chromium at 1440 and 1100 px: all six columns were side by side, empty ones narrow, with no sideways scroll
- [x] a phone still stacks them — opened it at 390 px: the columns stack as before and nothing scrolls sideways

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

The web board shows all six columns side by side on a laptop; empty columns shrink to make room.
