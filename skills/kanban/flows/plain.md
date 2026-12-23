# Flow: no framework (steps 3 to 8)

No framework tools; everything is as SKILL.md steps 3 to 8 say, plus:

## 4. Plan (project only)
Write a short plan in the card's scratchpad (goal, one-commit tasks, files, how to check each), re-read the user's words on the card and fix the plan where it drifts, commit, then the `spec` approval gate.

## 6. Build
The `openkanban:implementer` skill once per plan task, in the worktree.

## 7. Review
`board.py move <slug> review`, the read-only `openkanban:reviewer` agent, then the `openkanban:final-reviewer` skill, rebase, `board.py move <slug> qa`; a finding or red run goes back with `board.py move <slug> doing`.

## 8. Ship
As SKILL.md step 8: `board.py retro`, then `board.py ship` (which runs `board.py archive`).
