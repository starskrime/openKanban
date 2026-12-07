# Scratchpad: Context limit: one card agent per phase

## Card
user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt
Let a card agent stop at each phase boundary (size, build, review, QA, ship) after writing the scratchpad, and have the Lead dispatch a fresh openkanban:card agent from the scratchpad for the next phase, so each phase starts with empty context; done when a card ships across phase-by-phase agents with the scratchpad as the only handoff.

## Branch
feat/context-limit-one-card-agent-per-phase

## Worktree
.claude/worktrees/context-limit-one-card-agent-per-phase

## Head
22b2182

## Step
7 Review

## Steps
none

## Done
- [x] size
- [x] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Review: openkanban:reviewer then final-reviewer on git diff main...; then rebase, move qa.

## Decisions
- my call: small, no spec — why: wording in 5 files plus one test assert (researcher).
- my call: edit existing rules, add none — why: card-lead has 19 rules, siblings may add; limit 20.
- my call: phases = size, build, review (review+final review), QA, ship(+retro) — why: the Prompt's list.

## Open findings
none

## Tests
selftest archive: passed; selftest git: passed (build, 22b2182).

## External state
none

## Notes
Parallel with 3 sibling context-limit cards; they touch hooks.py, the Lead SKILL.md and card-lead SKILL.md, so rebase before ship. The thrash that motivated this: one oversized read made autocompact thrash 3 times.

## Release
none

## Ledger
none
