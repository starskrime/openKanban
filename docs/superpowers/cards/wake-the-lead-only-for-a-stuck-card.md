# Scratchpad: Wake the Lead only for a stuck card

## Card line

- **Wake the Lead only for a stuck card** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/wake-the-lead-only-for-a-stuck-card.md`. Branch: `feat/wake-the-lead-only-for-a-stuck-card`.
  Prompt: Replace the Lead's watch check every few minutes, which re-reads its whole context, with a background watcher that speaks only when a card is stuck.
  Accept: a background watcher stays silent until a card is idle or looping; it gives a nudged card a fresh period and ends when there is nothing to watch; the Lead's rule uses it instead of checking every few minutes

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Replace the Lead's watch check every few minutes, which re-reads its whole context, with a background watcher that speaks only when a card is stuck.

## Steps

none

## Done

- [x] size
- [x] build — daf174c
- [x] review
- [x] tests
- [ ] ship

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest watch git` -> board.py: selftest passed (git watch) (on 1d3b104)
- Diff: 5 files changed, 69 insertions(+), 8 deletions(-)
- Commits: 1d3b104 Wake the Lead only for a stuck card
- Open findings: I read the diff myself; no separate reviewer. No open findings.
- Note: branch not rebased on main
- [x] a background watcher stays silent until a card is idle or looping — selftest watch: with one card moving, the watcher printed nothing until the other had been idle for the limit
- [x] it gives a nudged card a fresh period and ends when there is nothing to watch — selftest watch: started again it waits a full period; it ends at once on a paused board or with no card in flight
- [x] the Lead's rule uses it instead of checking every few minutes — Lead rule 12 now says one background watcher and no checks in between; selftest git holds the rule count and form

## Retro

- Slowed us: none slowed it
- Fix waves: 0
- Open findings at ship: I read the diff myself; no separate reviewer. No open findings.

## Release

Your session no longer checks on its agents every few minutes. `board.py watch --until-stuck` waits in the background and speaks only when a card is idle or looping. Each of the old checks made the session re-read its whole context, about 150k tokens on this project. An agent that dies before its first step is now noticed too.
