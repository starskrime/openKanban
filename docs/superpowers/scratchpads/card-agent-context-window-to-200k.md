# Scratchpad: Card agent context window to 200k

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Raise autoCompactWindow in agents/card.md from 100000 (the minimum allowed) to 200000, because card agents start near 39k, compact near 66k and restart near 53k (65 compactions in 14 agents); keep README true; done when a selftest keeps the window at 200000 or more.

## Branch

feat/card-agent-context-window-to-200k

## Worktree

.claude/worktrees/card-agent-context-window-to-200k

## Head

none

## Step

6 Build

## Steps

none

## Done

- [x] size
- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## In flight

none

## Next action

Build in the worktree, test first.

## Decisions

none

## Open findings

none

## Tests

none

## External state

none

## Notes

none

## Release

none

## Ledger

none
