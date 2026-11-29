# Scratchpad: Idea: Evidence report at ship

## Card
user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Released by the user with Note: go. Size: small. Spec: Idea 2 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md (Adds: `## Release` gains an Evidence block: test command, result and commit, acceptance criteria each ticked with the check that proved it, diff stat, open findings left. Shown on the shipped card. Risks: must come from command output, not memory; keep to ~10 lines.)

## Branch
feat/evidence-report

## Worktree
.claude/worktrees/evidence-report

## Head
none yet

## Step
6 Build

## Done
none

## In flight
none

## Next action
Implementer: board.py evidence + flows + archive + modal section, selftest cases.

## Decisions
- my call: new `board.py evidence <slug> --tests "<command>" --result "<last line>" [--check "<criterion> :: <proof>"]...` writes a `## Evidence` block (about 12 lines max) into the scratchpad before `## Release` (replacing an older one), built from command output only: tests command + result + rebased sha (git rev-parse of the branch), diff stat vs the merge-base with main (git diff --shortstat), commits (git log --oneline base..branch, max 8 then "+N more"), open findings copied from the scratchpad's `## Open findings` (none if empty), checks as `- [x] <criterion> — <proof>` — why: proof from commands, not memory; the lead cannot invent the numbers.
- my call: `board.py archive` keeps `## Evidence` in the archived story; the web modal shows it for Shipped cards in the facts column (add it to the sections the card API returns if it filters by heading).
- my call: the flows' Ship step (skills/kanban/flows/*.md and SKILL.md step 8 outline) gains one line: after the tests pass on the rebased sha, run `board.py evidence …` before merging.
- my call: no acceptance-criteria system (that is Idea 1, on HOLD); checks come from the card's Prompt Done-when sentence or are omitted.
- my call: release v0.15.0.

## Open findings
none

## Tests
selftest gets cases for evidence (git fixture: branch with 2 commits; block content; replace on rerun; findings copied; archive keeps it).

## External state
v0.14.0 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Release
none yet

## Ledger
none
