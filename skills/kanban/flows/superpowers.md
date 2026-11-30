# Flow: Superpowers (steps 3 to 8)

Needs the `superpowers` plugin (`/kanban setup` installs it). The skills below are Superpowers' own; where one asks the user a question or says to keep going between tasks, the board's rules win: autonomous (record "my call"), and the pause wins over "do not stop between tasks".

Start each step with `board.py gate`. Read `.claude/kanban-lessons.md` if it exists and paste its lessons into every subagent brief next to the CLAUDE.md rules. Update the card's `Phase` at each step.

## 3. Size
- **small**: a few files, no new design. Skip step 4.
- **project**: anything else.
Write `Size:` on the card. Also write the card's indented `  Accept: <a>; <b>; <c>` line (1-3 checkable statements) as "my call", taken from the prompt's acceptance check when it has one; the user can edit it on the web board. A card with `Follow-up of:` is sized after reading that story (Decisions, Done, Evidence, Release). Ready (config `ready`: sized, an Accept line) is checked by `board.py gate` before build; fix what it names.

## 4. Spec and plan (project only)
1. `superpowers:brainstorming` with the questions opted out: write `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` straight from the card and the code, each assumption marked "my call". Run its builder check. Settle its "theirs" pile yourself as marked calls.
2. `superpowers:writing-plans` -> `docs/superpowers/plans/YYYY-MM-DD-<topic>.md`.
3. Drift check: re-read the user's words on the card. Fix the plan wherever it builds something they did not ask for, or misses something they did.
4. Link the spec and plan on the card. Commit.

Approval gate: run `board.py approval <slug> spec` (exit 0 passes without a project setting `gates`). On exit 1 the card is now Blocked with "Waits on you: approve spec": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve on the board puts it back at the top of Backlog.

## 5. Isolate
`superpowers:using-git-worktrees`. Branch `feat/<slug>` or `fix/<slug>` (`Kind: bug` on the card means `fix/`, `Kind: feature` means `feat/`) from the up-to-date main (`git fetch` when a remote exists, fast-forward main), worktree in `.claude/worktrees/<slug>`. Write `Branch:` on the card.

## 6. Build
Before the first run, write `## Done` as the live checklist (SKILL.md "Live checklist"): the plan's tasks on a project card, build, review, tests and ship on a small one; tick it after every report.
Build as SKILL.md step 6's planning rule says: the `## Plan` names the steps, fewest agents the risk allows. Superpowers skills are a toolbox, used where they help: `superpowers:test-driven-development` for code, `superpowers:brainstorming` for an unclear ask, `superpowers:writing-plans` and `superpowers:subagent-driven-development` (1 implementer per plan task, no per-task review) for a multi-task card. A low-risk small card is 1 implementer or the lead itself.

Roles come from `board.py config` `models` (see "Roles" in SKILL.md): `implement` writes code, `review` and `final_review` a separate review only on a risk trigger; each runs as its `mode` says (subagent or native).

Every brief gives the card text, the plan task, the files with line ranges, the CLAUDE.md rules that apply, and (when `graphify` is true) "Use `graphify explain` before reading code; read only the lines you need (`sed -n a,bp`), never whole files; keep shell output short." It ends: **"Reply in <=10 lines: what changed (files), test result, open issues."**

Tests: each implementer runs its own tests (TDD), within CLAUDE.md's testing rules. When the tests have named groups, run only the groups the change touches (for this plugin, `board.py selftest <group>`; `board.py selftest list` names them). Anything red goes to `superpowers:systematic-debugging`: fix the root cause, never patch around it.

Review limits (they override superpowers' loops): no per-task review; a separate review only on a risk trigger; at most one fix round; the lead checks each fix itself. Findings left go into the scratchpad's Open findings.

## 7. Review
1. Strike the card (`~~**title**~~`), then `board.py move <slug> review` (Phase: review).
2. Only when the plan has a separate review (a risk trigger): `superpowers:requesting-code-review` once, with the `review` role, or `final_review` for a whole branch; otherwise the lead checks the diff itself. The review brief checks the branch against the card's `Accept:` items. Handle findings with `superpowers:receiving-code-review` in one fix round only if needed; the lead checks each fix itself, in its own context.
3. Rebase onto main, then `board.py move <slug> qa` (Phase: qa). Check the change yourself on the rebased tip with targeted tests only (the test groups it touches, e.g. `board.py selftest <group>` here, or the commands that exercise it); the full suite (config `tests`; empty: the command CLAUDE.md names) runs once, in the release steps before the release commit and tag, then `superpowers:verification-before-completion`: evidence before you claim green. A finding or a red run: `board.py move <slug> doing`, Phase back to the build step. Anything red goes to `superpowers:systematic-debugging`.

## 8. Ship
Approval gates, before anything is merged or pushed: run `board.py approval <slug> dependency`, then `... migration`, then `... ship` (each exits 0 when its gate is off, not touched, or approved). On exit 1 the card is Blocked with "Waits on you: approve <gate>": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve puts it back at the top of Backlog and the next pick resumes it here. Done (config `done`: tests evidence, one `--check` per Accept item, release notes) is checked by `ship` and `approval <slug> ship`; fix what they name.

`superpowers:finishing-a-development-branch`; the choice is always "merge locally": ship when done, never hold for a batch. Then:
1. The branch is rebased (step 7): give one `--check "<criterion> :: <proof>"` per `Accept:` item (evidence counts the checks against the Accept items and warns when short; it does not verify them). Run `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` (writes `## Evidence` from git and test output), fill the scratchpad's `## Release` (the CHANGELOG notes), run `board.py retro <slug> --line "<what slowed us, a fact; \"Nothing slowed us.\" is allowed>" [--candidate "<lesson>"]` (0-2 candidates, only from this card's fix waves, blocked waits or surprises; reuse the wording of a candidate or lesson that `board.py lessons` prints), commit the scratchpad on main (`ship` refuses a dirty main), then `board.py ship <slug>` (one card at a time: rebase, retest, version from Kind and branch, CHANGELOG, release.sh, then `board.py archive`, which needs the card still in QA; see SKILL.md), push.
2. The `release` steps run inside `ship`; check its result.
If a step cannot be done by an agent (a credential, a device, an approval), add it to the card's Blocked note and carry on. When shipped: take the card out of QA, add `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, after the merge and push run `board.py cleanup <branch>` (it must print Clean), commit. Then `board.py notify shipped "<title>" --detail "<version>" --slug <slug>`. Moving a card to Blocked by hand: `board.py notify blocked "<title>" --detail "<what it waits for>" --slug <slug>`.
If config `graphify` is true, run `graphify update .` after the merge.

Commit checkpoints only (see SKILL.md). Agent models come strictly from `board.py config` `models`; never use another model for a role.
Optional: with `steps: true` in kanban.json, log each framework step with `board.py step` (see `board.py brief`).
