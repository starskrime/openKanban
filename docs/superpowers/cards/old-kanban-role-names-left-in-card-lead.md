# Scratchpad: Old kanban role names left in card-lead

## Card line

- **Old kanban role names left in card-lead** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/old-kanban-role-names-left-in-card-lead.md`. Branch: `fix/old-kanban-role-names-left-in-card-lead`.
  Prompt: card-lead rule 11 names the skills kanban:<role> though the plugin is openkanban; fix it and make the selftest catch the <role> placeholder form too.
  Accept: card-lead names the role skills openkanban:<role>; a selftest fails on any old kanban:<role> name, placeholder included

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

card-lead rule 11 names the skills kanban:<role> though the plugin is openkanban; fix it and make the selftest catch the <role> placeholder form too.

## Steps

none

## Done

- [x] size
- [x] build — 3ea0a9d
- [x] review
- [x] tests
- [ ] ship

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on cb4e454)
- Diff: 2 files changed, 3 insertions(+), 3 deletions(-)
- Commits: cb4e454 card-lead: the role skills by their current name
- Open findings: I read the two-line diff myself; no separate reviewer. No open findings.
- Note: branch not rebased on main
- [x] card-lead names the role skills openkanban:<role> — card-lead now says openkanban:<role>, the name the Skill tool accepts
- [x] a selftest fails on any old kanban:<role> name, placeholder included — selftest git was red on card-lead's old placeholder name and is green after the fix

## Retro

- Slowed us: The rename check listed the role names one by one, so the placeholder form slipped through.
- Fix waves: 0
- Open findings at ship: I read the two-line diff myself; no separate reviewer. No open findings.

## Release

The card lead's instructions now name the role skills by their current name, openkanban:<role>. The old kanban:<role> form was left in one place, and a card agent following it would have asked for a skill that no longer exists.
