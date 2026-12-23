# Scratchpad: Held ideas apart from ready work

## Card line

- **Held ideas apart from ready work** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/held-ideas-apart-from-ready-work.md`. Branch: `feat/held-ideas-apart-from-ready-work`.
  Prompt: Show held Backlog cards in their own collapsed group with a count, so the Backlog shows what can start now.
  Accept: held cards sit in a closed group with a count and the Backlog counts what can start; search finds a held card

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Show held Backlog cards in their own collapsed group with a count, so the Backlog shows what can start now.

## Steps

none

## Done

- [x] size
- [x] build — 89dcb5a
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: a held card cannot be dragged; Respond, Block, Edit and Remove are on its buttons

## Open findings

none

## Tests

python3 skills/kanban/board.py selftest web -> board.py: selftest passed (web)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on bbdd5ea)
- Diff: 3 files changed, 22 insertions(+), 6 deletions(-)
- Commits: bbdd5ea feat: held ideas apart from ready work
- Open findings: none
- Note: branch not rebased on main
- [x] held cards sit in a closed group with a count and the Backlog counts what can start — opened a board with four ready and two held cards: the Backlog counted 4, and the held ones sat in a closed group marked 2
- [x] search finds a held card — searched for a held card: its group opened and showed it; clearing the search closed the group again

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

Ideas on HOLD sit in their own closed group under the Backlog, so the list and its count show what can start now. Search still finds them.
