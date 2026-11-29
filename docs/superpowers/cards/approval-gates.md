# Scratchpad: Idea: Approval gates by risk

## Card line

- **Idea: Approval gates by risk** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: build. Branch: feat/approval-gates. Scratchpad: `docs/superpowers/scratchpads/approval-gates.md`. Idea 4 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Note (you, 2026-11-28): go

## Card

user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Released by the user with Note: go. Size: small. Spec: Idea 4 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md: `gates` in kanban.json (e.g. spec, ship, migration, dependency): a card that reaches a listed gate goes to Blocked with "Waits on you: approve X", and the user approves from the web board. Default stays fully autonomous (empty). Approval must change what the gate allows, not just log assent.

## Done

- gates — 35720f4 — why: Idea 4, released by the user with go.
- fix wave — 43d11e8 — why: final review Must: approved cards restarted at Size; exit codes; no self-approval rule; terminal approve; gate read from fields. Scoped check: correct.

## Decisions

- my call: `.claude/kanban.json` key `gates`: list from {spec, ship, dependency, migration}; default [] (absent = []); `board.py config` returns it.
- my call: `board.py approval <slug> <gate>` (exit 0 = may pass, 1 = blocked): passes when the gate is not in `gates`, or the card has a line `  Approved (you, YYYY-MM-DD): <gate>`; otherwise it moves the card from Doing to Blocked with "Waits on you: approve <gate> — <reason>." (reason from `--why`), keeps Branch/Scratchpad, commits backlog.md (board-line-safe save_board), prints the refusal. For `dependency` and `migration` board.py decides itself from `git diff --name-only <merge-base>..<branch>`: dependency = manifest/lock files (package.json, package-lock.json, pnpm-lock.yaml, yarn.lock, requirements*.txt, pyproject.toml, poetry.lock, Pipfile*, go.mod, go.sum, Cargo.toml, Cargo.lock, Gemfile*, composer.*); migration = any path segment `migrations` / `migrate` or `*.sql`; when nothing matches the gate passes. Reuse the default-branch helper from v0.15.0.
- my call: web board: a Blocked card that waits for approval shows an `Approve <gate>` button (and the existing Respond/Edit/Remove); POST /api/approve {slug, gate} (X-Token, CSP rules as the other APIs) writes the Approved line, moves the card back to the top of Backlog so the next pick resumes it at its Phase (pick resumes cards that have a Branch), records a web event "approved <gate> on <title>" like the other events.
- my call: flows (skills/kanban/flows/*.md) + SKILL.md: end of step 4 `board.py approval <slug> spec`; start of step 8 `board.py approval <slug> dependency`, `... migration`, `... ship` (each: exit 1 → the card is Blocked, pick the next card). Setup (setup.md and the setup page) offers gates with the default none; keep it to a short checkbox list.
- my call: release v0.16.0.

## Open findings

none

## Tests

selftest cases: no gates → pass; listed gate without approval → Blocked with the waits line and exit 1; Approved line → pass; dependency/migration detection on a git fixture; /api/approve writes the line and moves the card; bad gate name refused.

## External state

v0.15.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check board.js setup.js; claude plugin test .` -> board.py: selftest passed; 12 tests 0 fail (on 1da0bd0)
- Diff: 12 files changed, 251 insertions(+), 14 deletions(-)
- Commits: 1da0bd0 fix: approved cards resume, approval exit codes, terminal approve; 042a60e feat: approval gates by risk
- Open findings: none
- [x] listed gate blocks the card with Waits on you: approve X — selftest + browser check ag-1280.png
- [x] Approve on the web board lets that gate pass and the card resumes at its phase — selftest (Resume pick, approve_card) + scoped review
- [x] default empty gates change nothing — selftest

## Release

v0.16.0 (2026-11-28): 35720f4..1da0bd0. scripts/release.sh 0.16.0.
