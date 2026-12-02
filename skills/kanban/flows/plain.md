# Flow: no framework (steps 3 to 8)

No framework tools; everything is as SKILL.md steps 3 to 8 say, plus:

## 4. Plan (project only)
Write a short plan in the card's scratchpad (goal, one-commit tasks, files, how to check each), re-read the user's words on the card and fix the plan where it drifts, commit, then the `spec` approval gate.

## 6. Build
One `implement` run per plan task (or the lead for a few-line change) in the worktree; each brief ends with the reply rule in `### implement`.

## 7. Review
`board.py move <slug> review` (a separate review only on a risk trigger, else the lead checks the diff against the `Accept:` items), rebase, `board.py move <slug> qa`; a finding or red run goes back with `board.py move <slug> doing`.

## 8. Ship
As SKILL.md step 8: `board.py retro`, then `board.py ship` (which runs `board.py archive`).
