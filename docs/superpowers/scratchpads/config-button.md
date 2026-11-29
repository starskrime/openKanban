# Scratchpad: we need to have configuration button where it

## Card
user: "we need to have configuration button where it will open the page what setup opens . and configuration chnage should affect imidiatle" (asked 2026-11-28). Size: ?. Spec: none yet. Plan: none yet.

## Prompt
Add a Configuration button to the web board header that opens the same settings page /kanban setup uses, prefilled from the current .claude/kanban.json and served by the running board server with the same token. Saving writes kanban.json at once, so the next board.py call and the next step use it (board.py reads it fresh; SKILL.md tells the lead to re-read board.py config at every step instead of relying on an earlier read). The page says the orchestrator model applies from the next session (or /model now). A framework change while a card is in Doing is warned or blocked. Done when changing a model and a gate in the page, saving, and running board.py config shows them, and the next step uses them.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size

## Steps
none

## Done
none

## In flight
research (sonnet): sizing; setup page (web/setup.js/setup.html, serve --setup), board server routes, config reads; drift check

## Next action
On the research report: size and drift check.

## Decisions
none

## Open findings
none

## Tests
none

## External state
none

## Notes
none

## Release
none

## Ledger
none
