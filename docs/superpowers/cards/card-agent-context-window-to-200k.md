# Scratchpad: Card agent context window to 200k

## Card line

- **Card agent context window to 200k** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/card-agent-context-window-to-200k.md`. Branch: `feat/card-agent-context-window-to-200k`.
  Prompt: Raise autoCompactWindow in agents/card.md from 100000 (the minimum allowed) to 200000, because card agents start near 39k, compact near 66k and restart near 53k (65 compactions in 14 agents); keep README true; done when a selftest keeps the window at 200000 or more.
  Accept: agents/card.md sets autoCompactWindow to 200000; a selftest fails when the window is under 200000; README names the new window

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Raise autoCompactWindow in agents/card.md from 100000 (the minimum allowed) to 200000, because card agents start near 39k, compact near 66k and restart near 53k (65 compactions in 14 agents); keep README true; done when a selftest keeps the window at 200000 or more.

## Steps

none

## Done

- [x] size
- [x] build — 44773a7
- [x] review
- [x] tests
- [ ] ship

## Decisions

- my call: 200000, not unset — why: unset means about 400k on a 1M model, so every late call costs more; 200k leaves over 100k of room above the 39k start.

## Open findings

none (lead read the 3-file diff; no separate reviewer for a config value)

## Tests

python3 skills/kanban/board.py selftest git -> board.py: selftest passed (git)

## External state

none

## Notes

Measured 2026-12-22 on 14 openkanban:card transcripts: 65 compactions, trigger 66-72k, first call after compaction 45-66k (median 53k).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on 44773a7)
- Diff: 3 files changed, 5 insertions(+), 3 deletions(-)
- Commits: 44773a7 Card agent auto-compact window 200k (was 100k, the minimum)
- Open findings: none (lead read the 3-file diff; no separate reviewer for a config value)
- Note: branch not rebased on main
- [x] agents/card.md sets autoCompactWindow to 200000 — agents/card.md line 6
- [x] a selftest fails when the window is under 200000 — selftest git was red at 100000, green at 200000
- [x] README names the new window — README How it works says 200k tokens

## Retro

- Slowed us: Four releases (0.55 to 0.58) worked around context thrash before anyone measured the start, trigger and restart sizes.
- Fix waves: 0
- Open findings at ship: none (lead read the 3-file diff; no separate reviewer for a config value)
Lesson candidate: Before building a workaround for a limit, measure the limit and check whether our own setting causes it.

## Release

Card agents get a 200k auto-compact window instead of 100k, so they stop compacting every few minutes.
