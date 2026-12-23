# Scratchpad: Effort set by role

## Card line

- **Effort set by role** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/effort-set-by-role.md`. Branch: `feat/effort-set-by-role`.
  Prompt: Set the effort level per role (medium for build, high for review) instead of leaving it to the session.
  Accept: the card agent runs at medium effort and the reviewer at high, whatever the session uses

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Set the effort level per role (medium for build, high for review) instead of leaving it to the session.

## Steps

none

## Done

- [x] size
- [x] build — e5db856
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: the Lead keeps your session's effort

## Open findings

none

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes

Not measured: how this changes quality or cost on a whole card.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on 93761f6)
- Diff: 3 files changed, 3 insertions(+)
- Commits: 93761f6 feat: effort set by role
- Open findings: none
- Note: branch not rebased on main
- [x] the card agent runs at medium effort and the reviewer at high, whatever the session uses — both agent files carry it: `effort: medium` for the card agent, `effort: high` for the reviewer, and a test keeps it so

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: none

## Release

The card agent works at medium effort and the reviewer at high effort, whatever your session is set to.
