# Scratchpad: One session per card

## Card
user (asked 2026-11-29): "lets impl 1,3,5 and i am till not thinking this only issues on slownes of development". Size: ? (sizing). Research: docs/research/2026-11-29-slowness-root-causes.md (item 1: lead 1.07 B tokens = 71%, ~455k cached tokens per turn, 2,345 turns).

## Prompt
One session per card. The scratchpad already carries everything, so a fresh session per card cuts the lead's 455k-token turns to a small fraction

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size (research: Claude Code facts)

## Steps
none

## Plan
pending research

## Done
- [ ] Research: how a fresh context per card can work in Claude Code (claude-code-guide agent)
- [ ] Size + Accept + plan

## In flight
claude-code-guide agent: facts on self-clear, nested subagents, headless `claude -p` with plugin slash commands.

## Next action
Read the research reply; size the card.

## Decisions
none yet

## Open findings
none

## Tests
none yet

## External state
none

## Notes
- Existing: a hook puts the scratchpad back after compaction; `/kanban resume` resumes from the scratchpad.

## Release
none

## Ledger
none
