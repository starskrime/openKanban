# Scratchpad: Rename the project to openKanban

## Card line

- **Rename the project to openKanban** (asked 2026-11-28) — user: "i want rename project to openKanban from project till github, everthin gwhat we have claude-kanbane to openKanban". Size: small. Phase: ship. Branch: feat/rename-openkanban. Scratchpad: `docs/superpowers/scratchpads/rename-openkanban.md`. Waits on user: run `gh repo rename openKanban -R starskrime/claude-kanban`, then move this card back to Backlog (Unblock) so the board ships v0.9.0 from branch feat/rename-openkanban (ready, reviewed, tests passed on f6248c2); after that, optionally rename the local folder (steps in the card scratchpad).
  Prompt: Rename the project from claude-kanban to openKanban everywhere, from the repo itself through to GitHub: replace every claude-kanban in names, URLs (homepage and repository in .claude-plugin/plugin.json), README, CHANGELOG, docs, the update check that queries starskrime/claude-kanban releases, scripts/release.sh and tests; renaming the GitHub repository and the local folder are actions on the user's account and machine, so the board prepares them and puts them in Blocked with the exact commands. Keep the marketplace kanban-plugins, the plugin name kanban and the /kanban command (the user's words do not ask to change them), and existing installs must keep working through GitHub's redirect. Done when grep finds no claude-kanban left except old changelog history or deliberate redirect notes, the tests pass, and the update check points at starskrime/openKanban.

## Card

user: "i want rename project to openKanban from project till github, everthin gwhat we have claude-kanbane to openKanban" (asked 2026-11-28). Size: small. Spec/plan: none (small).

## Prompt

Rename the project from claude-kanban to openKanban everywhere, from the repo itself through to GitHub: replace every claude-kanban in names, URLs (homepage and repository in .claude-plugin/plugin.json), README, CHANGELOG, docs, the update check that queries starskrime/claude-kanban releases, scripts/release.sh and tests; renaming the GitHub repository and the local folder are actions on the user's account and machine, so the board prepares them and puts them in Blocked with the exact commands. Keep the marketplace kanban-plugins, the plugin name kanban and the /kanban command (the user's words do not ask to change them), and existing installs must keep working through GitHub's redirect. Done when grep finds no claude-kanban left except old changelog history or deliberate redirect notes, the tests pass, and the update check points at starskrime/openKanban.

## Done

- reviews: task review approve (nit 'an' fixed); final review ready, no must; validation passed; f6248c2 adds CHANGELOG [0.9.0] + grammar.
- tests + rename ce3ec7d — why: the user wants claude-kanban renamed to openKanban everywhere; 7 living files, RELEASES_URL and MARKER renamed, OLD_MARKER keeps old .gitignore blocks, README redirect note; implementer also renamed the update-check cache folder and User-Agent (harmless). selftest passed.

## Decisions

- my call: 17 occurrences in 9 files (git grep, excluding backlog.md): .claude-plugin/plugin.json, .gitignore, README.md, docs/spec-0.2.0.md, docs/spec.md, docs/superpowers/specs/2026-11-28-browser-pages-ux-design.md, skills/kanban/board.py, skills/kanban/setup.md, skills/kanban/web/setup.js.
- my call: dated history stays as written (CHANGELOG past entries, docs/spec-0.2.0.md, dated docs/superpowers/specs|plans|cards, docs/audits) — they record what was true then; living files are renamed (README, docs/spec.md, plugin.json, board.py, setup.md, setup.js, .gitignore).
- my call: `board.py gitignore` writes the marker `# openKanban` and still recognises the old `# claude-kanban` block in users' .gitignore (no duplicate block).
- my call: update check URL -> api.github.com/repos/starskrime/openKanban/releases/latest.
- my call: keep marketplace `kanban-plugins`, plugin `kanban`, `/kanban` (words do not ask).
- my call: renaming the GitHub repo and the local folder are user actions. Order: build + review on the branch, then the card goes to Blocked "Waits on user: gh repo rename openKanban -R starskrime/claude-kanban" (and the folder move, after Claude Code is closed); after that, ship v0.9.0 (homepage/update URLs would 404 before the rename; GitHub redirects old -> new only).
- my call: release v0.9.0.

## Open findings

none

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.8.0 released. GitHub repo renamed to starskrime/openKanban by the lead on the user's go-ahead (2026-11-28).

## Notes

- User steps (from the final review), in order:
  1. gh repo rename openKanban -R starskrime/claude-kanban
  2. (optional) git remote set-url origin https://github.com/starskrime/openKanban.git — the redirect works without it. Then unblock the card; the board ships v0.9.0 and runs cleanup.
  3. After the ship: stop the web board (python3 skills/kanban/board.py serve stop) and quit Claude Code.
  4. mv ~/Desktop/claude-kanban ~/Desktop/openKanban && cd ~/Desktop/openKanban && git worktree repair && git worktree prune
  5. (optional, keeps resume history) mv ~/.claude/projects/-Users-bakirtalibov-Desktop-claude-kanban ~/.claude/projects/-Users-bakirtalibov-Desktop-openKanban ; reopen claude in the new folder and trust it.
- Never create a new repo named starskrime/claude-kanban: it would break the redirect existing installs rely on.
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.
- Ship flow: rebase, rerun tests, "Tests passed: <cmd> on <sha>", ff, push (release.sh), `python3 skills/kanban/board.py cleanup <branch>`.

## Release

v0.9.0 (2026-11-28). The user said "you do everything": the lead ran `gh repo rename openKanban -R starskrime/claude-kanban` and set origin to https://github.com/starskrime/openKanban.git (old URL redirects: API 200). Commits: feat: rename the project to openKanban, docs: 0.9.0 changelog; grammar. Released with scripts/release.sh 0.9.0; cleaned with board.py cleanup.
