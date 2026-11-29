# Scratchpad: i do not see QA and ready for

## Card
user: "i do not see QA and ready for review columns in kanban board where already existing agents will pick and work" (asked 2026-11-28). Size: ?. Spec: none yet. Plan: none yet.

## Prompt
The web board shows Ready for review and QA columns; a card moves into them as its work reaches review and testing, and the existing agents (review and final_review roles for Ready for review, tests role for QA) pick cards from those columns and work them. Scope: the columns on the web board and in backlog.md and board.py status; a card moves Doing, Ready for review, QA, Shipped, and goes back to Doing on findings. Keep the WIP limit of 1 meaningful by counting one card in flight across Doing, Ready for review and QA; existing boards and stories still load and work; Blocked and pause still work. Done when a card visibly passes through both new columns, the matching agent picks it up there, a finding returns it to Doing, and an old backlog.md still opens.

## Steps
none

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Done
none

## In flight
research (sonnet): map board.py sections/columns, status, pick, gate, archive, web board columns, hooks; drift check

## Next action
On the research report: size (expect project), then brainstorming spec.

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- Card "also i want to have ability to setup (parallel N)" is later in Backlog; this card keeps WIP 1 across the three columns.

## Release
none

## Ledger
none
