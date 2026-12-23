# Scratchpad: Wake the Lead only for a stuck card

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Replace the Lead's watch check every few minutes, which re-reads its whole context, with a background watcher that speaks only when a card is stuck.

## Branch

feat/wake-the-lead-only-for-a-stuck-card

## Worktree

.claude/worktrees/wake-the-lead-only-for-a-stuck-card

## Head

daf174c7f3791665c3b7d96c85533979d1046072

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — daf174c
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship wake-the-lead-only-for-a-stuck-card

## Decisions

- my call: over SLE does not wake the Lead, since there is nothing to nudge; board.py watch and the web board still show it

## Open findings

I read the diff myself; no separate reviewer. No open findings.

## Tests

python3 skills/kanban/board.py selftest watch git -> board.py: selftest passed (git watch)

## External state

none

## Notes

An agent that died before its first tool call used to read ok for ever; it now counts as idle.

## Release

Your session no longer checks on its agents every few minutes. `board.py watch --until-stuck` waits in the background and speaks only when a card is idle or looping. Each of the old checks made the session re-read its whole context, about 150k tokens on this project. An agent that dies before its first step is now noticed too.

## Ledger

none
