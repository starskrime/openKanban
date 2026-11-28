# Scratchpad: Hooks misfire in projects without a board

## Card
user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, findings 1 and 2. Size: small. Spec/plan: none (small).

## Prompt
Fix hook misfires in projects without a board: make uses_board() read only the top part before the first heading, as Board() does, have init() call it, and return early in the title hook when it is false. Case: a plain backlog.md with a Board: line under a heading blocks every Agent call with exit 2, and one with Doing but no Board line renames the session. Also make recall print nothing and exit 0 when there is no board. Smallest fix, stdlib only, selftest cases in board.py selftest for each, and each must fail if the fix breaks.

## Branch
fix/hooks-no-board

## Worktree
.claude/worktrees/hooks-no-board

## Head
ff8d375

## Step
7 Review (task review + final review in parallel)

## Done
- failing tests (tests role) + fix ff8d375 — why: one board rule (top part only) in uses_board/init; title and recall silent without a board. selftest passed.

## In flight
none

## Next action
In flight: task review (sonnet) + final review (opus). Then fixes, tests validation, ship v0.4.1.

## Decisions
- my call: Size small (a few lines in board.py: uses_board, init, title and recall branches of main).
- my call: branch name fix/<slug> (feature-branch card convention, ahead of that card).
- my call: release as v0.4.1 (patch) with scripts/release.sh.

## Open findings
none

## Tests
selftest passed on ff8d375 (worktree)

## External state
v0.4.0 released. User's web board server runs from the main checkout's board.py (port 61560).

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release
none yet

## Ledger
none
