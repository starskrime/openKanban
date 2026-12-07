# Scratchpad: Context limit: one card agent per phase

## Card
user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
Let a card agent stop at each phase boundary (size, build, review, QA, ship) after writing the scratchpad, and have the Lead dispatch a fresh openkanban:card agent from the scratchpad for the next phase, so each phase starts with empty context; done when a card ships across phase-by-phase agents with the scratchpad as the only handoff.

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
- [ ] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action
Size the card (step 3).

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
Parallel with 3 sibling context-limit cards; they touch hooks.py, the Lead SKILL.md and card-lead SKILL.md, so rebase before ship. The thrash that motivated this: one oversized read made autocompact thrash 3 times.

## Release
none

## Ledger
none
