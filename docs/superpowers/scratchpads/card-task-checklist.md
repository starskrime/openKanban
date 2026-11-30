# Scratchpad: when ticket has multiple tasks it should create

## Card
user (asked 2026-11-28): "when ticket has multiple tasks it should create them in ticket and mark them accordingly during the process". Size: ?.

## Prompt
A card whose work splits into tasks shows them as a checklist on the card: plan tasks for projects, build steps for small cards; each task is pending, in progress or done, ticked by the lead as it finishes; the tile shows n of m and the modal lists the tasks. The repo stays the source of truth (scratchpad or card), updated only by board.py, never hand-edited; cards without tasks are unchanged. Done when finishing one task on a multi-task card changes the tile and the modal from the repo file alone.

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
Card lead (orchestrator model) dispatched by the run lead.

## Next action
Card lead: size the card; first check what already exists (the scratchpad Done live checklist, the web tile/modal).

## Decisions
- my call (run lead): run this card through a card lead — why: v0.38.0 design.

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
