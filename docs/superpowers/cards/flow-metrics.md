# Scratchpad: Idea: Flow metrics (DORA-style)

## Card line

- **Idea: Flow metrics (DORA-style)** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: build. Branch: feat/flow-metrics. Scratchpad: `docs/superpowers/scratchpads/flow-metrics.md`. Idea 6 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Note (you, 2026-11-28): go

## Card

user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Released by the user with Note: go. Size: small. Spec: Idea 6 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md: `board.py metrics` and a web strip: cycle time (Doing to Shipped), cards shipped per week, fix-round rate, blocked time, rollback count, reopened cards. Data from dates and card stories already kept. Risks: small samples; not a score the agent games.

## Done

- metrics + strip — 5d403f9 — why: Idea 6, released by the user with go.
- fix wave — e4190f8 — why: final review Must: cache landed untracked in the main checkout (now in the git dir); honest rollbacks, reopened cycles, per-week span, fix-round match, cheap polling.

## Decisions

- my call: no new timestamps on cards: derive everything from git history of backlog.md and the archived stories (git log -p / --follow on backlog.md, commit dates) — why: the data is already kept, no format change, works for past cards. Doing start = first commit where the card's title line appears under `## Doing`; ship = the commit that adds its line under `## Shipped` (or the archive commit of docs/superpowers/cards/<slug>.md); blocked time = time spans the card sat under `## Blocked`.
- my call: metrics (window: last 30 days, and all time): shipped count and per week; cycle time median and p85 (Doing to Shipped); blocked time total and share; fix-round rate = share of shipped stories whose Done/scratchpad mentions a fix wave (story `## Done` lines with `fix`), stated as an approximation; reopened = shipped titles that later appear again in Backlog/Doing or Follow-up cards that cite them; rollbacks = git tags/releases whose CHANGELOG section has Removed/Reverted or commits starting `Revert`. Each metric prints n (sample size) and "too few cards" under 5.
- my call: `board.py metrics [--json] [--days N]`: plain text table by default; JSON for the web; cache by HEAD sha of backlog.md history in .claude/kanban-metrics.json (gitignored via board.py gitignore lines) so the web call is cheap.
- my call: web: a slim strip under the header (collapsible, remembered in localStorage): Shipped 30d, Median cycle, Blocked share, Fix-round rate, each with n; tooltip/aria text explains each; no scores, no colours that judge. GET /api/metrics (same token rules).
- my call: no agent-facing use (do not feed back into sizing yet) — why: the idea warns against a gamed score.
- my call: release v0.17.0.

## Open findings

none

## Tests

selftest: a git fixture with cards moving Backlog → Doing → Blocked → Doing → Shipped across commits with set dates (GIT_COMMITTER_DATE/GIT_AUTHOR_DATE), assert cycle/blocked values; too-few-cards text; JSON shape; cache invalidation on new commit.

## External state

v0.16.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check board.js; claude plugin test .` -> board.py: selftest passed; 12 tests 0 fail (on c5f3573)
- Diff: 6 files changed, 397 insertions(+)
- Commits: c5f3573 fix: metrics cache in git dir, honest rollbacks, reopened cycles; b6830d8 feat: flow metrics
- Open findings: none
- [x] board.py metrics shows cycle time, shipped per week, fix-round rate, blocked time, rollbacks, reopened — selftest fixture + real-repo run (22 shipped, median 11 min)
- [x] web strip shows them with sample sizes — browser check fm-1280.png, fm-375.png
- [x] data from history already kept, no new card fields — one git log -p pass over backlog.md

## Release

v0.17.0 (2026-11-28): 5d403f9..c5f3573. scripts/release.sh 0.17.0.
