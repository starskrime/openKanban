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
8 Ship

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
- [x] QA: targeted group runs — 3b57495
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
selftest list / nope (exit 2) / tokens moves groups on 3b57495: board.py: selftest passed (groups moves tokens), 3 s

## External state
none

## Notes
- Runner: skills/kanban/tests/__init__.py selftest(); check_00_setup returns shared state used by later check_* calls. CLI: skills/kanban/kanban/cli.py:331 (`args == ["selftest"]`). Help: kanban/base.py:41.
- Lessons for briefs: test the real starting state; list every board state; name the Superpowers skill; measure before promising a speed-up.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest tokens moves groups` -> board.py: selftest passed (groups moves tokens) (on 3b57495)
- Diff: 9 files changed, 121 insertions(+), 52 deletions(-)
- Commits: 3b57495 docs: implementers and QA run only the named test groups; full suite at release; 949b763 selftest: named groups (selftest <group>, selftest list), full run unchanged
- Open findings: - minor: SKILL.md/flows say "for this plugin, board.py selftest <group>"; other projects see that example (left as is, generic rule kept)
- Note: branch not rebased on main
- [x] implementers and the lead run only the named test groups their change touches — board.py selftest <group> / list added (tests/__init__.py GROUPS, cli.py args[1:]); QA ran list, unknown group (exit 2) and tokens+moves+groups in 3 s on 3b57495
- [x] the full suite runs once, in scripts/release.sh before the release commit and tag, and a red run stops the release — release.sh:14 calls selftest with no argument under set -euo pipefail before the tag; the no-argument run calls the same 32 checks in the same order as main plus selftest_groups (lead diff check)
- [x] SKILL.md and the flows say so — SKILL.md Briefs and step 7, flows/{superpowers,plain,speckit,bmad}.md name board.py selftest <group> for implementers and QA, full suite once at release

## Retro

- Slowed us: Nothing slowed us.
- Fix waves: 0
- Open findings at ship: - minor: SKILL.md/flows say "for this plugin, board.py selftest <group>"; other projects see that example (left as is, generic rule kept)

## Release
- `board.py selftest <group>` runs one named test group (board, web, archive, gates, git, locks, parallel, moves, paths, tokens, groups; several at once are fine), `board.py selftest list` names them, and an unknown group exits 2. Plain `board.py selftest` still runs everything, as release.sh does.
- SKILL.md and the flows tell implementers and the lead in QA to run only the groups a change touches; the full suite runs once, at release.

## Ledger
none
