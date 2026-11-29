# Scratchpad: Start and Pause as one toggle

## Card
user: "also i see the start button and also see running lable. start button should be translated to pause and pause back to start." (asked 2026-11-28). Size: small (web header control). Related card: One Pause button with options (user: "pause and pause now button be single button with sub option like pause oin next ticket or pause now").

## Prompt
One header control instead of a Start button plus a Running label: it reads Start when the board is paused or idle and Pause when it is running; Pause keeps the Pause on next ticket and Pause now options from the card One Pause button with options. The state label stays truthful (Running, Pausing, Paused) and no Start shows while running. Done when running shows Pause and no Start, paused or idle shows Start, and pressing each flips the control and the label.

## Branch
feat/start-pause-toggle

## Worktree
.claude/worktrees/start-pause-toggle

## Head
none yet

## Step
5 Isolate

## Steps
none

## Done
none

## In flight
none

## Next action
Log using-git-worktrees after creating the worktree; implementer with superpowers:test-driven-development.

## Decisions
- my call: one header control: when the board is paused/idle (or pausing finished) it is a Start button; when running it is a Pause menu button (aria-haspopup=menu) with two items: Pause on next ticket (board.py pause) and Pause now (board.py pause now, same confirm as today); the state label stays truthful (Running / Pausing — will stop after the current card / Paused); no Start shown while running; while Pausing the control offers Pause now and Resume (Start) — why: the user asked for Start to become Pause and back, and the prompt says Pause keeps the two options; this also delivers the card One Pause button with options.
- my call: menu built from buttons, keyboard (Enter/Space opens, arrows move, Esc closes and returns focus), closes on outside click; 44 px on phones; textContent only.
- my call: release v0.24.0.

## Open findings
none

## Tests
none yet

## External state
v0.23.0 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Superpowers small-card steps: using-git-worktrees, test-driven-development, tests, requesting-code-review, receiving-code-review, tests, verification-before-completion, finishing-a-development-branch.

## Release
none yet

## Ledger
none
