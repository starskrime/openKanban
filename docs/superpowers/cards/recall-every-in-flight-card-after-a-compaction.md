# Scratchpad: Recall every in-flight card after a compaction

## Card line

- **Recall every in-flight card after a compaction** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/recall-every-in-flight-card-after-a-compaction.md`. Branch: `feat/recall-every-in-flight-card-after-a-compaction`.
  Prompt: board.py recall restores only the first in-flight card; give one short line per in-flight card (title, slug, column, phase, next action, scratchpad path) instead of one whole scratchpad.
  Accept: after a compaction every in-flight card comes back as one short line with title, slug, column, phase, next action and scratchpad path; the text stays short however long the scratchpads are; a card without a scratchpad is still listed

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

board.py recall restores only the first in-flight card; give one short line per in-flight card (title, slug, column, phase, next action, scratchpad path) instead of one whole scratchpad.

## Steps

none

## Done

- [x] size
- [x] build — 643ed48
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: the lead gets the path, not the scratchpad, because it only reads card reports

## Open findings

I read the diff myself; no separate reviewer. No open findings.

## Tests

python3 skills/kanban/board.py selftest parallel & a=$!; python3 skills/kanban/board.py selftest board & b=$!; wait $a && wait $b -> board.py: selftest passed (parallel); board.py: selftest passed (board)

## External state

none

## Notes

none

## Evidence

- Tests: `python3 skills/kanban/board.py selftest parallel & a=$!; python3 skills/kanban/board.py selftest board & b=$!; wait $a && wait $b` -> board.py: selftest passed (parallel); board.py: selftest passed (board) (on 683fb93)
- Diff: 4 files changed, 40 insertions(+), 12 deletions(-)
- Commits: 683fb93 Recall every in-flight card after a compaction
- Open findings: I read the diff myself; no separate reviewer. No open findings.
- Note: branch not rebased on main
- [x] after a compaction every in-flight card comes back as one short line with title, slug, column, phase, next action and scratchpad path — selftest parallel: three cards in three columns give three lines with title, slug, column, phase, next action and path
- [x] the text stays short however long the scratchpads are — selftest parallel: two scratchpads of 15,000 characters give a recall under 1,200 in all; before, it was 15,195 for one card
- [x] a card without a scratchpad is still listed — selftest parallel: the card without a scratchpad is listed and says so

## Retro

- Slowed us: recall was written when only one card could be in flight and was never revisited when parallel came.
- Fix waves: 0
- Open findings at ship: I read the diff myself; no separate reviewer. No open findings.

## Release

After a compaction your session remembers every card in flight. It used to get back only the first card, with that card's whole scratchpad. It now gets one short line per card: title, column, phase, next action and where its scratchpad is.
