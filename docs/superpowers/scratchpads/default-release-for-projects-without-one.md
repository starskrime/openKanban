# Scratchpad: Default release for projects without one

## Card
user (asked 2026-12-05): "yes add both to the board and run it" (both = the two findings of the v0.46.0 scratch-repo trial). Size: ?. Spec: none. Plan: none.

## Prompt
When a project has no release setting in kanban.json and no scripts/release.sh, board.py ship should not block: after the merge and CHANGELOG commit it runs the project tests, tags v<version> and pushes main and the tag to origin (all approved by the run start under the one security rule); keep the existing release paths unchanged; add a selftest with a local bare origin.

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
- Trial: scratch repo (no scripts/release.sh, release [] in kanban.json): the card went to Blocked 'approve a release command'.
- v0.46.1 fixed the CHANGELOG commit for a new CHANGELOG.md; a repo with no version tags yet is not covered (first version?).

## Release
none
