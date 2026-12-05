# Scratchpad: Ship commits a new CHANGELOG.md

## Card line

- **Ship commits a new CHANGELOG.md** (asked 2026-12-05) — user: "yes add both to the board and run it". Size: small. Phase: build. Branch: fix/ship-commits-a-new-changelog-md. Scratchpad: `docs/superpowers/scratchpads/ship-commits-a-new-changelog-md.md`.
  Prompt: Fix board.py ship so the CHANGELOG commit works when CHANGELOG.md does not exist yet (git commit -- CHANGELOG.md fails on an untracked file; kanban/ship.py near line 335): stage it before committing; add a selftest that ships in a repo with no CHANGELOG.md; found by the v0.46.0 scratch-repo trial.
  Accept: ship in a repo with no CHANGELOG.md succeeds and commits a new CHANGELOG.md; the new file starts with a # Changelog heading and holds the release section; selftest parallel covers it and passes.

## Card

user (asked 2026-12-05): "yes add both to the board and run it" (both = the two findings of the v0.46.0 scratch-repo trial). Size: small. Spec: none. Plan: none (one commit).

## Prompt

Fix board.py ship so the CHANGELOG commit works when CHANGELOG.md does not exist yet (git commit -- CHANGELOG.md fails on an untracked file; kanban/ship.py near line 335): stage it before committing; add a selftest that ships in a repo with no CHANGELOG.md.

## Steps

none

## Done

- [x] build — 6bda5ad
- [x] review — 6bda5ad (reviewer + final reviewer: pass, no findings)
- [x] tests — selftest parallel passed on 6bda5ad
- [ ] ship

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest parallel` -> board.py: selftest passed (parallel) (on 6bda5ad)
- Diff: 2 files changed, 13 insertions(+), 5 deletions(-)
- Commits: 6bda5ad fix(ship): stage a new CHANGELOG.md before its commit
- Open findings: none (review: git add only stages CHANGELOG.md since ship requires a clean main; gitignored CHANGELOG fails loudly with the half-done message; final review: all Accept items covered, nothing extra beyond the heading my call)
- Note: branch not rebased on main
- [x] ship in a repo with no CHANGELOG.md succeeds and commits a new CHANGELOG.md — selftest_parallel_ship no-CHANGELOG block: Shipped ann as v0.29.0, ls-files finds CHANGELOG.md, status clean
- [x] the new file starts with a # Changelog heading and holds the release section — same block asserts startswith # Changelog then ## [0.29.0] and the Release bullet
- [x] selftest parallel covers it and passes — red before the fix (pathspec did not match), green after: board.py: selftest passed (parallel)

## Retro

- Slowed us: Trial in a scratch repo found the bug; red test reproduced the exact pathspec error at once, so the fix was one git add.
- Fix waves: 0
- Open findings at ship: none (review: git add only stages CHANGELOG.md since ship requires a clean main; gitignored CHANGELOG fails loudly with the half-done message; final review: all Accept items covered, nothing extra beyond the heading my call)
Lesson candidate: Ship paths that write a file must git add it before a pathspec commit, since the file may be new.

## Release

board.py ship now creates and commits CHANGELOG.md in a repo that has none, instead of stopping half-done after the merge.
