# Scratchpad: One release per run as an option

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

A setting groups the cards of one run into one release with one changelog section; the default stays one release per card.

## Branch

feat/one-release-per-run-as-an-option

## Worktree

.claude/worktrees/one-release-per-run-as-an-option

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

- Two separate read-only reviews, both reproduced in sample repos. First: a failed push lost the release; switching the setting or pausing hid merged work; an old untagged section counted as open; wrong advice after a failed commit. Second, on the fixed version: a release that makes no tag ran twice, also in the default mode; a tag that never reached origin was called released; a release without tests; a tag origin already had was deleted; work archived without being merged; an interrupted ship; a section on top hid or took notes; instructions still described per-card releases. All fixed, with tests for the main ones.
- Verdict: ship after those fixes.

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
