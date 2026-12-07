# Scratchpad: Context limit: auto-restart on autocompact thrash

## Card
user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: ?. Spec and plan: none yet.

## Prompt
When a card agent's notification says it failed with Autocompact is thrashing, the Lead dispatches a fresh card agent from the scratchpad with a stricter brief (line ranges, tail output); on a second failure it splits the card or sends it to Blocked; fits Lead rule 12; done when the rule and brief text exist and a test covers the brief.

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
