# Scratchpad: Default release for projects without one

## Card
user (asked 2026-12-05): "yes add both to the board and run it" (both = the two findings of the v0.46.0 scratch-repo trial). Size: small. Spec: none. Plan: none (small card).

## Prompt
When a project has no release setting in kanban.json and no scripts/release.sh, board.py ship should not block: after the merge and CHANGELOG commit it runs the project tests, tags v<version> and pushes main and the tag to origin (all approved by the run start under the one security rule); keep the existing release paths unchanged; add a selftest with a local bare origin.

## Branch
feat/default-release-for-projects-without-one

## Worktree
.claude/worktrees/default-release-for-projects-without-one

## Head
2ea061c

## Step
7 Review

## Steps
none

## Done
- [x] build — 2ea061c
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Review the branch diff (reviewer, then final reviewer).

## Decisions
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

## Release
none
