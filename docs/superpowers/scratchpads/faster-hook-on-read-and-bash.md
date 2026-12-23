# Scratchpad: Faster hook on Read and Bash

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The PreToolUse hook adds about 0.1 s to each Read and Bash call; run the heartbeat part async and keep only the guards blocking; measure before and after.

## Branch

feat/faster-hook-on-read-and-bash

## Worktree

.claude/worktrees/faster-hook-on-read-and-bash

## Head

none

## Step

7 Review: report in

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

Fix the findings that are real, in one round; then QA and ship.

## Decisions

none

## Open findings

- Separate read-only review: an import order in hook_main and a wrong shortcut in common_file. Both fixed.
- Verdict: ship.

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
