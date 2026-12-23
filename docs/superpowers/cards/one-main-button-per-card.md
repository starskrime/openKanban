# Scratchpad: One main button per card

## Card line

- **One main button per card** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/one-main-button-per-card.md`. Branch: `feat/one-main-button-per-card`.
  Prompt: Web board cards show up to five buttons; keep one main action and put the rest in a keyboard-friendly menu.
  Accept: a card shows one main button and a More menu; the menu works from the keyboard and gives the focus back

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Web board cards show up to five buttons; keep one main action and put the rest in a keyboard-friendly menu.

## Steps

none

## Done

- [x] size
- [x] build — dcec9e4
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: the browser's own popover, so a scrolling column cannot cut the menu off; it needs a browser from 2024 or later

## Open findings

One finding from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest web -> board.py: selftest passed (web)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on c71355b)
- Diff: 4 files changed, 78 insertions(+), 59 deletions(-)
- Commits: c71355b feat: one main button per card
- Open findings: One finding from the separate review, fixed.
- Note: branch not rebased on main
- [x] a card shows one main button and a More menu — opened the board: each card shows one main button and More
- [x] the menu works from the keyboard and gives the focus back — used the menu in Chromium with the keyboard only: arrows, End and Escape work, a form opened from it takes the focus and gives it back to More, also after saving an edit

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: One finding from the separate review, fixed.

## Release

Each card on the web board has one main button; the rest sit under More, which works from the keyboard. The header's Pause menu uses the same code.
