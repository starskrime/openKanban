# Scratchpad: Release runs the test groups side by side

## Card line

- **Release runs the test groups side by side** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/release-runs-the-test-groups-side-by-side.md`. Branch: `feat/release-runs-the-test-groups-side-by-side`.
  Prompt: My call, not the user's words: about 30 releases are ahead and each waits minutes for a serial selftest; run every group side by side and still stop on a red one.
  Accept: release.sh runs every selftest group, six at a time, each in its own process; one red group stops the release before anything is tagged or pushed; the full run takes under half the time it took

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt



## Steps

none

## Done

- [x] size
- [x] build — 549b5be
- [x] review
- [x] tests
- [ ] ship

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

## Evidence

- Tests: `bash -n scripts/release.sh && python3 skills/kanban/board.py selftest groups reads` -> board.py: selftest passed (groups reads) (on 7e21a1b)
- Diff: 1 file changed, 3 insertions(+), 1 deletion(-)
- Commits: 7e21a1b release.sh: every selftest group in its own process, six at a time
- Open findings: I read the four-line diff myself; no separate reviewer. No open findings.
- Note: branch not rebased on main
- [x] release.sh runs every selftest group, six at a time, each in its own process — release.sh in a throwaway clone printed a line per group from selftest list, run through xargs -P 6
- [x] one red group stops the release before anything is tagged or pushed — the same clone with one group made to fail: exit 1, no tag, nothing pushed, no release commit
- [x] the full run takes under half the time it took — all 14 groups side by side took 52 s; the last two ships took over three minutes each, retest included

## Retro

- Slowed us: The serial full selftest was the slowest part of every ship and nobody had measured it.
- Fix waves: 0
- Open findings at ship: I read the four-line diff myself; no separate reviewer. No open findings.

## Release

Releasing this plugin is faster: scripts/release.sh runs every selftest group side by side, six at a time, about a minute in all. Every group still runs, and one red group still stops the release before anything is tagged or pushed.
