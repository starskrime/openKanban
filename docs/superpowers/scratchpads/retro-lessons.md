# Scratchpad: Idea: Retro and lessons learned fed back to the agent

## Card
user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Released by the user with Note: go. Size: project. Idea 12 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md: at ship, one what-went-wrong-or-slowed-us line (fix rounds, blocked reasons, surprises); a periodic `board.py lessons` summary; accepted lessons appended to CLAUDE.md or a project rules file the briefs already include. Who: agent (no repeated mistakes across cards); user (plugin improves with use). Fits: step 8 and scratchpad Release; briefs in flow files; a web Lessons tab. Risks: bad lessons poison later cards, so the user approves each; keep the file short.

## Branch
feat/retro-lessons

## Worktree
.claude/worktrees/retro-lessons

## Head
none yet

## Step
7 Review: fix wave running (hidden characters Must, cap count, fix-wave rule, hook guard, slugs, gitignore message)

## Done
- tasks 1-5 — 643d537, 534d190, c1c47d0, 14e51bd, 8058009 — why: plan; reviews passed per task.
- spec + plan — docs/superpowers/specs/2026-11-28-retro-lessons-design.md, docs/superpowers/plans/2026-11-28-retro-lessons.md — why: project card.

## In flight
none

## Next action
Implementer runs plan tasks 1-5 in the worktree, one commit per task; then per-task review + final review.

## Decisions
- my call: lessons file `.claude/kanban-lessons.md` (committed, short, max ~30 lines) holding only user-accepted lessons; every subagent brief and the lead read it (SKILL.md + flows say: include it in each brief) — why: CLAUDE.md belongs to the user; a separate file keeps the plugin's writes contained.
- my call: at ship, `board.py retro <slug> --line "<what went wrong or slowed us>"` writes `## Retro` into the scratchpad (kept in the archived story), sourced from facts: fix waves in Done, Blocked waits, review findings; lead proposes 0-2 candidate lessons as `Lesson candidate:` lines.
- my call: `board.py lessons` lists candidates across archived stories not yet accepted/rejected, with counts (same lesson seen on several cards ranks first); accept/reject from the terminal (`board.py lessons accept <id>` / `reject <id>`) and from a web Lessons panel (button in the header opens a modal like the card modal); accepting appends to the lessons file with source card links, committed like other board writes; rejecting records it so it is not proposed again.
- my call: never auto-accept; the agent never writes the lessons file directly (Never rule).
- my call (after final review): also enforce it with the hook: deny agent Bash calls that accept/reject lessons, write the lessons files, or call /api/lessons — why: every brief carries the file, so a rule alone is too weak; the user's own terminal and the web panel stay open.
- my call: release v0.20.0.

## Open findings
none

## Tests
selftest per task (in the plan).

## External state
v0.19.0 released.

## Notes
- Lessons from this session worth seeding as candidates (user decides): run multi-step ship commands with set -e (a failed ff-merge let archive run, 2026-11-28); never pkill the user's web server.
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout; browser checks only on a throwaway copy with its own git init, killed by pid. No `timeout` binary.

## Release
none yet

## Ledger
none
