# Scratchpad: One release per run as an option

## Card line

- **One release per run as an option** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/one-release-per-run-as-an-option.md`. Branch: `feat/one-release-per-run-as-an-option`.
  Prompt: A setting groups the cards of one run into one release with one changelog section; the default stays one release per card.
  Accept: with the setting on, a run's cards are tested and merged one by one and go out in one release with one changelog section; the default stays one release per card

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

A setting groups the cards of one run into one release with one changelog section; the default stays one release per card.

## Steps

none

## Done

- [x] size
- [x] build — e0d2ed8
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: a run's release is always a minor version, since a later card of the run may be a feature
- my call: nothing is pushed until `board.py release`, so a red full test run stays on your machine
- my call: `board.py release` refuses to run without a test command

## Open findings

Fourteen findings on this card from two separate reviews; all fixed.

## Tests

python3 skills/kanban/board.py selftest ship -> board.py: selftest passed (ship)

## External state

none

## Notes

Tried only in sample repos, not on a real project's release.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest ship` -> board.py: selftest passed (ship) (on c19becb)
- Diff: 14 files changed, 262 insertions(+), 29 deletions(-)
- Commits: c19becb feat: one release per run as an option
- Open findings: Fourteen findings on this card from two separate reviews; all fixed.
- Note: branch not rebased on main
- [x] with the setting on, a run's cards are tested and merged one by one and go out in one release with one changelog section — shipped two cards with the setting on in a sample repo: each was tested and merged, the changelog had one section with both notes, and one `board.py release` made one tag
- [x] the default stays one release per card — without the setting, ship tagged and released the card as before and `pick` did not mention a release, also when the project's release makes no tag

## Retro

- Slowed us: a second reviewer found a double release the first had missed
- Fix waves: 0
- Open findings at ship: Fourteen findings on this card from two separate reviews; all fixed.

## Release

A new setting, `release_per: "run"`, makes one release for a whole run: each card is still tested and merged on its own, and one version with one changelog section goes out when the run's cards are done (`board.py release`). The default stays one release per card. It is on the setup page as "One release per run".
