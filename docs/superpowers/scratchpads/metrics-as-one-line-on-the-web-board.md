# Scratchpad: Metrics as one line on the web board

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The flow metrics take a large strip above the board; show one line that opens on click and remembers the choice.

## Branch

feat/metrics-as-one-line-on-the-web-board

## Worktree

.claude/worktrees/metrics-as-one-line-on-the-web-board

## Head

d474dc9493e7905451e54e24700184ba73f2505b

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — d474dc9
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship metrics-as-one-line-on-the-web-board

## Decisions



## Open findings

none

## Tests

python3 skills/kanban/board.py selftest web -> board.py: selftest passed (web)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest web` -> board.py: selftest passed (web) (on 358a89a)
- Diff: 3 files changed, 14 insertions(+), 9 deletions(-)
- Commits: 358a89a feat: metrics as one line on the web board
- Open findings: none
- Note: branch not rebased on main
- [x] the metrics take one line and open to all of them — opened the board: the metrics are one line, and opening it shows every metric as before
- [x] the choice is remembered — opened the line and loaded the page again: it stayed open

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

The flow metrics are now one line on the web board that you can open; the board remembers your choice.

## Ledger

none
