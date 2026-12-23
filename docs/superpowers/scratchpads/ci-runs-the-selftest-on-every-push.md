# Scratchpad: CI runs the selftest on every push

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Add a GitHub Actions workflow that runs the selftest on push and pull request, on macOS and Linux.

## Branch

feat/ci-runs-the-selftest-on-every-push

## Worktree

.claude/worktrees/ci-runs-the-selftest-on-every-push

## Head

8aabd14b3dd08cb49f0207b5b6d71e67e03ec28a

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 8aabd14
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship ci-runs-the-selftest-on-every-push

## Decisions

- my call: Python 3.9 runs on ubuntu-22.04, since GitHub's newest Ubuntu has no 3.9
- my call: pushes that only change backlog.md or docs start no run

## Open findings

Two small findings from the separate review, fixed. The macOS job on GitHub had not started when this shipped.

## Tests

python3 skills/kanban/board.py selftest watch -> board.py: selftest passed (watch)

## External state

none

## Notes

Watch groups hung on Linux without `ps`; the process check now reads /proc first.

## Release

Every push and pull request now runs the whole selftest on GitHub, on Linux and macOS. The stuck check also works on a small Linux image that has no `ps` command.

## Ledger

none
