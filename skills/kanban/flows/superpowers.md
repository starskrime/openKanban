# Flow: Superpowers (steps 3 to 8)

Needs the `superpowers` plugin (`/kanban setup` installs it). Where a Superpowers skill asks the user a question, answer it as "my call"; a pause wins over "do not stop between tasks". Everything not listed here is as SKILL.md steps 3 to 8 say.

## 4. Spec and plan (project only)
1. `superpowers:brainstorming` with the questions opted out: write `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` straight from the card and the code, each assumption a "my call"; run its builder check and settle its "theirs" pile yourself.
2. `superpowers:writing-plans` -> `docs/superpowers/plans/YYYY-MM-DD-<topic>.md`.
3. Drift check against the user's words on the card; link spec and plan on the card; commit; then the `spec` approval gate (SKILL.md step 4).

## 5. Isolate
`superpowers:using-git-worktrees`, with SKILL.md step 5's branch and path.

## 6. Build
Skills are a toolbox: `superpowers:test-driven-development` for code, `superpowers:brainstorming` for an unclear ask, `superpowers:writing-plans` and `superpowers:executing-plans` (inline: the card agent has no subagents) for a multi-task card, each task through the `openkanban:implementer` skill. Red tests go to `superpowers:systematic-debugging`: root cause, never a patch. Review limits override Superpowers' loops: no per-task review, the `openkanban:reviewer` and `openkanban:final-reviewer` skills once each, at most one fix round; leftovers go to the scratchpad's Open findings.

## 7. Review
After `board.py move <slug> review` the Lead dispatches the read-only `openkanban:reviewer` agent; then the `openkanban:final-reviewer` skill once with `superpowers:requesting-code-review`; handle findings with `superpowers:receiving-code-review` in one fix round only if needed. Then `board.py move <slug> qa` as SKILL.md step 7 says, with `superpowers:verification-before-completion` before any claim of green.

## 8. Ship
`superpowers:finishing-a-development-branch`; the choice is always "merge locally". Then SKILL.md step 8 as written: `board.py retro` and `board.py ship` (which runs `board.py archive`) included.
