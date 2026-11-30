# Scratchpad: Prune the selftest

## Card
user (asked 2026-11-29): "no full suite will run in QA only that is step before release a version. also 1000 test cases is wrong i do no think system has that much feature to test to test cases is just a trash". Size: project. Spec/plan docs: none (my call: the audit doc is the plan; see Decisions).

## Branch
feat/prune-selftest

## Worktree
.claude/worktrees/prune-selftest

## Head
none

## Step
6 Build, audit+prune agent running

## Steps
none

## Plan
1. Lead: verify part 1 (no full suite in QA) already holds since v0.34.0: SKILL.md step 7, flows, release.sh:14. Fix wording only if a flow still says to run the full suite in QA.
2. 1 implementer (sonnet; merged audit+prune into one agent, my call: fewer agents, audit doc stays the reviewable list): audit the 11 test modules (skills/kanban/tests/, 5,296 lines, ~1,370 asserts), write `docs/research/2026-11-29-selftest-audit.md`: per check keep/drop with a one-line reason (duplicate, tests a removed feature, tests the harness, trivial/implementation detail), plus the list of board.py commands and hook paths so each keeps at least one test. Why an agent: reading 5k lines does not belong in the lead's context.
3. 1 implementer (sonnet) in the worktree: apply the drops, keep the runner working, run `board.py selftest` once at the end (the pruned suite is this change's own targeted test).
4. 1 review (final_review, opus): risk trigger = change over 300 lines that removes coverage; checks each drop against the audit and the Accept items.
5. Lead: rebase, QA run of the pruned selftest once, ship.

## Done
- [x] Verify part 1: all 4 flows still ran the full test command in QA; fixed to targeted tests — 620a994
- [ ] Audit doc: keep/drop per check
- [ ] Prune tests per audit; selftest green
- [ ] Review (final_review) and at most one fix round
- [ ] Rebase, QA selftest run
- [ ] Ship

## In flight
Audit+prune implementer (sonnet) in the worktree: writes docs/research/2026-11-29-selftest-audit.md, deletes checks, runs selftest once.

## Next action
Wait for the audit+prune agent (sonnet, dispatched 2026-11-29), check its diff, then final_review.

## Decisions
- my call: no separate spec/plan docs; the research audit doc is the plan — why: the work is one deletion pass over one test package, the audit lists each change.
- my call: the pruned selftest runs in build and once in QA — why: on a test-only change the suite itself is the targeted test; this does not break "full suite only at release" in spirit.
- my call: target is quality, not a number — every remaining check guards a real behaviour; no fixed % cut.

## Open findings
none

## Tests
none yet

## External state
none

## Notes
- Runner: skills/kanban/tests/__init__.py:15 selftest(), called from kanban/cli.py:331.
- release.sh:14 runs `python3 skills/kanban/board.py selftest`.
- Next card "Selftest in named groups" builds on this one; do not add groups here.
- Lessons to paste in briefs: list every board state and test the header control in each; test the real starting state, not only a clean fixture; name the Superpowers skill in every brief; measure before promising a speed-up.

## Release
none

## Ledger
none
