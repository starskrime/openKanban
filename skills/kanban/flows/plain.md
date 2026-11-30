# Flow: no framework (steps 3 to 8)

Start each step with `board.py gate`. Read `.claude/kanban-lessons.md` if it exists and paste its lessons into every subagent brief next to the CLAUDE.md rules. Update the card's `Phase` at each step. Roles come from `board.py config` `models` (see "Roles" in SKILL.md).

## 3. Size
`small` (a few files, no new design: skip step 4) or `project`. Write `Size:` on the card. Also write the card's indented `  Accept: <a>; <b>; <c>` line (1-3 checkable statements) as "my call", taken from the prompt's acceptance check when it has one; the user can edit it on the web board. A card with `Follow-up of:` is sized after reading that story (Decisions, Done, Evidence, Release). Ready (config `ready`: sized, an Accept line) is checked by `board.py gate` before build; fix what it names.

## 4. Plan (project only)
Write a short plan in the card's scratchpad (goal, tasks of one commit each, files, how to check each). Re-read the user's words on the card and fix the plan where it drifts. Commit.

Approval gate: run `board.py approval <slug> spec` (exit 0 passes without a project setting `gates`). On exit 1 the card is now Blocked with "Waits on you: approve spec": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve on the board puts it back at the top of Backlog.

## 5. Isolate
Branch `feat/<slug>` or `fix/<slug>` (`Kind: bug` on the card means `fix/`, `Kind: feature` means `feat/`) from the up-to-date main (`git fetch` when a remote exists, fast-forward main), then `git worktree add -b <branch> .claude/worktrees/<slug> main`. Write `Branch:` on the card.

## 6. Build
Before the first run, write `## Done` as the live checklist (SKILL.md "Live checklist"): the plan's tasks on a project card, build, review, tests and ship on a small one; tick it after every report.
One `implement` role run (subagent or native, as its mode says) per plan task, or the lead itself for a few-line change, in the worktree. Each brief gives the card text, the task, the files, the CLAUDE.md rules, and ends: **"Reply in <=10 lines: what changed (files), test result, open issues."** Each implementer runs its own tests (TDD). When the tests have named groups, run only the groups the change touches (for this plugin, `board.py selftest <group>`; `board.py selftest list` names them). Build as SKILL.md step 6's planning rule says: fewest agents the risk allows, a separate review only on a risk trigger. Leftovers go into the scratchpad's Open findings. Red tests: find the root cause, never patch around it.

## 7. Review
Strike the card, then `board.py move <slug> review` (Phase: review). A planned separate review runs here (SKILL.md step 6 says when one is planned: only on a risk trigger); otherwise the lead checks the diff against the card's `Accept:` items itself. At most one fix round; the lead checks each fix itself, in its own context. Rebase onto main, then `board.py move <slug> qa` (Phase: qa). Check the change yourself on the rebased tip with targeted tests only (the tests it touches, or the commands that exercise it); the full suite (config `tests`; empty: the command CLAUDE.md names) runs once, in the release steps before the release commit and tag; evidence before you claim green. Green: Ship from QA. A finding or a red run: `board.py move <slug> doing`, Phase back to the build step. Commit checkpoints only (see SKILL.md).

## 8. Ship
Approval gates, before anything is merged or pushed: run `board.py approval <slug> dependency`, then `... migration`, then `... ship` (each exits 0 when its gate is off, not touched, or approved). On exit 1 the card is Blocked with "Waits on you: approve <gate>": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve puts it back at the top of Backlog and the next pick resumes it here. Done (config `done`: tests evidence, one `--check` per Accept item, release notes) is checked by `ship` and `approval <slug> ship`; fix what they name.

The branch is rebased (step 7): give one `--check "<criterion> :: <proof>"` per `Accept:` item (evidence counts the checks against the Accept items and warns when short; it does not verify them). Run `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` (writes `## Evidence` from git and test output), fill the scratchpad's `## Release` (the CHANGELOG notes), run `board.py retro <slug> --line "<what slowed us, a fact; \"Nothing slowed us.\" is allowed>" [--candidate "<lesson>"]` (0-2 candidates, only from this card's fix waves, blocked waits or surprises; reuse the wording of a candidate or lesson that `board.py lessons` prints), commit the scratchpad on main (`ship` refuses a dirty main), then `board.py ship <slug>` (one card at a time: rebase, retest, version from Kind and branch, CHANGELOG, release.sh, then `board.py archive`, which needs the card still in QA; see SKILL.md), push. A step an agent cannot do goes to the card's Blocked note. When shipped: take the card out of QA, add `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, after the merge and push run `board.py cleanup <branch>` (it must print Clean), commit. Then `board.py notify shipped "<title>" --detail "<version>" --slug <slug>`. Moving a card to Blocked by hand: `board.py notify blocked "<title>" --detail "<what it waits for>" --slug <slug>`.
If config `graphify` is true, run `graphify update .` after the merge.

Roles come from `board.py config` `models`. Agent models come strictly from `board.py config` `models`; never use another model for a role.
Optional: with `steps: true` in kanban.json, log each framework step with `board.py step` (see `board.py brief`).
