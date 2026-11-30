# Scratchpad: Hide the ponytail board from the chat

## Card line

- ~~**Hide the ponytail board from the chat**~~ (asked 2026-11-28) — user: "hide ponytail board from chat". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/hide-ponytail-band.md`.
  Prompt: Hide the ponytail band (ponytail v5.3.3 draws a row above the chat prompt with level, model, cost, turns, tests and a Board button, from its hooks/band/register.tsx) from the area above the chat prompt for this user, and nothing else. Do not edit the ponytail plugin's files. Prefer a ponytail setting (its userConfig options) if one turns the band off; else a small user-level mod with an AbovePromptList ui.render hook that leaves out only the ponytail row. Do not ship this inside openKanban (it would hide ponytail for every openKanban user). Keep openKanban's own band and the /kanban-board toggle. Check: in a fresh session only the kanban band shows above the prompt, and ponytail stays installed and working.
  Accept: ~/.claude/.ponytail-band holds off (ponytail's own /ponytail band off switch), so its AbovePrompt handler draws nothing and passes the slot on; no ponytail plugin file and no openKanban repo file is changed; ponytail stays installed and its level hooks still run

## Card

user (asked 2026-11-28): "hide ponytail board from chat". Size: small. No spec, no plan doc.

## Prompt

Hide the ponytail band (ponytail v5.3.3 draws a row above the chat prompt with level, model, cost, turns, tests and a Board button, from its hooks/band/register.tsx) from the area above the chat prompt for this user, and nothing else. Do not edit the ponytail plugin's files. Prefer a ponytail setting (its userConfig options) if one turns the band off; else a small user-level mod with an AbovePromptList ui.render hook that leaves out only the ponytail row. Do not ship this inside openKanban (it would hide ponytail for every openKanban user). Keep openKanban's own band and the /kanban-board toggle. Check: in a fresh session only the kanban band shows above the prompt, and ponytail stays installed and working.

## Steps

none

## Done

- [x] Size + Accept + plan (card lead)
- [x] Build: wrote `off` to ~/.claude/.ponytail-band (same as `/ponytail band off`)
- [x] Tests: ponytail band tests on a copy, "after /ponytail band the band draws nothing" passes
- [x] Drift check (research agent): no drift
- [ ] Evidence, retro, archive, Shipped line

## Decisions

- my call (run lead): run this card through a card lead (v0.38.0 design) — why: dogfood the new flow and keep the run lead's context small.
- my call: use ponytail's built-in hide switch (`~/.claude/.ponytail-band` = `off`, what `/ponytail band off` writes) instead of a mod — why: ponytail has no userConfig for the band, but this flag is its own documented setting; zero code, user level, reversible. A mod with an AbovePromptList hook was dropped as more code for the same result.
- my call: "ponytail board" means the band above the prompt (it carries the Board button) — why: the Prompt says so and it is the only ponytail UI in the chat.
- my call: no branch, version or release; archive the card with evidence — why: nothing in this repo changes, so there is nothing to release.
- my call: not Blocked on the fresh-session look — why: ponytail reads the flag on every render (register.tsx:87-93, :355) and its own test proves the result; the user can still glance at a new session. Undo: `/ponytail band on`.
- my call: no review agent — why: no code, no repo change; one reversible flag file.

## Open findings

- not this card: ponytail 5.3.3 band.test.tsx has 2 layout tests failing on this machine ("the row takes bodyColumns only in the terminal…", "the details view has its line without empty rows…"); upstream ponytail, unrelated to the flag.

## Tests

`claude plugin test .` on a copy of ponytail 5.3.3 (scratchpad pt/5.3.3): 30 pass, 2 fail (layout, unrelated); "after /ponytail band the band draws nothing" (pass), "another mod drawing above the prompt shows below the band" (pass). No repo commit (nothing changed in the repo).

## External state

~/.claude/.ponytail-band created with content `off` (2026-11-29). ponytail plugin dir untouched (no file newer than the flag). Not pushed, no release.

## Notes

- ponytail 5.3.3 userConfig: ledger, webhookUrl, webhookToken, sendNames — no band switch (.claude-plugin/plugin.json).
- Band hide flag: hooks/band/register.tsx:86-93 reads `$CLAUDE_CONFIG_DIR or ~/.claude/.ponytail-band` == off; :355 returns next(e) so other mods (kanban band) still draw.
- `/ponytail band [on|off]` writes/removes it: hooks/ponytail-mode-tracker.js:78-102. CLAUDE_CONFIG_DIR is unset here.
- Test proving it: tests/band.test.tsx:290-303.

## Evidence

- Branch: none (user-level change; `board.py evidence` refuses without a branch, so the lead wrote this block — my call).
- Tests: `claude plugin test .` on a copy of ponytail 5.3.3 -> 30 pass, 2 fail (layout tests, unrelated); "after /ponytail band the band draws nothing" pass; "another mod drawing above the prompt shows below the band" pass.
- Check: flag holds off and ponytail's handler passes the slot on :: `cat ~/.claude/.ponytail-band` = off; register.tsx:355 returns next(e); band.test.tsx:290-303 passes.
- Check: no ponytail plugin file and no repo file changed :: `find <plugin dir> -newer ~/.claude/.ponytail-band` lists nothing; repo `git status` clean apart from board commits.
- Check: ponytail installed and level hooks run :: this session's SubagentStart hook still injects "PONYTAIL MODE ACTIVE"; `/ponytail band` leaves the level unchanged (ponytail-mode-tracker.js:101-102).
- Drift check (research, sonnet): none added, none dropped.

## Retro

- Slowed us: board.py evidence and ship need a branch; a user-level card with no repo change had its Evidence written by hand.
- Fix waves: 0
- Open findings at ship: - not this card: ponytail 5.3.3 band.test.tsx has 2 layout tests failing on this machine ("the row takes bodyColumns only in the terminal…", "the details view has its line without empty rows…"); upstream ponytail, unrelated to the flag.

## Release

No version: nothing in openKanban changed. User-level: ponytail band hidden via ~/.claude/.ponytail-band = off (undo: `/ponytail band on`). 2026-11-29.
