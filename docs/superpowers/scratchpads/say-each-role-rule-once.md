# Scratchpad: Say each role rule once

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Each role skill says the same thing three times (character line, paragraph, rules); keep one role line and the rules, losing no rule.

## Branch

fix/say-each-role-rule-once

## Worktree

.claude/worktrees/say-each-role-rule-once

## Head

6ea13de77e935c67d8fb957771d4a8af4bb3364f

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 6ea13de
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship say-each-role-rule-once

## Decisions

- my call: this changes text the user agreed in chat on 2026-12-05; the spec notes it

## Open findings

One finding from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes



## Release

Each role says its rules once: the opening paragraph that repeated them is gone, and the points only it made became rules.

## Ledger

none
