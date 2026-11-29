# Flow: no framework (steps 3 to 8)

Start each step with `board.py gate`. Read `.claude/kanban-lessons.md` if it exists and paste its lessons into every subagent brief next to the CLAUDE.md rules. Update the card's `Phase` at each step. Roles come from `board.py config` `models` (see "Roles" in SKILL.md).

## 3. Size
`small` (a few files, no new design: skip step 4) or `project`. Write `Size:` on the card. A card with `Follow-up of:` is sized after reading that story (Decisions, Done, Evidence, Release).

## 4. Plan (project only)
Write a short plan in the card's scratchpad (goal, tasks of one commit each, files, how to check each). Re-read the user's words on the card and fix the plan where it drifts. Commit.

Approval gate: run `board.py approval <slug> spec` (exit 0 passes without a project setting `gates`). On exit 1 the card is now Blocked with "Waits on you: approve spec": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve on the board puts it back at the top of Backlog.

## 5. Isolate
Branch `feat/<slug>` or `fix/<slug>` (`Kind: bug` on the card means `fix/`, `Kind: feature` means `feat/`) from the up-to-date main (`git fetch` when a remote exists, fast-forward main), then `git worktree add -b <branch> .claude/worktrees/<slug> main`. Write `Branch:` on the card.

## 6. Build
One `implement` role run (subagent or native, as its mode says) per task, in the worktree. Each brief gives the card text, the task, the files, the CLAUDE.md rules, and ends: **"Reply in <=10 lines: what changed (files), test result, open issues."** Anything about tests goes to the `tests` role (subagent or native, as its mode says), which runs config `tests` (empty: the command CLAUDE.md names). Each task gets **one** review (the `review` role, spec and quality together) and **at most one** fix round, with no re-review; leftovers go into the scratchpad's Open findings. Red tests: find the root cause, never patch around it.

## 7. Review
Strike the card. When the build is done and the step tests are green, `board.py move <slug> review` (Phase: review; the `final_review` and `review` roles work it in this column). Then dispatch the `final_review` role (the `final-review` step) and the `tests` role in one message, as an unordered pair; the card stays in Review while both run. Both report; one fix wave, one scoped check that each finding is fixed (after the fix wave, `board.py move <slug> qa`, Phase: qa; the `tests` role works it, and the post-review tests run in QA). The `tests` role (subagent or native, as its mode says) runs the full tests; you need evidence before you claim green. Green continues to Ship from QA; a finding or a red run: `board.py move <slug> doing`, Phase back to the build step.

## 8. Ship
Approval gates, before anything is merged or pushed: run `board.py approval <slug> dependency`, then `... migration`, then `... ship` (each exits 0 when its gate is off, not touched, or approved). On exit 1 the card is Blocked with "Waits on you: approve <gate>": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve puts it back at the top of Backlog and the next pick resumes it here.

Rebase the branch onto main, the `tests` role reruns the tests on the rebased branch and logs `board.py step <slug> tests --note "<command> -> <result> on <rebased sha>"` (the lead never runs them), then log the verification step again on that sha (`evidence` and `approval <slug> ship` refuse when the latest `tests` or verification entry names another sha), then run `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` (writes `## Evidence` from git and test output), then `git merge --ff-only`, push, then do each step in config `release`, in order. A step an agent cannot do goes to the card's Blocked note. When shipped: fill `## Release`, run `board.py retro <slug> --line "<what slowed us, a fact; \"Nothing slowed us.\" is allowed>" [--candidate "<lesson>"]` (0-2 candidates, only from this card's fix waves, blocked waits or surprises; reuse the wording of a candidate or lesson that `board.py lessons` prints), then run `board.py archive <slug>` while the card is still in QA (moves the scratchpad to `docs/superpowers/cards/<slug>.md`, trimmed), take the card out of QA, add `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, after the merge and push run `board.py cleanup <branch>` (it must print Clean), commit. Then `board.py notify shipped "<title>" --detail "<version>"`. Moving a card to Blocked by hand: `board.py notify blocked "<title>" --detail "<what it waits for>"`.
If config `graphify` is true, run `graphify update .` after the merge.

## Steps (board.py step)
In this order: `plan` (project only, the short plan in the scratchpad), `using-git-worktrees` (lead, plain isolate), `implement` (`implement` role), `tests` (tests role), `final-review` (`final_review` role, one fix wave), `verification` (lead, evidence before green). The lead logs each after it ran.

Rules for every step: invoke the skill or command, run it, then `board.py step <slug> <name> --note "<proof>"` right after it ran; never log a step you did not run. Steps go in this order; `board.py step` refuses one whose earlier step is missing. `board.py brief <slug> <step> [--role <role>]` prints the brief header (`Invoke first:` and the step line); the full template is under "Roles" in SKILL.md. `--skip "<why>"` (15+ characters) logs a step as skipped and is for a hot fix or a step that does not apply; never for `tests`, `verification` or `finishing-a-development-branch`. `--skip-planning "<why>"` skips the planning steps of a hot fix (`Kind: bug`, `Hot fix:` note). A card begun before steps existed: `--adopt a,b` marks earlier steps as adopted, only on a scratchpad with no `## Steps`, never `tests`, `verification` or `finishing-a-development-branch`. `evidence` and `approval <slug> ship` refuse while a required step is missing.
