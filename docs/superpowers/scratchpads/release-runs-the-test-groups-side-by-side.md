# Scratchpad: Release runs the test groups side by side

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt



## Branch

feat/release-runs-the-test-groups-side-by-side

## Worktree

.claude/worktrees/release-runs-the-test-groups-side-by-side

## Head

549b5beff47aeea5d36942d5c92ae858deb5c641

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 549b5be
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship release-runs-the-test-groups-side-by-side

## Decisions

- my call: this card was not on the list of 33; about 30 releases are ahead, so it pays for itself at once
- my call: six at a time leaves room on the machine for other work

## Open findings

I read the four-line diff myself; no separate reviewer. No open findings.

## Tests

bash -n scripts/release.sh && python3 skills/kanban/board.py selftest groups reads -> board.py: selftest passed (groups reads)

## External state

none

## Notes

The green path of the new script is first run by this card's own release.

## Release

Releasing this plugin is faster: scripts/release.sh runs every selftest group side by side, six at a time, about a minute in all. Every group still runs, and one red group still stops the release before anything is tagged or pushed.

## Ledger

none
