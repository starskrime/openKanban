# Flow: GitHub Spec Kit (steps 3 to 8)

Needs Spec Kit in the project (`/kanban setup` runs `specify init`). Its commands are skills named with a hyphen (`/speckit-specify`) or a dot (`/speckit.specify`): check which with `ls .claude/skills .claude/commands 2>/dev/null | grep -i speckit`. Answer every question a command asks as "my call". Spec files are committed. Everything not listed here is as SKILL.md steps 3 to 8 say.

## 3. Size
A `small` card skips step 4 and builds as the plain flow's step 6.

## 4 and 5. Isolate first, then spec and plan (project only)
`/speckit-specify` may create and check out a git branch, so make the worktree (SKILL.md step 5) before it and run every Spec Kit command inside the worktree; never let one touch the main checkout, which stays on main. If Spec Kit switches the worktree to its own `NNN-<feature>` branch, keep it and write that name as `Branch:`. Run in order, invoking the `openkanban:researcher` or `openkanban:implementer` skill as fits: `/speckit-specify` (from the card's words), `/speckit-clarify` (answers written in the spec as "my call"), `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze` (fix what it flags). They write `specs/NNN-<feature>/`: link it on the card as `Spec:`, drift-check against the user's words, commit, then the `spec` approval gate.

## 6. Build
`/speckit-implement` in the worktree, driven by `specs/NNN-*/tasks.md`, through the `openkanban:implementer` skill; if `/speckit-converge` exists, repeat implement and converge until it says "Converged".

## 7. Review
Run `/speckit-analyze` once more for spec, plan and tasks consistency and fix what it flags, then `board.py move <slug> review`; next come the read-only `openkanban:reviewer` agent and the `openkanban:final-reviewer` skill, then SKILL.md step 7 (`board.py move <slug> qa`).

## 8. Ship
SKILL.md step 8 (`board.py retro`, `board.py ship` which runs `board.py archive`); also clean the original `feat/<slug>` if Spec Kit switched branches. The `specs/` folder stays.
