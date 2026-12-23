# Scratchpad: Examples for Accept, findings and scratchpad

## Card line

- **Examples for Accept, findings and scratchpad** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/examples-for-accept-findings-and-scratchpad.md`. Branch: `feat/examples-for-accept-findings-and-scratchpad`.
  Prompt: Add one good Accept line, one good review finding and one good scratchpad example, and drop the rules they make needless.
  Accept: the instructions show one good Accept line, one good finding and a scratchpad in mid-card; the scratchpad example cannot drift from the template

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Add one good Accept line, one good review finding and one good scratchpad example, and drop the rules they make needless.

## Steps

none

## Done

- [x] size
- [x] build — 83d2bb5
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: no rule was dropped; none became needless

## Open findings

none

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on 7c0a583)
- Diff: 3 files changed, 27 insertions(+), 2 deletions(-)
- Commits: 7c0a583 feat: examples for Accept, findings and the scratchpad
- Open findings: none
- Note: branch not rebased on main
- [x] the instructions show one good Accept line, one good finding and a scratchpad in mid-card — read card.md and the reviewer skill: a good and a weak Accept line, a scratchpad in mid-card and one good finding are there
- [x] the scratchpad example cannot drift from the template — the test that ties the scratchpad example to the template's headings passes

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

The instructions now show an example of a good Accept line, a good review finding and a scratchpad in mid-card.
