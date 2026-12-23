# Scratchpad: Card state as JSON beside the notes

## Card line

- **Card state as JSON beside the notes** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/card-state-as-json-beside-the-notes.md`. Branch: `feat/card-state-as-json-beside-the-notes`.
  Prompt: Keep a card's phase, tasks and Accept results in a small JSON state that board.py writes, and keep notes in the Markdown scratchpad; cards already in flight keep working.
  Accept: board.py keeps phase, tasks, Accept proofs and the last test run in a JSON file beside the notes; a card in flight without the file keeps working; a proof counts only for the Accept item it names

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Keep a card's phase, tasks and Accept results in a small JSON state that board.py writes, and keep notes in the Markdown scratchpad; cards already in flight keep working.

## Steps

none

## Done

- [x] size
- [x] build — d6e6354
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: the proofs match Accept items by their words, since counting them let one proof stand for another item
- my call: the notes stay in Markdown; the JSON file is removed when the card is archived

## Open findings

Five findings from the separate review, all fixed.

## Tests

python3 skills/kanban/board.py selftest archive -> board.py: selftest passed (archive)

## External state

none

## Notes



## Evidence

- Tests: `python3 skills/kanban/board.py selftest archive` -> board.py: selftest passed (archive) (on 2ce8728)
- Diff: 14 files changed, 231 insertions(+), 35 deletions(-)
- Commits: 2ce8728 feat: card state in a file only the board writes
- Open findings: Five findings from the separate review, all fixed.
- Note: branch not rebased on main
- [x] board.py keeps phase, tasks, Accept proofs and the last test run in a JSON file beside the notes — ran move, task, evidence and reviewed on a sample card: the JSON file held phase, tasks, proofs and test run, each step kept the others' parts, and a failed commit put the file back
- [x] a card in flight without the file keeps working — ran the same card without the file: progress, evidence and the ship check worked from the notes as before
- [x] a proof counts only for the Accept item it names — asked for proof with an Accept item reworded after the proof was written: the ship check named the item that has no proof

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: Five findings from the separate review, all fixed.

## Release

The board now keeps what it relies on (a card's phase, its tasks, the proof for each Accept item and the last test run) in a small file only `board.py` writes, so an agent rewriting its notes cannot lose it. `board.py task` adds and ticks tasks. A proof counts only for the Accept item it names. Cards already in flight keep working.
