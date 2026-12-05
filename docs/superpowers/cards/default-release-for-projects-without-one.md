# Scratchpad: Default release for projects without one

## Card line

- **Default release for projects without one** (asked 2026-12-05) — user: "yes add both to the board and run it". Size: small. Phase: ship. Branch: feat/default-release-for-projects-without-one. Scratchpad: `docs/superpowers/scratchpads/default-release-for-projects-without-one.md`.
  Prompt: When a project has no release setting in kanban.json and no scripts/release.sh, board.py ship should not block: after the merge and CHANGELOG commit it runs the project tests, tags v<version> and pushes main and the tag to origin (all approved by the run start under the one security rule); keep the existing release paths unchanged; add a selftest with a local bare origin; found by the v0.46.0 scratch-repo trial where the card went to Blocked.
  Accept: with no release command and no scripts/release.sh, ship runs the config tests, tags v<version> and pushes main and the tag to origin; a repo with no v* tags ships its first version; the release command and scripts/release.sh paths are unchanged.

## Card

user (asked 2026-12-05): "yes add both to the board and run it" (both = the two findings of the v0.46.0 scratch-repo trial). Size: small. Spec: none. Plan: none (small card).

## Prompt

When a project has no release setting in kanban.json and no scripts/release.sh, board.py ship should not block: after the merge and CHANGELOG commit it runs the project tests, tags v<version> and pushes main and the tag to origin (all approved by the run start under the one security rule); keep the existing release paths unchanged; add a selftest with a local bare origin.

## Steps

none

## Done

- [x] build — 2ea061c
- [x] review — 60ba4d2 (reviewer: 1 medium, no origin remote, fixed in 60ba4d2 and tested; final reviewer: pass, no findings)
- [x] tests — 60ba4d2: board.py selftest parallel -> selftest passed (parallel)
- [ ] ship

## Decisions

- my call: no origin remote -> tag only and print "nothing pushed" — why: a scratch repo has nowhere to push; failing there would block the card again.
- my call: hint after a failed default release says "tag and push by hand" instead of scripts/release.sh — why: that script does not exist on this path.
- my call: Size small, no spec — why: one branch in ship.py (the else that stop()s today) plus a selftest case and one SKILL.md line.
- my call: the Blocked came from ship.py's stop("there is no scripts/release.sh and no --release command") after the merge, which the card agent read as needing approval; fix at that source — why: the code is what refuses.
- my call: default release = config tests (if set) in root, `git tag -a v<version>`, `git push --atomic origin <main> refs/tags/v<version>` — why: the card's words; atomic keeps main and tag together.
- my call: first version needs no code: ship_version already uses 0.0.0 with no tags -> 0.1.0; the selftest proves it — why: ship_version reads tags or 0.0.0.

## Open findings

none

## Tests

- red first: selftest_parallel_ship failed with "there is no scripts/release.sh and no --release command; half-done" (the trial's error); green after the fix.

## External state

none

## Notes

- Trial: scratch repo (no scripts/release.sh, release [] in kanban.json): the card went to Blocked 'approve a release command'.
- v0.46.1 fixed the CHANGELOG commit for a new CHANGELOG.md; a repo with no version tags yet is not covered (first version?).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest parallel` -> board.py: selftest passed (parallel) (on 60ba4d2)
- Diff: 4 files changed, 35 insertions(+), 6 deletions(-)
- Commits: 60ba4d2 ship: default release tags without pushing when there is no origin; 20cd000 ship: default release (config tests, tag, push) when no release is set up
- Open findings: none
- Note: branch not rebased on main
- [x] with no release command and no scripts/release.sh, ship runs the config tests, tags v<version> and pushes main and the tag to origin — selftest_parallel_ship: config tests ran on the tagged CHANGELOG commit; v0.1.0 and main are on the bare origin
- [x] a repo with no v* tags ships its first version — same case deletes v0.28.0 and has no CHANGELOG; ships as v0.1.0
- [x] the release command and scripts/release.sh paths are unchanged — those branches untouched in ship.py; all existing --release cases in selftest_parallel_ship pass

## Retro

- Slowed us: The trial's Blocked came from ship.py's own stop() after the merge, not from SKILL text; a scratch repo may also lack an origin remote.
- Fix waves: 0
- Open findings at ship: none

## Release

- `board.py ship` no longer stops when a project has no release command and no scripts/release.sh: it runs the config tests, tags v<version> and pushes main and the tag to origin (tag only when there is no origin).
