# Scratchpad: Old kanban role names left in card-lead

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

card-lead rule 11 names the skills kanban:<role> though the plugin is openkanban; fix it and make the selftest catch the <role> placeholder form too.

## Branch

fix/old-kanban-role-names-left-in-card-lead

## Worktree

.claude/worktrees/old-kanban-role-names-left-in-card-lead

## Head

3ea0a9d2bfb5ad765ee8179639ba40b1f0ae781b

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 3ea0a9d
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship old-kanban-role-names-left-in-card-lead

## Decisions

- my call: the check now also catches the old prefix followed by a placeholder, which is why it missed this one

## Open findings

I read the two-line diff myself; no separate reviewer. No open findings.

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes

none

## Release

The card lead's instructions now name the role skills by their current name, openkanban:<role>. The old kanban:<role> form was left in one place, and a card agent following it would have asked for a skill that no longer exists.

## Ledger

none
