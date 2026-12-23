# Scratchpad: README matches how cards are worked

## Card line

- **README matches how cards are worked** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/readme-matches-how-cards-are-worked.md`. Branch: `fix/readme-matches-how-cards-are-worked`.
  Prompt: README still says one agent works the whole card and compacts at 100k; describe the current flow in words a new user understands.
  Accept: the README describes how cards are worked and the web board as they are now; its settings example shows the real defaults

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

README still says one agent works the whole card and compacts at 100k; describe the current flow in words a new user understands.

## Steps

none

## Done

- [x] size
- [x] build — f9af363
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: shipped last, so it describes the finished board

## Open findings

none

## Tests

python3 skills/kanban/board.py selftest paths -> board.py: selftest passed (paths)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest paths` -> board.py: selftest passed (paths) (on f7fc773)
- Diff: 1 file changed, 10 insertions(+), 8 deletions(-)
- Commits: f7fc773 docs: the README matches how cards are worked
- Open findings: none
- Note: branch not rebased on main
- [x] the README describes how cards are worked and the web board as they are now — read the README against the code and the running board: the agents of a card, the web board and the settings are described as they are now
- [x] its settings example shows the real defaults — the settings example now shows the real defaults

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

The README describes the board as it works now: three agents per card, the new web board, and the real default settings.
