# Scratchpad: Idea: Dependency and cross-card ordering

## Card
user (asked 2026-11-28): "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small (proposal's estimate). Idea 13 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md. Note (you, 2026-11-29): "go" — the user released the HOLD on the web board.

## Branch
none

## Worktree
none

## Head
none

## Step
6 Build (lead builds it itself, TDD)

## Steps
none

## Plan
- Size small: one filter in flow.py _pick, one test block in tests/test_parallel.py, a line in SKILL.md step 2 and the card format. Lead builds it itself (TDD, ~20 lines); no review agent: no risk trigger (pick only skips; no new writes to backlog.md).
- Tests: selftest parallel + board groups (pick change can touch real-state tests).
- Ship: board.py ship --tests "<parallel+board groups>".

## Done
- [x] Size + Accept + plan (card lead)
- [ ] Build: After: filter in pick + test + SKILL.md
- [ ] Review (lead checks diff), rebase, QA tests
- [ ] Ship

## In flight
Card lead (opus) dispatched by the run lead.

## Next action
Build in .claude/worktrees/card-dependencies.

## Decisions
- my call: core = `After: <slug or title>` card field (backticks for a title with spaces); pick skips the card until a Shipped entry has that slug or title — why: Idea 13's first bullet, smallest version.
- my call: skipped the same-files conflict warning and web drag-and-drop ordering — why: the idea says WIP is 1 (parallel: 1 here) so conflicts are rare; add later if parallel cards are used.
- my call: an After: naming a card that does not exist keeps the card waiting (pick prints the name it waits on) — why: a typo shows up in pick's output; guessing is worse.
- my call: the HOLD clause was already gone from the card line (the web board removed it); nothing to do.

## Open findings
none

## Tests
none yet

## External state
none

## Notes
none

## Release
none

## Ledger
none
