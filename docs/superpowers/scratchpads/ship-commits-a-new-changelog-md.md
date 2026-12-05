# Scratchpad: Ship commits a new CHANGELOG.md

## Card
user (asked 2026-12-05): "yes add both to the board and run it" (both = the two findings of the v0.46.0 scratch-repo trial). Size: ?. Spec: none. Plan: none.

## Prompt
Fix board.py ship so the CHANGELOG commit works when CHANGELOG.md does not exist yet (git commit -- CHANGELOG.md fails on an untracked file; kanban/ship.py near line 335): stage it before committing; add a selftest that ships in a repo with no CHANGELOG.md.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Size the card and write the Accept line.

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- Trial: scratch repo with no CHANGELOG.md; board.py ship stopped after merge with 'the CHANGELOG commit failed'; ship.py:335 `git commit -q -m ... -- CHANGELOG.md`.

## Release
none
