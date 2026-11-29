# Scratchpad: Idea: Evidence report at ship

## Card line

- **Idea: Evidence report at ship** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: build. Branch: feat/evidence-report. Scratchpad: `docs/superpowers/scratchpads/evidence-report.md`. Idea 2 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Note (you, 2026-11-28): go

## Card

user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Released by the user with Note: go. Size: small. Spec: Idea 2 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md (Adds: `## Release` gains an Evidence block: test command, result and commit, acceptance criteria each ticked with the check that proved it, diff stat, open findings left. Shown on the shipped card. Risks: must come from command output, not memory; keep to ~10 lines.)

## Done

- evidence command, archive, modal, flows — c486910 — why: Idea 2, released by the user with go.
- fix wave — 10f86c2 — why: final review: rerun after merge wiped evidence; main was hard-coded; more selftest cases.

## Decisions

- my call: new `board.py evidence <slug> --tests "<command>" --result "<last line>" [--check "<criterion> :: <proof>"]...` writes a `## Evidence` block (about 12 lines max) into the scratchpad before `## Release` (replacing an older one), built from command output only: tests command + result + rebased sha (git rev-parse of the branch), diff stat vs the merge-base with main (git diff --shortstat), commits (git log --oneline base..branch, max 8 then "+N more"), open findings copied from the scratchpad's `## Open findings` (none if empty), checks as `- [x] <criterion> — <proof>` — why: proof from commands, not memory; the lead cannot invent the numbers.
- my call: `board.py archive` keeps `## Evidence` in the archived story; the web modal shows it for Shipped cards in the facts column (add it to the sections the card API returns if it filters by heading).
- my call: the flows' Ship step (skills/kanban/flows/*.md and SKILL.md step 8 outline) gains one line: after the tests pass on the rebased sha, run `board.py evidence …` before merging.
- my call: no acceptance-criteria system (that is Idea 1, on HOLD); checks come from the card's Prompt Done-when sentence or are omitted.
- my call: release v0.15.0.

## Open findings

none

## Tests

Tests passed: selftest, node --check, claude plugin test (12/12) on 10f86c2 (rebased).

## External state

v0.14.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check skills/kanban/web/board.js; claude plugin test .` -> board.py: selftest passed; 12 tests 0 fail (on 10f86c2)
- Diff: 9 files changed, 139 insertions(+), 12 deletions(-)
- Commits: 10f86c2 fix: evidence refuses after merge, finds the default branch; c486910 feat: evidence block at ship
- Open findings: none
- [x] evidence block written from command output at ship — this block, by board.py evidence on the rebased branch
- [x] shown on the shipped card — modal Evidence section (er-modal.png browser check)

## Release

v0.15.0 (2026-11-28): c486910..10f86c2. scripts/release.sh 0.15.0.
