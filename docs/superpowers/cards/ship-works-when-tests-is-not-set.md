# Scratchpad: Ship works when tests is not set

## Card line

- **Ship works when tests is not set** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/ship-works-when-tests-is-not-set.md`. Branch: `fix/ship-works-when-tests-is-not-set`.
  Prompt: setup says an empty tests setting means ask CLAUDE.md, but board.py ship refuses without a test command; make the documented path work: ship uses the command recorded in the card's evidence when tests is empty, and the message says how to set it; ship still never skips the retest.
  Accept: with tests empty, ship retests with the command recorded in the card's evidence and says so; a red recorded command stops the ship and the card goes back to Doing; with nothing recorded the refusal names every place to set a command

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

setup says an empty tests setting means ask CLAUDE.md, but board.py ship refuses without a test command; make the documented path work: ship uses the command recorded in the card's evidence when tests is empty, and the message says how to set it; ship still never skips the retest.

## Steps

none

## Done

- [x] size
- [x] build — ae1fae3
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: the ship reads the command the agent recorded as evidence instead of guessing one from CLAUDE.md, so it retests with exactly what passed before

## Open findings

I read the diff myself; no separate reviewer. No open findings.

## Tests

python3 skills/kanban/board.py selftest parallel -> board.py: selftest passed (parallel)

## External state

none

## Notes

--tests and the tests setting still win over the recorded command.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest parallel` -> board.py: selftest passed (parallel) (on 043b7c6)
- Diff: 3 files changed, 29 insertions(+), 2 deletions(-)
- Commits: 043b7c6 ship: with no tests setting, retest with the card's recorded command
- Open findings: I read the diff myself; no separate reviewer. No open findings.
- Note: branch not rebased on main
- [x] with tests empty, ship retests with the command recorded in the card's evidence and says so — selftest parallel: with tests empty, ship printed the command from the card's evidence, ran it on the rebased branch, then released once
- [x] a red recorded command stops the ship and the card goes back to Doing — selftest parallel: the same with a failing recorded command: no release, and the card went back to Doing
- [x] with nothing recorded the refusal names every place to set a command — selftest parallel: with nothing recorded, the refusal names board.py evidence, --tests, kanban.json and Configuration

## Retro

- Slowed us: Setup promised that an empty tests setting works, and ship refused it; no test covered the two together.
- Fix waves: 0
- Open findings at ship: I read the diff myself; no separate reviewer. No open findings.
Lesson candidate: When setup or the README promises a default, add one test that uses that default from start to ship.

## Release

A card now ships when the project has no `tests` setting. Setup always said you could leave it empty, but the ship then refused. It now retests with the command recorded in the card's evidence and says so. With no command recorded it still refuses, and tells you the three places to set one.
