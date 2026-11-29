# Scratchpad: development process slowed. Somthing go chnaged and no

## Card
user: "development process slowed. Somthing go chnaged and no idea why it becames slow. i need report what and why chnaged ? give in claude artifact. no code chnages" (asked 2026-11-29). Size: small. No spec or plan.

## Prompt
Investigate why the openKanban development process (cards moving through the framework flow) has become slow, and write a report on what changed and why, delivered as a Claude artifact, making no code changes; compare before and after the recent releases (CHANGELOG.md top entries, including v0.23.0's enforced framework steps via board.py step/brief, required step order, and tests run only by the tests role) using evidence from git history, docs/superpowers/cards/*.md stories, and per-card durations, subagent and review counts, and tokens from board.py metrics and board.py tokens; acceptance check: the artifact states what changed, why it slowed development, and backs each claim with before/after numbers, and the repo has no modified files from this task.

## Steps
none

## Branch
none

## Worktree
none

## Head
none

## Step
3 Research

## Done
none

## In flight
research (sonnet): per-card timings and agent counts before/after v0.23.0

## Next action
On the research data: write the report artifact (no code changes).

## Decisions
- my call: Size small, no branch/worktree — the user said "no code chnages"; the only output is a published artifact. Code-path steps (worktree, TDD, tests, review, finishing) do not apply; the card closes to Shipped without a release.
- my call: the lead writes the artifact from the research role's numbers; every claim carries a before/after number.

## Open findings
none

## Tests
none (no code)

## External state
none

## Notes
none

## Release
none

## Ledger
none
