# Scratchpad: Lead and card instructions apart

## Card line

- **Lead and card instructions apart** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/lead-and-card-instructions-apart.md`. Branch: `feat/lead-and-card-instructions-apart`.
  Prompt: A card agent is pointed at about 6k tokens of plugin text, Lead-only parts included; give each phase only the steps it needs, and measure the saving.
  Accept: a card agent and the Lead are each sent only their own instructions, counted before and after; no step a card needs is lost

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

A card agent is pointed at about 6k tokens of plugin text, Lead-only parts included; give each phase only the steps it needs, and measure the saving.

## Steps

none

## Done

- [x] size
- [x] build — 001ad00
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: one new file, `card.md`, instead of one per step

## Open findings

Three findings from the separate review, fixed.

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on 62c5536)
- Diff: 11 files changed, 111 insertions(+), 109 deletions(-)
- Commits: 62c5536 feat: the Lead and the card agent get their own instructions
- Open findings: Three findings from the separate review, fixed.
- Note: branch not rebased on main
- [x] a card agent and the Lead are each sent only their own instructions, counted before and after — counted what each one is sent: a card agent 11.2k characters instead of 22.7k, the Lead 13.4k instead of 17.9k
- [x] no step a card needs is lost — every step a card agent needs is in card.md, and the flows and briefs point to it

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: Three findings from the separate review, fixed.

## Release

The Lead and the card agent each get only their own instructions. A card agent is now sent about half as much text as before.
