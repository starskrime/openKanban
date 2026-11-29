# Scratchpad: we need to make sure if user select

## Card
user: "we need to make sure if user select other framework like speckit or bmad the board will adopt to that steps. also we need to make graphify by default and superpowers by default" (asked 2026-11-28). Size: ?. Spec: none yet. Plan: none yet.

## Prompt
With speckit or bmad selected, make the board follow that framework's own steps (Phase values on cards, the web board's step names, the card details modal, gate and flow checks), and make superpowers and graphify the defaults in setup.md, the setup page and the board.py DEFAULTS. Leave a saved project choice alone. Turn graphify on by default only where it is installed or installable, code-only. Handle a framework switch on a card already in progress. Done when a speckit card and a bmad card show their own steps on the web board, and a fresh setup shows both defaults.

## Steps
none

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Done
none

## In flight
research (sonnet): map what v0.23.0 framework steps already cover for speckit/bmad vs the card, and where defaults live

## Next action
On the research report: size the card and run the drift check.

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
- board.py:79 DEFAULTS framework "none", graphify False. v0.23.0 added per-framework step tables, board.py brief/step, flows/*.md.

## Release
none

## Ledger
none
