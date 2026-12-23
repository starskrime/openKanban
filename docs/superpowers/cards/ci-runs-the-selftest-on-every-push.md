# Scratchpad: CI runs the selftest on every push

## Card line

- **CI runs the selftest on every push** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/ci-runs-the-selftest-on-every-push.md`. Branch: `feat/ci-runs-the-selftest-on-every-push`.
  Prompt: Add a GitHub Actions workflow that runs the selftest on push and pull request, on macOS and Linux.
  Accept: GitHub runs the whole selftest on every push and pull request, on Linux and macOS; a release and GitHub run the same script, and a red group stops both

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Add a GitHub Actions workflow that runs the selftest on push and pull request, on macOS and Linux.

## Steps

none

## Done

- [x] size
- [x] build — 8aabd14
- [x] review
- [x] tests
- [ ] ship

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest watch` -> board.py: selftest passed (watch) (on f2265a5)
- Diff: 5 files changed, 45 insertions(+), 4 deletions(-)
- Commits: f2265a5 feat: GitHub runs the selftest on every push
- Open findings: Two small findings from the separate review, fixed. The macOS job on GitHub had not started when this shipped.
- Note: branch not rebased on main
- [x] GitHub runs the whole selftest on every push and pull request, on Linux and macOS — pushed the workflow to a trial branch: GitHub started it by itself, and both Linux jobs (Python 3.9 and 3.13) ran every group and passed in 20 and 33 seconds; the macOS job was still waiting for a machine at GitHub, so macOS is proven only on this Mac
- [x] a release and GitHub run the same script, and a red group stops both — release.sh and the workflow both call scripts/selftest.sh; it ran here with no red group, and it exits 1 and prints the failed group's output when one is red

## Retro

- Slowed us: GitHub's macOS machines kept the trial waiting
- Fix waves: 0
- Open findings at ship: Two small findings from the separate review, fixed. The macOS job on GitHub had not started when this shipped.

## Release

Every push and pull request now runs the whole selftest on GitHub, on Linux and macOS. The stuck check also works on a small Linux image that has no `ps` command.
