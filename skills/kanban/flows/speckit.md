# Flow: GitHub Spec Kit (steps 3 to 8)

Needs Spec Kit in the project (`/kanban setup` runs `specify init`). Its commands exist as skills named with a hyphen (`/speckit-specify`) or a dot (`/speckit.specify`): look at what is installed (`ls .claude/skills .claude/commands 2>/dev/null | grep -i speckit`) and use that form. Where a command asks the user a question, answer it yourself and record "my call"; the board stays autonomous. Spec files are committed.

Start each step with `board.py gate`. Update the card's `Phase`. Roles come from `board.py config` `models` (see "Roles" in SKILL.md).

## 3. Size
`small` (a few files, no new design): skip step 4 and build with the plain flow's step 6 against the card. `project`: anything else. Write `Size:` on the card.

## 4. Spec and plan (project only)
First isolate (step 5): `/speckit-specify` may create and check out a git branch, so make the worktree before it and run every Spec Kit command inside the worktree, which leaves the main checkout on main. Then run, in order, each with the `research` role/the `implement` role as fits: `/speckit-specify` (from the card's words), `/speckit-clarify` (every question answered as "my call", written in the spec), `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze` (fix what it flags). They write `specs/NNN-<feature>/`. Link that folder on the card as `Spec:`. Drift check against the user's words on the card. Commit.

## 5. Isolate (before step 4's commands)
Create the worktree in `.claude/worktrees/<slug>` on branch `feat/<slug>` or `fix/<slug>` from the up-to-date main (`git fetch` when a remote exists, fast-forward main), before any Spec Kit command. If Spec Kit then switches that worktree to its own `NNN-<feature>` branch, keep it and write that name as `Branch:` on the card. Never let it touch the main checkout.

## 6. Build
`/speckit-implement` in the worktree, driven by `specs/NNN-*/tasks.md`; if a `/speckit-converge` command exists, repeat implement and converge until it says "Converged". The implement step and all code are done by the `implement` role (subagents or native, as its mode says) (give them the command and the tasks file); anything about tests by the `tests` role only, running config `tests`. Each task gets **one** review (the `review` role) and **at most one** fix round; leftovers go to the scratchpad's Open findings. Red tests: root cause, never a patch.

## 7. Review
Strike the card. Phase: review. `/speckit-analyze` once more for spec/plan/tasks consistency, then one review of the whole branch (the `final_review` role), one fix wave, one scoped check. The `tests` role (subagent or native, as its mode says) runs the full tests; evidence before you claim green.

## 8. Ship
Rebase the branch onto main, rerun the tests, state `Tests passed: <command> on <rebased sha>`, after the tests pass on the rebased sha, run `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` (writes `## Evidence` from git and test output), then `git merge --ff-only`, push, then each step in config `release`. A step an agent cannot do goes to the card's Blocked note. When shipped: `## Release` filled, `board.py archive <slug>` run while the card is still in Doing (scratchpad to `docs/superpowers/cards/<slug>.md`, trimmed), card out of Doing, line `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, after the merge and push run `board.py cleanup <branch>` from the main checkout (it must print Clean), and clean the original `feat/<slug>` too if Spec Kit switched branches, commit. The `specs/` folder stays.
If config `graphify` is true, run `graphify update .` after the merge.
