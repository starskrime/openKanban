# Scratchpad: Start button does not start the board

## Card
user: "And also I found that the start button on a Kanban board actually not starting board. It does nothing. So we need to fix that also. So have these tickets and work on it." (asked 2026-11-28). Size: small (bug: band mod + server + page).

## Prompt
Start button does nothing: find the root cause of why clicking Start on the web board has no effect, and fix it. Known background: Start only records an event that Claude sees at its next prompt in an open Claude Code session, and the page cannot wake Claude on its own, so the fix must work within or around that limit rather than just patching the button. Done means, from the user's experience, that clicking Start actually gets the board working: the ready card moves into Doing and gets worked, or the user is clearly told what to do if Claude cannot be started. A button that silently does nothing is not acceptable.

## Branch
fix/start-button

## Worktree
.claude/worktrees/start-button

## Head
none yet

## Step
6 Build

## Done
none

## In flight
none

## Next action
Implementer: mod submits the start prompt; heartbeat; page tells the truth.

## Decisions
- root cause (known): the web Start only appends a `start` event to .claude/kanban-events.jsonl; the UserPromptSubmit hook shows it to Claude at the NEXT prompt, so an idle session never sees it and nothing happens.
- my call: the plugin's Claude Code mod (hooks/register.tsx, v0.12.0 band) watches for a new web `start` event (it already polls the board) and, when this session is idle and the board's project is this session's cwd, calls `$.prompt.submit({ text })` with a short prompt that runs the board, e.g. `/kanban:kanban start` if slash commands expand through submit (verify in the types/test), else `Start the kanban board: the user pressed Start on the web board.` — each start event is consumed once (remember its id/ts in $.store) so a reload never replays it; only one session acts: the one holding (or able to take) the lead lock .claude/kanban-lead; a session already working the board ignores it (Doing not empty → SKILL already says ignore).
- my call: heartbeat: the mod writes `<git-common-dir>/kanban-session.json` {ts, pid/session id} every poll; the web server's /api/state reports `listener: true|false` (fresh within ~2 poll intervals). The page: when no listener, Start still records the event but says plainly: No Claude Code session with openKanban is open in this project. Open one (claude in this folder) and it will start, or run /kanban start. — no silent button. When a listener exists: Starting… then the state changes to Running when the board line flips.
- my call: release v0.22.0 (fix).

## Open findings
none

## Tests
selftest: /api/state listener flag fresh/stale; start event id; page text paths (static). Mod: `claude plugin test` cases in hooks/register.test.tsx: a new start event while idle submits once; the same event never twice; not submitted when another lead holds the lock or the band's board is another folder.

## External state
v0.21.0 released.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary. Mod API: $.prompt.submit in /private/tmp/claude-501/bundled-skills/*/*/plugin-authoring/types/claude-code.d.ts (~line 3870).

## Release
none yet

## Ledger
none
