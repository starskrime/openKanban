# Scratchpad: Shipped history in its own file

## Card line

- **Shipped history in its own file** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/shipped-history-in-its-own-file.md`. Branch: `feat/shipped-history-in-its-own-file`.
  Prompt: 89% of backlog.md is Shipped history the Lead reads each run; move Shipped to its own file with a safe one-time migration, and keep the web board, metrics, ship, archive, After and follow-up working.
  Accept: a ship moves shipped entries beyond the newest 8 word for word into docs/superpowers/shipped.md in one commit; the web board, metrics, After, follow-ups and title checks still see all of them; backlog.md stays short from then on

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

89% of backlog.md is Shipped history the Lead reads each run; move Shipped to its own file with a safe one-time migration, and keep the web board, metrics, ship, archive, After and follow-up working.

## Steps

none

## Done

- [x] size
- [x] build — 9500b37
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: the loader joins both files, so no reader had to change
- my call: the move happens at the next ship, so there is no separate migration to run

## Open findings

One review by a separate agent: 3 findings, all fixed with a test each (an unreadable shipped.md was overwritten, hand-added text in it was dropped, details under an entry were left behind). The fixes were checked by tests, not by a second review.

## Tests

python3 skills/kanban/board.py selftest ship & a=$!; python3 skills/kanban/board.py selftest web gates scrum & b=$!; wait $a && wait $b -> board.py: selftest passed (ship); board.py: selftest passed (gates scrum web)

## External state

none

## Notes

Entries written by hand in another format stay in backlog.md. The ship tests now have their own selftest group.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest ship & a=$!; python3 skills/kanban/board.py selftest web gates scrum & b=$!; wait $a && wait $b` -> board.py: selftest passed (ship); board.py: selftest passed (gates scrum web) (on f1290cd)
- Diff: 7 files changed, 102 insertions(+), 12 deletions(-)
- Commits: f1290cd Shipped history in its own file
- Open findings: One review by a separate agent: 3 findings, all fixed with a test each (an unreadable shipped.md was overwritten, hand-added text in it was dropped, details under an entry were left behind). The fixes were checked by tests, not by a second review.
- Note: branch not rebased on main
- [x] a ship moves shipped entries beyond the newest 8 word for word into docs/superpowers/shipped.md in one commit — selftest ship: 20 old entries plus one new; the 8 newest stay, the other 13 move word for word in the archive commit
- [x] the web board, metrics, After, follow-ups and title checks still see all of them — selftest ship: title check, After, follow-up and metrics all still find moved entries; on a copy of this board all 83 entries read back the same
- [x] backlog.md stays short from then on — on a copy of this board backlog.md went from 46,579 to 21,136 characters, and each later ship keeps 8 entries

## Retro

- Slowed us: My tests used only the lines board.py writes itself; the reviewer tried hand-edited files and found all three losses.
- Fix waves: 0
- Open findings at ship: One review by a separate agent: 3 findings, all fixed with a test each (an unreadable shipped.md was overwritten, hand-added text in it was dropped, details under an entry were left behind). The fixes were checked by tests, not by a second review.
Lesson candidate: When code rewrites a file a person may edit, test it with hand-added lines and with an unreadable file.

## Release

backlog.md stays short: it keeps the 8 newest shipped cards, and each ship moves older ones, word for word, to docs/superpowers/shipped.md. The web board, metrics, follow-ups and `After` still see the whole history. Your session reads backlog.md on every run, so on this project's board that is about half as much to read. Nothing to do on your side: the first ship after the update moves the old entries.
