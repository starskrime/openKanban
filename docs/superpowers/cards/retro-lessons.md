# Scratchpad: Idea: Retro and lessons learned fed back to the agent

## Card line

- **Idea: Retro and lessons learned fed back to the agent** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: project. Phase: review. Spec: `docs/superpowers/specs/2026-11-28-retro-lessons-design.md`. Plan: `docs/superpowers/plans/2026-11-28-retro-lessons.md`. Branch: feat/retro-lessons. Scratchpad: `docs/superpowers/scratchpads/retro-lessons.md`. Idea 12 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Note (you, 2026-11-28): go

## Card

user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Released by the user with Note: go. Size: project. Idea 12 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md: at ship, one what-went-wrong-or-slowed-us line (fix rounds, blocked reasons, surprises); a periodic `board.py lessons` summary; accepted lessons appended to CLAUDE.md or a project rules file the briefs already include. Who: agent (no repeated mistakes across cards); user (plugin improves with use). Fits: step 8 and scratchpad Release; briefs in flow files; a web Lessons tab. Risks: bad lessons poison later cards, so the user approves each; keep the file short.

## Done

- fix wave — ddfcf71 — why: final review Must: hidden Unicode in lessons; cap count; fix-wave rule; hook guard; slugs; gitignore message. Scoped check: no Must.
- tasks 1-5 — 643d537, 534d190, c1c47d0, 14e51bd, 8058009 — why: plan; reviews passed per task.
- spec + plan — docs/superpowers/specs/2026-11-28-retro-lessons-design.md, docs/superpowers/plans/2026-11-28-retro-lessons.md — why: project card.

## Decisions

- my call: lessons file `.claude/kanban-lessons.md` (committed, short, max ~30 lines) holding only user-accepted lessons; every subagent brief and the lead read it (SKILL.md + flows say: include it in each brief) — why: CLAUDE.md belongs to the user; a separate file keeps the plugin's writes contained.
- my call: at ship, `board.py retro <slug> --line "<what went wrong or slowed us>"` writes `## Retro` into the scratchpad (kept in the archived story), sourced from facts: fix waves in Done, Blocked waits, review findings; lead proposes 0-2 candidate lessons as `Lesson candidate:` lines.
- my call: `board.py lessons` lists candidates across archived stories not yet accepted/rejected, with counts (same lesson seen on several cards ranks first); accept/reject from the terminal (`board.py lessons accept <id>` / `reject <id>`) and from a web Lessons panel (button in the header opens a modal like the card modal); accepting appends to the lessons file with source card links, committed like other board writes; rejecting records it so it is not proposed again.
- my call: never auto-accept; the agent never writes the lessons file directly (Never rule).
- my call (after final review): also enforce it with the hook: deny agent Bash calls that accept/reject lessons, write the lessons files, or call /api/lessons — why: every brief carries the file, so a rule alone is too weak; the user's own terminal and the web panel stay open.
- my call: release v0.20.0.

## Open findings

- known limit (scoped check, Should): the lessons hook guard (board.py lessons_guard) stops honest mistakes, not an agent that evades it (variable paths, direct python calls); the real protection is that only accepted lessons reach briefs and acceptance happens in the user's web panel or terminal.

## Tests

selftest per task (in the plan).

## External state

v0.19.0 released.

## Notes

- Lessons from this session worth seeding as candidates (user decides): run multi-step ship commands with set -e (a failed ff-merge let archive run, 2026-11-28); never pkill the user's web server.
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest; node --check board.js; claude plugin test .` -> board.py: selftest passed; 12 tests 0 fail (on e79bec7)
- Diff: 11 files changed, 555 insertions(+), 14 deletions(-)
- Commits: e79bec7 fix: lessons refuse hidden characters, honest cap, hook guards accept; fa1fdea v0.20.0: briefs carry lessons, Never rule, docs and changelog; bf6ea20 v0.20.0: web Lessons modal; 09b15ee v0.20.0: /api/lessons; b4ad48b v0.20.0: board.py lessons lists, accepts and rejects candidates; fefcf23 v0.20.0: board.py retro writes a Retro block with lesson candidates
- Open findings: - known limit (scoped check, Should): the lessons hook guard (board.py lessons_guard) stops honest mistakes, not an agent that evades it (variable paths, direct python calls); the real protection is that only accepted lessons reach briefs and acceptance happens in the user's web panel or terminal.
- [x] at ship a what-went-wrong line is written from facts — board.py retro, selftest
- [x] board.py lessons summary; the user approves each lesson — lessons list/accept/reject + web Lessons panel, browser check rl-1280.png, rl-fix-375.png
- [x] accepted lessons reach every brief, file kept short — SKILL.md + flows paste .claude/kanban-lessons.md; cap 28; hidden characters refused

## Release

v0.20.0 (2026-11-28): 643d537..e79bec7. scripts/release.sh 0.20.0.
