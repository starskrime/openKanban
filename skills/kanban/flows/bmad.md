# Flow: BMAD Method (steps 3 to 8)

For projects already on BMAD (`/kanban setup` no longer offers it). Names differ between v6 and v7: your brief lists the files found for each phase, so Read and follow those; for a phase it lists none, look with `ls .claude/skills .claude/commands 2>/dev/null | grep -i bmad` and Read the one that fits. Answer every question an agent or workflow asks as "my call". `_bmad/` and `_bmad-output/` are committed. Everything not listed here is as card.md steps 3 to 8 say.

## 3. Size
A `small` card skips step 4 and uses a build skill that takes a plain change (v7: `bmad-build`) or the plain flow's step 6.

## 4. Spec and plan (project only)
Map the card onto BMAD's phases with the skills that exist: clarify (analyst: brainstorming or product brief), plan (PM: PRD), architecture (architect), then stories (PO or sprint planning). Outputs stay in `_bmad-output/`: link them on the card, drift-check against the user's words, commit, then the `spec` approval gate.

## 6. Build
Per story, by the `openkanban:implementer` rules, the dev skill in the worktree (v6 `dev-story`; v7 `bmad-agent-dev` or `bmad-build`), run inline since the card agent has no subagents.

## 7. Review
`board.py move <slug> review`, the read-only `openkanban:reviewer` agent, then card.md step 7 (`board.py move <slug> qa`). Skip BMAD's retrospective skill: the board's Shipped line is the record.

## 8. Ship
card.md step 8 (`board.py retro`, `board.py ship` which runs `board.py archive`).
