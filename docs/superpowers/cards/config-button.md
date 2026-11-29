# Scratchpad: we need to have configuration button where it

## Card line

- ~~**we need to have configuration button where it**~~ (asked 2026-11-28) — user: "we need to have configuration button where it will open the page what setup opens . and configuration chnage should affect imidiatle". Size: small. Phase: review. Branch: `feat/config-button`. Scratchpad: `docs/superpowers/scratchpads/config-button.md`.
  Prompt: Add a Configuration button to the web board header that opens the same settings page /kanban setup uses, prefilled from the current .claude/kanban.json and served by the running board server with the same token. Saving writes kanban.json at once, so the next board.py call and the next step use it (board.py reads it fresh; SKILL.md tells the lead to re-read board.py config at every step instead of relying on an earlier read). The page says the orchestrator model applies from the next session (or /model now). A framework change while a card is in Doing is warned or blocked. Done when changing a model and a gate in the page, saving, and running board.py config shows them, and the next step uses them.

## Card

user: "we need to have configuration button where it will open the page what setup opens . and configuration chnage should affect imidiatle" (asked 2026-11-28). Size: small. No spec or plan (small).

## Prompt

Add a Configuration button to the web board header that opens the same settings page /kanban setup uses, prefilled from the current .claude/kanban.json and served by the running board server with the same token. Saving writes kanban.json at once, so the next board.py call and the next step use it (board.py reads it fresh; SKILL.md tells the lead to re-read board.py config at every step instead of relying on an earlier read). The page says the orchestrator model applies from the next session (or /model now). A framework change while a card is in Doing is warned or blocked. Done when changing a model and a gate in the page, saving, and running board.py config shows them, and the next step uses them.

## Steps

- 1 using-git-worktrees — 2026-11-29T12:37:49 — worktree .claude/worktrees/config-button on feat/config-button from main 78c3b21
- 2 test-driven-development — 2026-11-29T12:42:41 — 19798e1: red GET /setup 404 -> green selftest passed (implementer report)
- 3 tests — 2026-11-29T12:44:21 — selftest; node --check; plugin validate; plugin test -> selftest passed; node --check clean; validate passed; 23 pass 0 fail on 19798e1
- 4 requesting-code-review — 2026-11-29T12:45:54 — final_review opus on 19798e1 (parallel with tests): Must 0; Should 3 (S1 settings.json rewritten every save + error after config saved :3442; S2 framework change from board installs nothing; S3 guard skips Blocked); Nice 4
- 5 receiving-code-review — 2026-11-29T12:51:05 — one fix wave e717713 on rebased branch: S1 settings.json written only when orchestrator changes, before write_config; S2+S3 framework read-only on the board (409 + disabled radios); Nice wording x4
- 6 tests — 2026-11-29T12:53:41 — selftest; node --check; plugin validate; plugin test -> selftest ok, node --check ok, validate ok, plugin test 23 pass 0 fail on 4165cd4
- 7 verification-before-completion — 2026-11-29T12:54:15 — on 4165cd4: board.html:20 Configuration button, board.js:1334 opens /setup?token in a new tab on the board server; load_config fresh per call + real-state gate save 200 at once; SKILL.md re-run config each step; orchestrator next-session note; framework change 409 -> /kanban setup; no innerHTML; tests role green 23/23 on 4165cd4
- 8 finishing-a-development-branch — 2026-11-29T12:54:15 — merge locally: main fast-forwarded to 4165cd4

## Done

- Configuration button, /setup + /api/config on the board server, setup.js board mode, framework guard 409, orchestrator -> settings.json, SKILL.md re-read rule, selftests — 19798e1 — why: card

## Decisions

- my call: Size small — reuses the setup page, check_setup and write_config; no new design. Files: board.py routes + guard, board.html/board.js button, setup.js board mode, SKILL.md one rule, selftests.
- my call: a static Configuration button in board.html beside Lessons (not in renderActions, which redraws per state); opens /setup?token=<same token> in a new tab, served by the running board server.
- my call: board mode of the setup page: GET /api/config (same payload as /api/setup, fresh:false) and POST /api/config (check_setup + write_config, then 200 with the saved config); no ping/cancel/exit; the tools section is hidden in board mode with the line "Install or update tools with /kanban setup" (installs need the terminal).
- my call: saving the orchestrator model also writes it to .claude/settings.json with the existing set-model code, and the page says it applies from the next session (or /model now); role models apply from the next subagent dispatch.
- my call: a framework change is refused (409, "Finish or move the card in flight first") while a card is in Doing, Ready for review or QA; other keys save at once.
- my call: SKILL.md gains one rule: the lead re-reads `board.py config` at the start of each step 3 to 8, so a saved change applies to the next step (the user's "affect immediately").
- drift: the prompt's orchestrator note and framework guard are needed for honesty and safety; nothing the user asked was dropped.

## Open findings

Minor, not fixed: a POST /api/config without the `tools` field turns graphify off (the page always sends it; API-only).

## Tests

none

## External state

main at 4165cd4; release v0.28.0 by scripts/release.sh

## Notes

- Research 2026-11-29: serve(root,args) board.py:3591, make_server(root,setup) :3349, STATIC :2787 (setup.js listed), setup routes :3413-3430, check_setup :3272, write_config :3325 (keeps release_commands), wait_setup :3581, handle_any Host check :3378, authed X-Token :3373, load_config :754 (fresh per call), steps_framework/expected :1363-1381; board.html:13-25 header (h1, pill, needs, #actions, Code map, #lessons-btn, search); renderActions board.js:270; setup.md:39-41 (set-model, gitignore, installs, commit).

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest ok, node --check ok, validate ok, plugin test 23 pass 0 fail on 4165cd4 (on 4165cd4)
- Diff: 5 files changed, 135 insertions(+), 18 deletions(-)
- Commits: 4165cd4 fix: config save keeps settings.json, framework read-only on the board; 64be80d feat: Configuration button opens the settings page on the board server
- Open findings: Implementer notes: no browser check yet; hidden tools section still submits its checkboxes (graphify stays as saved).
- [x] button opens the page setup opens — board.html:20 + board.js:1334 -> /setup?token on the board server; GET /setup 200
- [x] a change takes effect immediately — load_config fresh per call; POST /api/config gate change 200 then board.py config shows it; SKILL.md re-run config each step
- [x] safe — token + Host checks, 409 on a framework change, settings.json written only when the orchestrator changes

## Retro

- Slowed us: Each board.py move commit lands on main and forced a re-rebase before the QA run; the final review found a framework change from the board would install nothing.
- Fix waves: 0
- Open findings at ship: Minor, not fixed: a POST /api/config without the `tools` field turns graphify off (the page always sends it; API-only).
Lesson candidate: A setting that needs an install step is changed only where the install runs.

## Release

v0.28.0, 2026-11-29, commits 7f857aa..4165cd4 (rebased ids on main)
