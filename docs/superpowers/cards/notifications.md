# Scratchpad: Idea: Notifications on Blocked and ship

## Card line

- **Idea: Notifications on Blocked and ship** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: build. Branch: feat/notifications. Scratchpad: `docs/superpowers/scratchpads/notifications.md`. Idea 14 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Note (you, 2026-11-28): go

## Card

user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Released by the user with Note: go. Size: small. Idea 14 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md: an optional notification (terminal bell, webhook or desktop message) when a card ships, is Blocked or hits a gate or budget stop; the web board shows a since-you-last-looked digest. Fits: step 9 and Blocked rules; a `notify` setting in kanban.json; web Needs you. Risks: notification commands run shell, so treat them like release commands (user-set only).

## Done

- notifications — b2a296c — why: Idea 14, released by the user with go.
- fix wave — c49ccc1 — why: final review: log rewrite could drop lines; Needs you counted third-party waits; Never rule for notify/tests/release.

## Decisions

- my call: kanban.json `notify`: {"desktop": false, "bell": false, "command": ""} (all off by default — the board stays quiet unless the user opts in); setup page and setup.md offer the three; only the user sets `command` (it runs a shell like release commands).
- my call: `board.py notify <shipped|blocked|gate> "<title>" [--detail "<text>"]`: appends one JSON line to `<git-common-dir>/kanban-notify.jsonl` (ts, event, title, detail; capped to the last 200 lines); then, if enabled: bell (BEL to /dev/tty when present), desktop (macOS `osascript -e 'display notification …'` with arguments passed safely, Linux `notify-send` via argv; silently skip if missing), command (run with `shell=True` from kanban.json only, card text passed ONLY through env vars KANBAN_EVENT, KANBAN_TITLE, KANBAN_DETAIL, never interpolated; 10 s timeout; failures logged, never fail the board).
- my call: called automatically where board.py itself moves a card to Blocked (approval gate → event gate); the lead calls `board.py notify blocked` when it moves a card to Blocked by hand and `board.py notify shipped` after release (SKILL.md step 8 and Blocked section, all flows).
- my call: web: a Needs you badge in the header (count of Blocked cards waiting on you) and a since-you-last-looked digest: GET /api/digest?since=<ts> returns the log lines after ts (same auth); the page stores the last-seen ts in localStorage and shows new events in a small dismissible panel under the header; textContent only.
- my call: release v0.21.0.

## Open findings

none

## Tests

selftest: notify appends the line and caps at 200; disabled by default does nothing else; command gets env vars and card text is not shell-interpolated (title with $(…) and ;); timeout handled; approval gate triggers a gate event; /api/digest auth + since filter.

## External state

v0.20.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary. Never trigger real desktop notifications or run real notify commands on the user's machine during tests (mock them).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check board.js setup.js; claude plugin test .` -> board.py: selftest passed; 12 tests 0 fail (on d530ede)
- Diff: 14 files changed, 247 insertions(+), 12 deletions(-)
- Commits: d530ede fix: notify log appends, Needs you counts only your waits; 1a0516d feat: notifications on Blocked and ship
- Open findings: none
- [x] optional bell, desktop message or user command when a card ships, is Blocked or hits a gate — selftest with mocked delivery; env-var only, injection title not run
- [x] web shows a since-you-last-looked digest — browser check nt-1280.png, nt-375.png
- [x] notify command is user-set only — setup server only; Never rule in SKILL.md

## Retro

- Slowed us: One fix round: the notify log was rewritten whole on each event and the Needs you badge counted third-party waits.
- Fix waves: 1
- Open findings at ship: none
- Blocked waits: 2

## Release

v0.21.0 (2026-11-28): b2a296c..d530ede. scripts/release.sh 0.21.0.
