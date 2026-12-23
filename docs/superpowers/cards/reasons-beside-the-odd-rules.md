# Scratchpad: Reasons beside the odd rules

## Card line

- **Reasons beside the odd rules** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/reasons-beside-the-odd-rules.md`. Branch: `fix/reasons-beside-the-odd-rules`.
  Prompt: Give each rule that looks arbitrary a short why, so the model applies it correctly in new cases; the 20-sentence limit per role stays.
  Accept: rules that looked arbitrary carry a short why; the limit of 20 rules per role holds

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Give each rule that looks arbitrary a short why, so the model applies it correctly in new cases; the 20-sentence limit per role stays.

## Steps

none

## Done

- [x] size
- [x] build — baabc52
- [x] review
- [x] tests
- [ ] ship

## Decisions



## Open findings

none

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on f6b6653)
- Diff: 3 files changed, 12 insertions(+), 12 deletions(-)
- Commits: f6b6653 fix: reasons beside the odd rules
- Open findings: none
- Note: branch not rebased on main
- [x] rules that looked arbitrary carry a short why — read the card lead, implementer and Lead rules: each rule that looked arbitrary now carries a short why
- [x] the limit of 20 rules per role holds — the limit of 20 rules per role still holds

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

Rules that looked arbitrary now say why in a few words, so the model can apply them sensibly in a new case.
