# Scratchpad: Hide the ponytail board from the chat

## Card
user (asked 2026-11-28): "hide ponytail board from chat". Size: ?.

## Prompt
Hide the ponytail band (ponytail v5.3.3 draws a row above the chat prompt with level, model, cost, turns, tests and a Board button, from its hooks/band/register.tsx) from the area above the chat prompt for this user, and nothing else. Do not edit the ponytail plugin's files. Prefer a ponytail setting (its userConfig options) if one turns the band off; else a small user-level mod with an AbovePromptList ui.render hook that leaves out only the ponytail row. Do not ship this inside openKanban (it would hide ponytail for every openKanban user). Keep openKanban's own band and the /kanban-board toggle. Check: in a fresh session only the kanban band shows above the prompt, and ponytail stays installed and working.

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
Card lead: size the card.

## Decisions
- my call (run lead): run this card through a card lead (v0.38.0 design) — why: dogfood the new flow and keep the run lead's context small.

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
