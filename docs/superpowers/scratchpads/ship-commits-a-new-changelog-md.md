# Scratchpad: Ship commits a new CHANGELOG.md

## Card
user (asked 2026-12-05): "yes add both to the board and run it" (both = the two findings of the v0.46.0 scratch-repo trial). Size: small. Spec: none. Plan: none (one commit).

## Prompt
Fix board.py ship so the CHANGELOG commit works when CHANGELOG.md does not exist yet (git commit -- CHANGELOG.md fails on an untracked file; kanban/ship.py near line 335): stage it before committing; add a selftest that ships in a repo with no CHANGELOG.md.

## Branch
fix/ship-commits-a-new-changelog-md

## Worktree
.claude/worktrees/ship-commits-a-new-changelog-md

## Head
6bda5ad

## Step
7 QA

## Steps
none

## Done
- [x] build — 6bda5ad
- [x] review — 6bda5ad (reviewer + final reviewer: pass, no findings)
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Evidence, Release, retro, then board.py ship with --tests "python3 skills/kanban/board.py selftest parallel".

## Decisions
- my call: Size small, no spec/plan — why: one git add in ship.py plus one selftest block.
- my call: a new CHANGELOG.md starts with "# Changelog" — why: read_text gives "" and the old path would write a file starting with two blank lines.
- my call: test in group parallel (selftest_parallel_ship) — why: it holds all ship tests and the repo() helper.

## Open findings
none (review: git add only stages CHANGELOG.md since ship requires a clean main; gitignored CHANGELOG fails loudly with the half-done message; final review: all Accept items covered, nothing extra beyond the heading my call)

## Tests
- red first: selftest parallel failed with "the CHANGELOG commit failed (error: pathspec 'CHANGELOG.md' did not match any file(s) known to git); half-done" (the trial's failure).
- after fix: `python3 skills/kanban/board.py selftest parallel` -> "board.py: selftest passed (parallel)".

## External state
none

## Notes
- Changed: skills/kanban/kanban/ship.py (git add before the CHANGELOG commit; new file gets a # Changelog heading), skills/kanban/tests/test_parallel.py (repo(changelog=False) and a ship block).
- Trial: scratch repo with no CHANGELOG.md; board.py ship stopped after merge with 'the CHANGELOG commit failed'; ship.py:335 `git commit -q -m ... -- CHANGELOG.md`.

## Release
none
