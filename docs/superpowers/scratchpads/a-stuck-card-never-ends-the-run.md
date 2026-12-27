# Scratchpad: A stuck card never ends the run

## Card
user: "platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27). Size: ?. Spec and plan: none yet. Card added by the lead from known limits of v0.89.0.

## Prompt
Close the two known ways a run still stops or waits for the user when a card agent fails, both left open by v0.89.0: a card with three stuck verdicts in a `--cards` run gives its slot back once, as after a third limit stop, so the smaller cards start; a second `Autocompact is thrashing` makes the Lead split the card and go on, never Blocked for the user.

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
Read flow.py pick (the slot given back after a third limit stop), reference.md § Limits and the Stuck watch line, SKILL.md Lead rule 12, then size the card.

## Decisions
- my call (lead): reuse the slot-back of the third limit stop, no second mechanism — why: the same event, a card taken out whose work goes on in smaller cards
- my call (lead): only these two; the other two known limits of v0.89.0 stay as they are — why: they are rare and do not wait for the user

## Open findings
none

## Tests
none

## External state
none

## Notes
- Both limits are named in docs/superpowers/cards/ui-checks-have-a-limit-and-waits-cost-one-call.md, Open findings.

## Release
none

## Ledger
none
