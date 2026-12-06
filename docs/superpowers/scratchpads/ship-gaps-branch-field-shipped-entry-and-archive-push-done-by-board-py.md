# Scratchpad: Ship gaps: Branch field, Shipped entry and archive push done by board.py

## Card
user: "add and start (the three ship gaps from the last run: Branch: field, Shipped entry, unpushed archive commit)" Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt
Close the three manual steps every ship needed in the last run: a board.py command (or isolate step) writes the card's Branch: field so ship never needs a hand edit; board.py ship writes the card's Shipped entry (title, version, date, one-line summary from the story's Release, Story link) and removes the card from QA; the archive commit is pushed with main so main matches origin after ship; the Lead and card-lead rules drop the hand steps; done when a test ship of a card with no hand edits ends with the card in Shipped, main equal to origin, and the tag on origin.

## Branch
feat/ship-gaps-branch-field-shipped-entry-and-archive-push-done-by-board-py

## Worktree
.claude/worktrees/ship-gaps-branch-field-shipped-entry-and-archive-push-done-by-board-py

## Head
86c17ec

## Step
6 Review

## Steps
none

## Done
- [x] size
- [x] build
- [x] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Rebase, targeted tests, evidence, Release, retro, move to QA, ship.

## Decisions
- Branch: written by board.py move when the card has none, from the scratchpad ## Branch (if the branch exists in git); every card reaches QA via move.
- Shipped entry and archive push live in ship.py _ship_archive; a failed archive push only warns (release is already out).
- Out of scope: ship ignoring the other card's dirty scratchpad or kanban.json (my call; separate card if it recurs).

## Open findings
- skills/kanban/kanban/ship.py:_shipped_entry: a new entry on a non-empty Shipped list gets a blank line before the older entries (body starts with \n), splitting the list (fixed in a387da3); fix: entry + "\n" + body.lstrip("\n"), test the entries are adjacent lines.
- Reviewer verdict: otherwise meets the 3 Accept items; Lead/card-lead rules have no hand step left; moves, parallel green.
- Final review: pass, no new findings; all 3 Accept items tested (test_moves Branch loop, test_parallel Shipped entry, one list, origin main == main); the tag reaches origin via the release push (ship.py default release pushes main and the tag atomically); nothing removed but replaced doc lines.

## Tests
board.py selftest moves, parallel, archive, gates, git: passed (86c17ec).

## External state
none

## Notes
- The user said add and start on 2026-12-05 to the Lead's proposal; the three gaps seen on every ship of 2026-12-05: (1) no board.py command writes the card's Branch: field, card agents hand-edited it; (2) board.py ship leaves the Shipped entry to the Lead (ship.py ship docstring), so the card stayed in QA until the Lead wrote it by hand: title — vX (date): summary. Story: link; (3) ship's archive commit is made after the release push, so main is one commit ahead of origin after ship (ship.py _ship_archive).
- Also seen with 2 cards in flight (2026-12-05): ship refuses on an unclean main when the other card's scratchpad (edited on disk in the main checkout between checkpoints) or the user's web Configuration save (.claude/kanban.json) is uncommitted. Consider letting ship ignore or commit those paths; my call left to you.
- Also seen: a card agent read Board: pausing as paused and stopped mid-build; consider one clear line in card-lead SKILL.md (pausing = finish this card).
- Card Ask to start a newly added card runs in parallel; it touches intake (SKILL.md, reference.md § Intake) and the web board.

## Release
none

## Ledger
none
