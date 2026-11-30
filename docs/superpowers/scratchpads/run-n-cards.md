# Scratchpad: Run only N cards

## Card
user (asked 2026-11-30): "I want ro have option to resume only N number ticket . I can have start button ticket which will run only that ticket or i can have commnds /kanban resume 2 which means run 2 tickets only". Size: ?.

## Prompt
Let the user limit how many cards a kanban run takes: add a per-card Start button on the web board that runs only that one card, and add a `/kanban resume <N>` command that runs N cards and then stops, instead of running until the backlog is empty or on HOLD; keep the existing `/kanban start`, `resume` and whole-board Start button behavior unchanged, and check that Start on a card runs only that card, and that `/kanban resume 2` runs exactly 2 cards and then stops.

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
Card lead: find what exists (resume <slug> partial pause, web per-card release/start, board.py pause/pick) and size.

## Decisions
- my call (run lead): user typed this in chat, not via /kanban backlog add; carded verbatim and started since the board was idle and the user asked for the feature.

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
