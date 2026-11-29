# Scratchpad: we need to have configuration button where it

## Card
user: "we need to have configuration button where it will open the page what setup opens . and configuration chnage should affect imidiatle" (asked 2026-11-28). Size: small. No spec or plan (small).

## Prompt
Add a Configuration button to the web board header that opens the same settings page /kanban setup uses, prefilled from the current .claude/kanban.json and served by the running board server with the same token. Saving writes kanban.json at once, so the next board.py call and the next step use it (board.py reads it fresh; SKILL.md tells the lead to re-read board.py config at every step instead of relying on an earlier read). The page says the orchestrator model applies from the next session (or /model now). A framework change while a card is in Doing is warned or blocked. Done when changing a model and a gate in the page, saving, and running board.py config shows them, and the next step uses them.

## Branch
feat/config-button

## Worktree
.claude/worktrees/config-button

## Head
none

## Step
7 Review

## Steps

- 1 using-git-worktrees — 2026-11-29T12:37:49 — worktree .claude/worktrees/config-button on feat/config-button from main 78c3b21
- 2 test-driven-development — 2026-11-29T12:42:41 — 19798e1: red GET /setup 404 -> green selftest passed (implementer report)

## Done
- Configuration button, /setup + /api/config on the board server, setup.js board mode, framework guard 409, orchestrator -> settings.json, SKILL.md re-read rule, selftests — 19798e1 — why: card

## In flight
final review (opus) + tests (haiku) together on 19798e1

## Next action
When both report: receiving-code-review, rebase, one fix wave if needed, move qa, tests once.

## Decisions
- my call: Size small — reuses the setup page, check_setup and write_config; no new design. Files: board.py routes + guard, board.html/board.js button, setup.js board mode, SKILL.md one rule, selftests.
- my call: a static Configuration button in board.html beside Lessons (not in renderActions, which redraws per state); opens /setup?token=<same token> in a new tab, served by the running board server.
- my call: board mode of the setup page: GET /api/config (same payload as /api/setup, fresh:false) and POST /api/config (check_setup + write_config, then 200 with the saved config); no ping/cancel/exit; the tools section is hidden in board mode with the line "Install or update tools with /kanban setup" (installs need the terminal).
- my call: saving the orchestrator model also writes it to .claude/settings.json with the existing set-model code, and the page says it applies from the next session (or /model now); role models apply from the next subagent dispatch.
- my call: a framework change is refused (409, "Finish or move the card in flight first") while a card is in Doing, Ready for review or QA; other keys save at once.
- my call: SKILL.md gains one rule: the lead re-reads `board.py config` at the start of each step 3 to 8, so a saved change applies to the next step (the user's "affect immediately").
- drift: the prompt's orchestrator note and framework guard are needed for honesty and safety; nothing the user asked was dropped.

## Open findings
Implementer notes: no browser check yet; hidden tools section still submits its checkboxes (graphify stays as saved).

## Tests
none

## External state
none

## Notes
- Research 2026-11-29: serve(root,args) board.py:3591, make_server(root,setup) :3349, STATIC :2787 (setup.js listed), setup routes :3413-3430, check_setup :3272, write_config :3325 (keeps release_commands), wait_setup :3581, handle_any Host check :3378, authed X-Token :3373, load_config :754 (fresh per call), steps_framework/expected :1363-1381; board.html:13-25 header (h1, pill, needs, #actions, Code map, #lessons-btn, search); renderActions board.js:270; setup.md:39-41 (set-model, gitignore, installs, commit).

## Release
none

## Ledger
none
