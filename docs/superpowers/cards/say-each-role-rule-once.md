# Scratchpad: Say each role rule once

## Card line

- **Say each role rule once** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/say-each-role-rule-once.md`. Branch: `fix/say-each-role-rule-once`.
  Prompt: Each role skill says the same thing three times (character line, paragraph, rules); keep one role line and the rules, losing no rule.
  Accept: each role states a rule once and loses none; the limit of 20 rules per role holds

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Each role skill says the same thing three times (character line, paragraph, rules); keep one role line and the rules, losing no rule.

## Steps

none

## Done

- [x] size
- [x] build — 6ea13de
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: this changes text the user agreed in chat on 2026-12-05; the spec notes it

## Open findings

One finding from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on 88180e9)
- Diff: 8 files changed, 10 insertions(+), 21 deletions(-)
- Commits: 88180e9 fix: each role says its rules once
- Open findings: One finding from the separate review, fixed.
- Note: branch not rebased on main
- [x] each role states a rule once and loses none — read each role skill: every rule is stated once, and nothing from the removed paragraphs is missing from the rules
- [x] the limit of 20 rules per role holds — the check of at most 20 one-sentence rules per role passes

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: One finding from the separate review, fixed.

## Release

Each role says its rules once: the opening paragraph that repeated them is gone, and the points only it made became rules.
