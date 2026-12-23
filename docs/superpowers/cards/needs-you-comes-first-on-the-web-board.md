# Scratchpad: Needs you comes first on the web board

## Card line

- **Needs you comes first on the web board** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/needs-you-comes-first-on-the-web-board.md`. Branch: `feat/needs-you-comes-first-on-the-web-board`.
  Prompt: Show what waits on the user at the top of the web board with its Approve or Respond button, instead of a small link to a column off screen.
  Accept: every card that waits on the user is first on the page with the button that moves it on; closing a card opened there returns to it

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Show what waits on the user at the top of the web board with its Approve or Respond button, instead of a small link to a column off screen.

## Steps

none

## Done

- [x] size
- [x] build — 0e57562
- [x] review
- [x] tests
- [ ] ship

## Decisions



## Open findings

One finding from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest web -> board.py: selftest passed (web)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on 294cdbd)
- Diff: 4 files changed, 55 insertions(+), 26 deletions(-)
- Commits: 294cdbd feat: Needs you comes first on the web board
- Open findings: One finding from the separate review, fixed.
- Note: branch not rebased on main
- [x] every card that waits on the user is first on the page with the button that moves it on — opened a board with two cards waiting on the user: both were at the top, each with its own button (Approve migration, Done, carry on)
- [x] closing a card opened there returns to it — opened a card from the panel on a phone-size screen and closed it: the focus went back to the panel and the page did not jump

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: One finding from the separate review, fixed.

## Release

What waits on you now comes first on the web board: a Needs you panel lists each card with the button that moves it on.
