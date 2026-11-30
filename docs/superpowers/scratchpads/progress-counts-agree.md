# Scratchpad: sometimes i see disreptance on ticket: like this:

## Card
user (asked 2026-11-29): "sometimes i see disreptance on ticket: like this: 8 tasks planned 8 of 14 done Step: 6 Build, task 6 of 8. first of all mutiple tasks number and all these shows differetn". Size: ?.

## Prompt
On the web board, make a card's progress numbers agree: the planned count (N tasks planned), the done count (n of m done) and the step line (Step: 6 Build, task 6 of 8) must all use the same task total and the same completed count, so a card never shows something like 8 planned, 8 of 14 done and task 6 of 8 at once; scope is only how these three figures are computed and shown on the card, with no new features and no redesign; done when a card with 8 planned tasks shows 8 as the total in all three places and the done count and current task number match the real progress.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size (card lead)

## Steps
none

## Plan
pending (card lead sizes)

## Done
- [ ] Size + Accept + plan (card lead)

## In flight
Card lead (opus) dispatched by the run lead.

## Next action
Card lead: size the card; find where each of the three figures comes from.

## Decisions
none yet

## Open findings
none

## Tests
none yet

## External state
none

## Notes
- Run lead's guess, unverified: "n of m done" counts every ## Done line (plan tasks + build/review/tests/ship items); "N tasks planned" counts ## Plan items; "task 6 of 8" is free text in ## Step.

## Release
none

## Ledger
none
