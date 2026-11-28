# Scratchpad: Start button on the web board

## Card
user: "we need to add button to kanboard to start the process also" (asked 2026-11-28). Size: small. Spec/plan: none (small).

## Prompt
Add a Start button to the kanban web board header, next to the existing Pause, Pause now and Resume buttons, which stay unchanged. The page cannot launch Claude Code, so Start works like those buttons: it records the action, and Claude sees it as Changed on the web board: start at its next prompt or gate check, then begins working the board, the same as /kanban start (or /kanban resume on a paused board). The page also shows that start was requested and tells the user to run /kanban start in Claude Code if no session is open. Done when clicking Start on an idle board shows the request on the page and the start reaches Claude.

## Branch
feat/start-button

## Worktree
.claude/worktrees/start-button

## Head
79c2e59

## Step
7 Review (task review, final review, tests validation in parallel)

## Done
- tests + feature 79c2e59 — why: the user wants a button to start the board from the web; POST /api/start (resume first when paused, then start event), header Start when Doing empty, note + hint, SKILL rule, README. Browser-checked (scratchpad/start-button.png). selftest passed.

## In flight
none

## Next action
In flight: task review + final review (start while mid-card, second session vs lock, resume-on-start) + validation. Then ship v0.7.0.

## Decisions
- my call: POST /api/start → reply {ok, state, message}; on a paused board it resumes first (same as Resume, same gap refusal); adds the event `start` (reaches Claude as "Changed on the web board: start"); message: "Start requested. Claude picks the next card at its next step. No Claude Code session open? Run /kanban start there."
- my call: page shows Start (primary) in the header only when Doing is empty and the board is not pausing; after a click it shows "Start requested" until Doing fills or ~2 min pass.
- my call: SKILL.md: when "Changed on the web board: start" arrives and Doing is empty, go to step 2 (like /kanban start).
- my call: release v0.7.0.

## Open findings
none

## Tests
command: python3 skills/kanban/board.py selftest

## External state
v0.6.0 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.
- Ship flow (v0.6.0): rebase, rerun tests, "Tests passed: <cmd> on <sha>", ff, push (release.sh), `python3 skills/kanban/board.py cleanup <branch>`.

## Release
none yet

## Ledger
none
