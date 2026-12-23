# Flow: BMAD Method (steps 3 to 8)

Needs BMAD in the project (`/kanban setup` installs it). Names differ between v6 and v7: list what is installed (`ls .claude/skills .claude/commands 2>/dev/null | grep -i bmad`) and use the names present. Answer every question an agent or workflow asks as "my call". `_bmad/` and `_bmad-output/` are committed. Everything not listed here is as SKILL.md steps 3 to 8 say.

## 3. Size
A `small` card skips step 4 and uses a build skill that takes a plain change (v7: `bmad-build`) or the plain flow's step 6.

## 4. Spec and plan (project only)
Map the card onto BMAD's phases with the skills that exist: clarify (analyst: brainstorming or product brief), plan (PM: PRD), architecture (architect), then stories (PO or sprint planning). Outputs stay in `_bmad-output/`: link them on the card, drift-check against the user's words, commit, then the `spec` approval gate.

## 6. Build
Per story, through the `openkanban:implementer` skill, the dev skill in the worktree (v6 `dev-story`; v7 `bmad-agent-dev` or `bmad-build`), run inline since the card agent has no subagents.

## 7. Review
`board.py move <slug> review`, the read-only `openkanban:reviewer` agent and the `openkanban:final-reviewer` skill, then SKILL.md step 7 (`board.py move <slug> qa`). Skip BMAD's retrospective skill: the board's Shipped line is the record.

## 8. Ship
SKILL.md step 8 (`board.py retro`, `board.py ship` which runs `board.py archive`).
