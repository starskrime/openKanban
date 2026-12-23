# Scratchpad: QA checks each Accept item for real

## Card line

- **QA checks each Accept item for real** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/qa-checks-each-accept-item-for-real.md`. Branch: `feat/qa-checks-each-accept-item-for-real`.
  Prompt: QA exercises each Accept item in the running product (a browser for UI cards, the real command for CLI cards) and records what it saw, instead of only rerunning tests.
  Accept: board.py evidence refuses a proof that says only that it passed; the refusal names the item and the format, and a described check is written; the QA rule says to use each item as its user would

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

QA exercises each Accept item in the running product (a browser for UI cards, the real command for CLI cards) and records what it saw, instead of only rerunning tests.

## Steps

none

## Done

- [x] size
- [x] build — 037df2a
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: only empty phrases are refused; whether a described check is true is still the agent's word

## Open findings

One finding from the separate review (weak phrases still accepted), fixed.

## Tests

python3 skills/kanban/board.py selftest archive -> board.py: selftest passed (archive)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest archive` -> board.py: selftest passed (archive) (on 8515d20)
- Diff: 4 files changed, 12 insertions(+), 3 deletions(-)
- Commits: 8515d20 feat: QA records what was seen for each Accept item
- Open findings: One finding from the separate review (weak phrases still accepted), fixed.
- Note: branch not rebased on main
- [x] board.py evidence refuses a proof that says only that it passed — ran board.py evidence with `tests pass`, `OK`, `it works`, `12 passed` and an empty proof: each was refused with the item named and the format to use
- [x] the refusal names the item and the format, and a described check is written — ran board.py evidence by hand: the refusal names the item with no proof, and a described check is written to the card
- [x] the QA rule says to use each item as its user would — the card lead's QA rule now says to use the item as its user would, browser or command, and why

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: One finding from the separate review (weak phrases still accepted), fixed.

## Release

QA has to show the feature working. For each Accept item the agent now uses it the way you would and writes down what it saw; `board.py evidence` refuses proofs like "tests pass" or "OK".
