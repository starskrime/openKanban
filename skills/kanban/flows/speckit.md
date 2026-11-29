# Flow: GitHub Spec Kit (steps 3 to 8)

Needs Spec Kit in the project (`/kanban setup` runs `specify init`). Its commands exist as skills named with a hyphen (`/speckit-specify`) or a dot (`/speckit.specify`): look at what is installed (`ls .claude/skills .claude/commands 2>/dev/null | grep -i speckit`) and use that form. Where a command asks the user a question, answer it yourself and record "my call"; the board stays autonomous. Spec files are committed.

Start each step with `board.py gate`. Read `.claude/kanban-lessons.md` if it exists and paste its lessons into every subagent brief next to the CLAUDE.md rules. Update the card's `Phase`. Roles come from `board.py config` `models` (see "Roles" in SKILL.md).

## 3. Size
`small` (a few files, no new design): skip step 4 and build with the plain flow's step 6 against the card. `project`: anything else. Write `Size:` on the card. A card with `Follow-up of:` is sized after reading that story (Decisions, Done, Evidence, Release).

## 4. Spec and plan (project only)
First isolate (step 5): `/speckit-specify` may create and check out a git branch, so make the worktree before it and run every Spec Kit command inside the worktree, which leaves the main checkout on main. Then run, in order, each with the `research` role/the `implement` role as fits: `/speckit-specify` (from the card's words), `/speckit-clarify` (every question answered as "my call", written in the spec), `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze` (fix what it flags). They write `specs/NNN-<feature>/`. Link that folder on the card as `Spec:`. Drift check against the user's words on the card. Commit.

Approval gate: run `board.py approval <slug> spec` (exit 0 passes without a project setting `gates`). On exit 1 the card is now Blocked with "Waits on you: approve spec": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve on the board puts it back at the top of Backlog.

## 5. Isolate (before step 4's commands)
Create the worktree in `.claude/worktrees/<slug>` on branch `feat/<slug>` or `fix/<slug>` (`Kind: bug` on the card means `fix/`, `Kind: feature` means `feat/`) from the up-to-date main (`git fetch` when a remote exists, fast-forward main), before any Spec Kit command. If Spec Kit then switches that worktree to its own `NNN-<feature>` branch, keep it and write that name as `Branch:` on the card. Never let it touch the main checkout.

## 6. Build
Before the first run, write `## Done` as the live checklist (SKILL.md "Live checklist"): the plan's tasks on a project card, build, review, tests and ship on a small one; tick it after every report.
`/speckit-implement` in the worktree, driven by `specs/NNN-*/tasks.md`; if a `/speckit-converge` command exists, repeat implement and converge until it says "Converged". The implement step and all code are done by the `implement` role (subagents or native, as its mode says) (give them the command and the tasks file); each implementer runs its own tests (TDD). No per-task review: the one review comes in step 7. Leftovers go to the scratchpad's Open findings. Red tests: root cause, never a patch.

## 7. Review
Strike the card, then `board.py move <slug> review` (Phase: review). `/speckit-analyze` once more for spec/plan/tasks consistency. The review runs here: small card, 1 review on the `review` model; project card, 1 whole-branch review on the `final_review` model. At most one fix round, only if it finds something; the lead checks each fix itself, in its own context (no scoped-check subagent). A small card uses 2 or 3 agents. Rebase onto main, then `board.py move <slug> qa` (Phase: qa). Run the project's test command (config `tests`; empty: the command CLAUDE.md names) yourself on the rebased tip; evidence before you claim green. Green: Ship from QA. A finding or a red run: `board.py move <slug> doing`, Phase back to the build step. Commit checkpoints only (see SKILL.md).

## 8. Ship
Approval gates, before anything is merged or pushed: run `board.py approval <slug> dependency`, then `... migration`, then `... ship` (each exits 0 when its gate is off, not touched, or approved). On exit 1 the card is Blocked with "Waits on you: approve <gate>": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve puts it back at the top of Backlog and the next pick resumes it here.

The branch is rebased (step 7); run `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` (writes `## Evidence` from git and test output), fill the scratchpad's `## Release` (the CHANGELOG notes), run `board.py retro <slug> --line "<what slowed us, a fact; \"Nothing slowed us.\" is allowed>" [--candidate "<lesson>"]` (0-2 candidates, only from this card's fix waves, blocked waits or surprises; reuse the wording of a candidate or lesson that `board.py lessons` prints), commit the scratchpad on main (`ship` refuses a dirty main), then `board.py ship <slug>` (one card at a time: rebase, retest, version from Kind and branch, CHANGELOG, release.sh, then `board.py archive`, which needs the card still in QA; see SKILL.md), push. A step an agent cannot do goes to the card's Blocked note. When shipped: card out of QA, line `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, after the merge and push run `board.py cleanup <branch>` from the main checkout (it must print Clean), and clean the original `feat/<slug>` too if Spec Kit switched branches, commit. The `specs/` folder stays. Then `board.py notify shipped "<title>" --detail "<version>" --slug <slug>`. Moving a card to Blocked by hand: `board.py notify blocked "<title>" --detail "<what it waits for>" --slug <slug>`.
If config `graphify` is true, run `graphify update .` after the merge.

Roles come from `board.py config` `models`. Agent models come strictly from `board.py config` `models`; never use another model for a role.
Optional: with `steps: true` in kanban.json, log each framework step with `board.py step` (see `board.py brief`).
