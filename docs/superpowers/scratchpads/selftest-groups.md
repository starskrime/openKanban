# Scratchpad: Selftest in named groups

## Card
user (asked 2026-11-29): "lets impl 1,3,5 and i am till not thinking this only issues on slownes of development". Size: small. Research: docs/research/2026-11-29-slowness-root-causes.md (item 2). Note (you, 2026-11-29): "we need to update the ruly in the system where it needs to run full test suite only when releasing a version . so it will be action before release"

## Prompt
Split the selftest into named groups (board.py selftest web, for example), so implementers run only their group and the full suite runs once, before ship

## Branch
feat/selftest-groups

## Worktree
.claude/worktrees/selftest-groups

## Head
none

## Step
7 QA

## Steps
none

## Plan
1. 1 implementer (sonnet, TDD): `board.py selftest <group>` runs one named group; `board.py selftest` (no arg) runs all, unchanged for release.sh; `board.py selftest list` names the groups; unknown group exits 2 with the list. Groups follow the test modules; check_* chains that pass state run their setup inside the group. SKILL.md, the 4 flows and base.py help name the group command for implementers and the lead in QA. It runs only the groups it touches plus `selftest list`; no full suite (release.sh runs it).
2. Lead checks the diff; no review agent (my call: no risk trigger — test runner and docs only, release.sh path unchanged).
3. Lead QA: run 2 groups + `selftest list`; ship (release.sh runs the full suite once).

## Done
- [x] Note "full suite only at release" — already shipped in v0.34.0/v0.36.0 (flows fixed 620a994)
- [x] Build: GROUPS/selftest(names)/_run in tests/__init__.py, cli passes args, test_groups.py, SKILL.md+4 flows — 2 commits; group times board 12s web 20s archive 15s gates 10s git 15s locks 7s parallel 17s moves 3s paths 4s tokens <1s
- [x] Lead diff check: full run calls the same 32 checks in the same order (+selftest_groups); docs ok
- [ ] QA: targeted group runs
- [ ] Ship

## In flight
none

## Next action
QA: selftest list, groups tokens+moves+groups on rebased tip; then ship.

## Decisions
- my call: groups = test modules — why: the split already exists on disk; no new taxonomy.
- my call: no separate review — why: no risk trigger; release.sh still calls `selftest` with no argument.

## Open findings
- minor: SKILL.md/flows say "for this plugin, board.py selftest <group>"; other projects see that example (left as is, generic rule kept)

## Tests
none yet

## External state
none

## Notes
- Runner: skills/kanban/tests/__init__.py selftest(); check_00_setup returns shared state used by later check_* calls. CLI: skills/kanban/kanban/cli.py:331 (`args == ["selftest"]`). Help: kanban/base.py:41.
- Lessons for briefs: test the real starting state; list every board state; name the Superpowers skill; measure before promising a speed-up.

## Release
none

## Ledger
none
