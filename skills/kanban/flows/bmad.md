# Flow: BMAD Method (steps 3 to 8)

Needs BMAD in the project (`/kanban setup` installs it). Names differ between v6 and v7, so list what is installed first: `ls .claude/skills .claude/commands 2>/dev/null | grep -i bmad`, and use the names present. Where an agent or workflow asks the user something, answer it yourself and record "my call"; the board stays autonomous. `_bmad/` and `_bmad-output/` are committed.

Start each step with `board.py gate`. Read `.claude/kanban-lessons.md` if it exists and paste its lessons into every subagent brief next to the CLAUDE.md rules. Update the card's `Phase`. Roles come from `board.py config` `models` (see "Roles" in SKILL.md).

## 3. Size
`small` (a few files, no new design): skip step 4; use a build skill that takes a plain change (v7: `bmad-build`) or the plain flow's step 6. `project`: anything else. Write `Size:` on the card. A card with `Follow-up of:` is sized after reading that story (Decisions, Done, Evidence, Release).

## 4. Spec and plan (project only)
Map the card onto BMAD's phases with the skills that exist: clarify (analyst; brainstorming or product brief), plan (PM: PRD), architecture (architect), then stories/tickets (PO or sprint planning). Outputs go where BMAD puts them (`_bmad-output/`); link them on the card. Drift check against the user's words. Commit.

Approval gate: run `board.py approval <slug> spec` (exit 0 passes without a project setting `gates`). On exit 1 the card is now Blocked with "Waits on you: approve spec": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve on the board puts it back at the top of Backlog.

## 5. Isolate
Branch `feat/<slug>` or `fix/<slug>` (`Kind: bug` on the card means `fix/`, `Kind: feature` means `feat/`) from the up-to-date main (`git fetch` when a remote exists, fast-forward main), then `git worktree add -b <branch> .claude/worktrees/<slug> main`. Write `Branch:` on the card.

## 6. Build
For each story, the dev agent/skill (v6 `dev-story`; v7 `bmad-agent-dev` or `bmad-build`), in the worktree. Anything about tests by the `tests` role only, running config `tests`. Each story gets **one** review (BMAD's code review skill, `bmad-code-review` where present, run as the `review` role) and **at most one** fix round; leftovers go to the scratchpad's Open findings. Red tests: root cause, never a patch.

## 7. Review
Strike the card. When the build is done and the step tests are green, `board.py move <slug> review` (Phase: review; the `final_review` and `review` roles work it in this column). Then dispatch the `final_review` role (BMAD `code-review`) and the `tests` role in one message, as an unordered pair; the card stays in Review while both run. Both report; one fix wave, one scoped check (after the fix wave, `board.py move <slug> qa`, Phase: qa; the `tests` role works it, and the post-review tests run in QA). The `tests` role (subagent or native, as its mode says) runs the full tests; evidence before you claim green. Green continues to Ship from QA; a finding or a red run: `board.py move <slug> doing`, Phase back to the build step. If BMAD has a retrospective skill, skip it: the board's Shipped line is the record.

## 8. Ship
Approval gates, before anything is merged or pushed: run `board.py approval <slug> dependency`, then `... migration`, then `... ship` (each exits 0 when its gate is off, not touched, or approved). On exit 1 the card is Blocked with "Waits on you: approve <gate>": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve puts it back at the top of Backlog and the next pick resumes it here.

Rebase the branch onto main, the `tests` role reruns the tests on the rebased branch and logs `board.py step <slug> tests --note "<command> -> <result> on <rebased sha>"` (the lead never runs them), then log the verification step again on that sha (`evidence` and `approval <slug> ship` refuse when the latest `tests` or verification entry names another sha), then run `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` (writes `## Evidence` from git and test output), then `git merge --ff-only`, push, then each step in config `release`. A step an agent cannot do goes to the card's Blocked note. When shipped: `## Release` filled, `board.py retro <slug> --line "<what slowed us, a fact; \"Nothing slowed us.\" is allowed>" [--candidate "<lesson>"]` (0-2 candidates, only from this card's fix waves, blocked waits or surprises; reuse the wording of a candidate or lesson that `board.py lessons` prints), then `board.py archive <slug>` run while the card is still in QA (scratchpad to `docs/superpowers/cards/<slug>.md`, trimmed), card out of QA, line `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, after the merge and push run `board.py cleanup <branch>` (it must print Clean), commit. Then `board.py notify shipped "<title>" --detail "<version>"`. Moving a card to Blocked by hand: `board.py notify blocked "<title>" --detail "<what it waits for>"`.
If config `graphify` is true, run `graphify update .` after the merge.

## Steps (board.py step)
In this order: `analyst`, `pm`, `architect`, `po` (project only; the `--note` names the BMAD skill or agent actually used, as v6 and v7 differ), `using-git-worktrees` (lead), `dev` (`implement` role, per story), `tests` (tests role), `code-review` (per story, then the final review), `verification` (lead).

Rules for every step: invoke the skill or command, run it, then `board.py step <slug> <name> --note "<proof>"` right after it ran; never log a step you did not run. Steps go in this order; `board.py step` refuses one whose earlier step is missing. `board.py brief <slug> <step> [--role <role>]` prints the brief header (`Invoke first:` and the step line); the full template is under "Roles" in SKILL.md. `--skip "<why>"` (15+ characters) logs a step as skipped and is for a hot fix or a step that does not apply; never for `tests`, `verification` or `finishing-a-development-branch`. `--skip-planning "<why>"` skips the planning steps of a hot fix (`Kind: bug`, `Hot fix:` note). A card begun before steps existed: `--adopt a,b` marks earlier steps as adopted, only on a scratchpad with no `## Steps`, never `tests`, `verification` or `finishing-a-development-branch`. `evidence` and `approval <slug> ship` refuse while a required step is missing.
