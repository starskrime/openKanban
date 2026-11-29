# Scratchpad: Start and Pause as one toggle

## Card line

- **Start and Pause as one toggle** (asked 2026-11-28) — user: "also i see the start button and also see running lable. start button should be translated to pause and pause back to start.". Size: small. Phase: build. Branch: feat/start-pause-toggle. Scratchpad: `docs/superpowers/scratchpads/start-pause-toggle.md`.
  Prompt: One header control instead of a Start button plus a Running label: it reads Start when the board is paused or idle and Pause when it is running; Pause keeps the Pause on next ticket and Pause now options from the card One Pause button with options. The state label stays truthful (Running, Pausing, Paused) and no Start shows while running. Done when running shows Pause and no Start, paused or idle shows Start, and pressing each flips the control and the label.

## Card

user: "also i see the start button and also see running lable. start button should be translated to pause and pause back to start." (asked 2026-11-28). Size: small (web header control). Related card: One Pause button with options (user: "pause and pause now button be single button with sub option like pause oin next ticket or pause now").

## Prompt

One header control instead of a Start button plus a Running label: it reads Start when the board is paused or idle and Pause when it is running; Pause keeps the Pause on next ticket and Pause now options from the card One Pause button with options. The state label stays truthful (Running, Pausing, Paused) and no Start shows while running. Done when running shows Pause and no Start, paused or idle shows Start, and pressing each flips the control and the label.

## Steps

- 1 using-git-worktrees — 2026-11-28T22:39:11 — worktree .claude/worktrees/start-pause-toggle on feat/start-pause-toggle from main
- 2 test-driven-development — 2026-11-28T22:46:50 — implementer 4a2f472: failing selftest 'running shows a Pause menu' first, then green
- 3 tests — 2026-11-28T22:48:04 — selftest; node --check; plugin validate; plugin test -> selftest passed; node-ok; Validation passed; Ran 22 tests (0 fail) on 4a2f472
- 4 requesting-code-review — 2026-11-28T22:48:19 — final_review (opus) on main..4a2f472: fix needed — Must: running with empty Doing had no Start
- 5 receiving-code-review — 2026-11-28T22:48:19 — lead verified the Must (normal post-ship state) and 4 Shoulds/Nice; one fix wave dispatched
- 6 tests — 2026-11-28T22:58:16 — selftest; node --check; plugin validate; plugin test -> selftest passed; node-ok; Validation passed; 0 fail, Ran 22 tests across 1 file on de20348
- 7 verification-before-completion — 2026-11-28T22:58:25 — tests role on de20348 (branch tip): selftest passed, Validation passed, 22 tests 0 fail
- 8 finishing-a-development-branch — 2026-11-28T22:58:35 — superpowers:finishing-a-development-branch: option 1 merge locally (board rule), base main

## Done

- toggle — 1e380ca — why: user asked Start to become Pause and back; TDD.
- final review Must: running with empty Doing had no Start (the post-ship state) — fixed 2724345; scoped check found pausing Start posting /api/start — fixed de20348. Tests role on de20348: all green.

## Decisions

- my call: one header control: when the board is paused/idle (or pausing finished) it is a Start button; when running it is a Pause menu button (aria-haspopup=menu) with two items: Pause on next ticket (board.py pause) and Pause now (board.py pause now, same confirm as today); the state label stays truthful (Running / Pausing — will stop after the current card / Paused); no Start shown while running; while Pausing the control offers Pause now and Resume (Start) — why: the user asked for Start to become Pause and back, and the prompt says Pause keeps the two options; this also delivers the card One Pause button with options.
- my call: menu built from buttons, keyboard (Enter/Space opens, arrows move, Esc closes and returns focus), closes on outside click; 44 px on phones; textContent only.
- my call: release v0.24.0.

## Open findings

none

## Tests

Tests passed (tests role): selftest; node --check; plugin validate; plugin test 22/0 on de20348.

## External state

v0.23.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Superpowers small-card steps: using-git-worktrees, test-driven-development, tests, requesting-code-review, receiving-code-review, tests, verification-before-completion, finishing-a-development-branch.

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> board.py: selftest passed; Validation passed; 22 tests 0 fail (on de20348)
- Diff: 5 files changed, 83 insertions(+), 21 deletions(-)
- Commits: de20348 fix: Start while pausing resumes the board; 2724345 fix: Start shows when nothing is in Doing; menu keeps focus; 1e380ca feat: Start and Pause as one control
- Open findings: none
- [x] Start becomes Pause while a card runs, and Pause back to Start — board.js renderActions + selftest page checks; browser check sp-fix-1280.png, sp-fix-375.png
- [x] the Running label stays truthful, no Start beside Running while a card is worked — Idle pill + Ready label when Doing is empty; selftest
- [x] Pause offers Pause on next ticket and Pause now — Pause menu, same confirm; covers the card One Pause button with options

## Retro

- Slowed us: The first build hid Start in the running-with-empty-Doing state, the very state after every ship; the fix then broke Start while pausing. Each board state needs its own check.
- Fix waves: 0
- Open findings at ship: none
Lesson candidate: List every board state (running, pausing, paused, idle, empty Doing) and test the header control in each.

## Release

v0.24.0 (2026-11-28): 1e380ca..de20348. scripts/release.sh 0.24.0.
