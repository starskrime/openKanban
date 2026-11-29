# Scratchpad: Web board still shows claude-kanban

## Card line

- ~~**Web board still shows claude-kanban**~~ (asked 2026-11-28) — user: "kanban web still shows claude-kanban.". Size: small. Phase: review. Scratchpad: `docs/superpowers/scratchpads/web-project-name.md`.
  Prompt: The web board header shows claude-kanban, not openKanban. The project name comes from os.path.basename(root) in board.py, so it shows the folder name; derive it from the git remote's repo name (origin URL, minus any .git suffix) and fall back to the folder name when there is no remote. No folder rename; works for any user's project. Done when, with this folder still named claude-kanban and origin pointing at starskrime/openKanban, the header reads openKanban, and a repo with no remote shows its folder name.

## Card

user: "kanban web still shows claude-kanban." (asked 2026-11-28). Size: small. No spec or plan.
(The rest of that card's words, about Start/Running and the toggle, shipped in v0.24.0; this card is only the name.)

## Prompt

The web board header shows claude-kanban, not openKanban. The project name comes from os.path.basename(root) in board.py, so it shows the folder name; derive it from the git remote's repo name (origin URL, minus any .git suffix) and fall back to the folder name when there is no remote. No folder rename; works for any user's project. Done when, with this folder still named claude-kanban and origin pointing at starskrime/openKanban, the header reads openKanban, and a repo with no remote shows its folder name.

## Steps

- 1 using-git-worktrees — 2026-11-29T09:22:44 — worktree .claude/worktrees/web-project-name on fix/web-project-name from main 29bd9cb
- 2 test-driven-development — 2026-11-29T09:24:43 — 73aee24: red NameError project_name -> green selftest passed (implementer report)
- 3 tests — 2026-11-29T09:26:05 — selftest; node --check; plugin validate; plugin test -> selftest passed; node --check clean; validate passed; plugin test 22 pass 0 fail on 73aee24
- 4 requesting-code-review — 2026-11-29T09:28:25 — final_review opus on 29bd9cb..73aee24: Must 0, Should 1 (credential tail leaks for path-less https://u:tok@host), Nice 3 (git per poll, odd segments ./../.git/port/query, percent-encoding)
- 5 receiving-code-review — 2026-11-29T09:32:59 — one fix wave b2e23c6: all 4 accepted after verifying board.py:155-161 — userinfo/port/query dropped, ./../.git/numeric skipped, unquote, name once per server; selftest red->green
- 6 tests — 2026-11-29T09:34:30 — selftest; node --check; plugin validate; plugin test -> selftest passed; node --check clean; validate passed; test 22 pass 0 fail on de91dcb
- 7 verification-before-completion — 2026-11-29T09:34:50 — on de91dcb: project_name(main checkout, folder claude-kanban)=openKanban; no-remote repo=folder name; https://u:secrettok@host:8443 -> folder name, no token; both routes use the once-per-server value (board.py:3160,3225,3239); tests role green on de91dcb
- 8 finishing-a-development-branch — 2026-11-29T09:35:10 — merge locally: main fast-forwarded to de91dcb

## Done

- project_name(root) from origin URL, used at /api/setup and /api/board, selftest cases — 73aee24 — why: header showed the folder name

## Decisions

- my call: Size small — one helper in board.py plus two call sites (board.py:3209, 3223) and a selftest; no new design.
- my call: fix/ branch — the user reported it as wrong output.
- my call: drift check native — the prompt adds only the mechanism (origin URL) and the fallback, both implied by "still shows claude-kanban"; nothing dropped.

## Open findings

none (all four final-review findings fixed in de91dcb)

## Tests

selftest; node --check; plugin validate; plugin test -> all green (22/0) on 73aee24 (tests role)

## External state

main at de91dcb; release v0.24.1 by scripts/release.sh

## Notes

- Name set at skills/kanban/board.py:3209 and :3223 as os.path.basename(root); selftest asserts it at :4105.

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed; node --check clean; validate passed; test 22 pass 0 fail on de91dcb (on de91dcb)
- Diff: 1 file changed, 39 insertions(+), 4 deletions(-)
- Commits: de91dcb fix: project name drops credentials, odd segments; computed once per server; 194ff39 fix: web board names the project after its git remote
- Open findings: Final review (all accepted, in the fix wave): Should board.py:157-158 path-less https://u:tok@host leaks tok; Nice git per 2s poll; Nice ./../.git/port/?query segments; Nice percent-encoding.
- [x] header reads openKanban in folder claude-kanban — project_name(main checkout)=openKanban on de91dcb
- [x] no remote shows folder name — no-remote repo -> its folder name; selftest case board.py:4124
- [x] no credential leak — https://u:secrettok@host:8443 -> folder name; selftest asserts no @ or tok

## Retro

- Slowed us: The first cut parsed the remote URL naively; review caught a credential tail leaking for path-less https URLs, fixed in one wave.
- Fix waves: 0
- Open findings at ship: none (all four final-review findings fixed in de91dcb)
Lesson candidate: Anything derived from a git remote URL must drop userinfo before it reaches a page.

## Release

v0.24.1, 2026-11-29, commits 194ff39..de91dcb
