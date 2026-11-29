# Flow: Superpowers (steps 3 to 8)

Needs the `superpowers` plugin (`/kanban setup` installs it). The skills below are Superpowers' own; where one asks the user a question or says to keep going between tasks, the board's rules win: autonomous (record "my call"), and the pause wins over "do not stop between tasks".

Start each step with `board.py gate`. Read `.claude/kanban-lessons.md` if it exists and paste its lessons into every subagent brief next to the CLAUDE.md rules. Update the card's `Phase` at each step.

## 3. Size
- **small**: a few files, no new design. Skip step 4.
- **project**: anything else.
Write `Size:` on the card. A card with `Follow-up of:` is sized after reading that story (Decisions, Done, Evidence, Release).

## 4. Spec and plan (project only)
1. `superpowers:brainstorming` with the questions opted out: write `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` straight from the card and the code, each assumption marked "my call". Run its builder check. Settle its "theirs" pile yourself as marked calls.
2. `superpowers:writing-plans` -> `docs/superpowers/plans/YYYY-MM-DD-<topic>.md`.
3. Drift check: re-read the user's words on the card. Fix the plan wherever it builds something they did not ask for, or misses something they did.
4. Link the spec and plan on the card. Commit.

Approval gate: run `board.py approval <slug> spec` (exit 0 passes without a project setting `gates`). On exit 1 the card is now Blocked with "Waits on you: approve spec": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve on the board puts it back at the top of Backlog.

## 5. Isolate
`superpowers:using-git-worktrees`. Branch `feat/<slug>` or `fix/<slug>` (`Kind: bug` on the card means `fix/`, `Kind: feature` means `feat/`) from the up-to-date main (`git fetch` when a remote exists, fast-forward main), worktree in `.claude/worktrees/<slug>`. Write `Branch:` on the card.

## 6. Build
For a project, follow `superpowers:subagent-driven-development` with the review limits below. For a small card, one implementer subagent does it with `superpowers:test-driven-development`, within CLAUDE.md's testing rules.

Roles come from `board.py config` `models` (see "Roles" in SKILL.md): `implement` writes code, `tests` does anything about tests (only), `review` per task, `final_review` the whole branch; each runs as its `mode` says (subagent or native).

Every brief gives the card text, the plan task, the files with line ranges, the CLAUDE.md rules that apply, and (when `graphify` is true) "Use `graphify explain` before reading code; read only the lines you need (`sed -n a,bp`), never whole files; keep shell output short." It ends: **"Reply in <=10 lines: what changed (files), test result, open issues."**

Tests: the test agent runs config `tests` (empty: the command CLAUDE.md names). You never run tests yourself. Anything red goes to `superpowers:systematic-debugging`: fix the root cause, never patch around it.

Review limits (they override superpowers' fix loop): for a project card, review small related plan tasks in batches of 2-3 with one `review` call (spec and quality together); a large or unrelated task is reviewed alone. At most one fix round per batch, no re-review; the tests agent re-runs those tasks' tests. The final whole-branch review stays on every card. "Small related" means tasks that touch the same files or one module, each under about 100 changed lines; the lead writes the grouping in the scratchpad's Decisions. Small cards: unchanged. Findings left go into the scratchpad's Open findings, for the final review.

## 7. Review
1. Strike the card (`~~**title**~~`). Once the build is done and the step tests are green, `board.py move <slug> review` (Phase: review; the `final_review` and `review` roles work it in this column).
2. Dispatch, in one message, `superpowers:requesting-code-review` on the whole branch (the `final_review` role, once) and the `tests` role (subagent or native, as its mode says) on the branch's tests; the card stays in Review while both run. When both report, the lead runs `superpowers:receiving-code-review` on the findings. Then rebase the branch onto main. With findings, dispatch the one fix wave on that sha (no second wave), then one scoped check that each is fixed (the `review` role, not a new review); with no findings there is no fix wave.
3. `board.py move <slug> qa` (Phase: qa; the `tests` role and verification work it in this column). The `tests` role (subagent or native, as its mode says) runs the full test command once on the rebased tip, the sha that ships, whether or not there was a fix wave, and logs `tests ... on <sha>`; if main moves after the rebase, rebase again and the `tests` role reruns. Then `superpowers:verification-before-completion`: evidence before you claim green. Green continues to Ship from QA; a finding or a red run: `board.py move <slug> doing`, Phase back to the build step.

## 8. Ship
Approval gates, before anything is merged or pushed: run `board.py approval <slug> dependency`, then `... migration`, then `... ship` (each exits 0 when its gate is off, not touched, or approved). On exit 1 the card is Blocked with "Waits on you: approve <gate>": pick the next card; on exit 2 (an error) fix the cause and rerun; never write an `Approved (you, …)` line yourself; the user's Approve puts it back at the top of Backlog and the next pick resumes it here.

`superpowers:finishing-a-development-branch`; the choice is always "merge locally": ship when done, never hold for a batch. Then:
1. The branch is already rebased (step 7): the last `tests` run (on the rebased tip) logged `board.py step <slug> tests --note "<command> -> <result> on <rebased sha>"` (the lead never runs tests); if main moved since, rebase again and the `tests` role reruns. Log the verification step on that sha (`evidence` and `approval <slug> ship` refuse when the latest `tests` or verification entry names another sha), then run `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` (writes `## Evidence` from git and test output), then `git merge --ff-only`, push.
2. Do each step in config `release`, in order, checking each result.
If a step cannot be done by an agent (a credential, a device, an approval), add it to the card's Blocked note and carry on. When shipped: fill `## Release`, run `board.py retro <slug> --line "<what slowed us, a fact; \"Nothing slowed us.\" is allowed>" [--candidate "<lesson>"]` (0-2 candidates, only from this card's fix waves, blocked waits or surprises; reuse the wording of a candidate or lesson that `board.py lessons` prints), then run `board.py archive <slug>` while the card is still in QA (moves the scratchpad to `docs/superpowers/cards/<slug>.md`, trimmed), take the card out of QA, add `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, after the merge and push run `board.py cleanup <branch>` (it must print Clean), commit. Then `board.py notify shipped "<title>" --detail "<version>"`. Moving a card to Blocked by hand: `board.py notify blocked "<title>" --detail "<what it waits for>"`.
If config `graphify` is true, run `graphify update .` after the merge.

## Steps (board.py step)
| Step | Size | Who invokes |
|---|---|---|
| `brainstorming` | project | lead (`superpowers:brainstorming`), after the spec is committed |
| `builder-check` | project | lead, after the check and the "theirs" pile are settled |
| `writing-plans` | project | lead (`superpowers:writing-plans`), after the plan is committed |
| `using-git-worktrees` | small, project | lead (`superpowers:using-git-worktrees`), after `Branch:` is written |
| `test-driven-development` | small | implementer (`superpowers:test-driven-development`), lead logs it after the report |
| `subagent-driven-development` | project | lead (`superpowers:subagent-driven-development`), after all plan tasks are Done |
| `tests` | small, project | the tests role logs it itself (lead only relays when native); in parallel with `requesting-code-review` (card in Review) |
| `requesting-code-review` | small, project | lead (`final_review` role; card in Review), in parallel with the first `tests` |
| `receiving-code-review` | small, project | lead, before the rebase and the one fix wave |
| `tests` (again) | small, project | the tests role, full run once on the rebased tip, the sha that ships (card in QA) |
| `verification-before-completion` | small, project | lead, evidence before green |
| `finishing-a-development-branch` | small, project | lead, always "merge locally", after the merge and before `retro` |

`systematic-debugging` (`superpowers:systematic-debugging`) is logged with the root cause in `--note` (and `--red` on the red `tests` step) whenever a test went red; ship refuses a red result with none after it.

Rules for every step: invoke the skill or command, run it, then `board.py step <slug> <name> --note "<proof>"` right after it ran; never log a step you did not run. Steps go in this order, except that the review/tests pair may be logged in either order; `board.py step` refuses one whose earlier step is missing (a pair member counts as missing until both are logged). `board.py brief <slug> <step> [--role <role>]` prints the brief header (`Invoke first:` and the step line); the full template is under "Roles" in SKILL.md. `--skip "<why>"` (15+ characters) logs a step as skipped and is for a hot fix or a step that does not apply; never for `tests`, `verification` or `finishing-a-development-branch`. `--skip-planning "<why>"` skips the planning steps of a hot fix (`Kind: bug`, `Hot fix:` note). A card begun before steps existed: `--adopt a,b` marks earlier steps as adopted, only on a scratchpad with no `## Steps`, never `tests`, `verification` or `finishing-a-development-branch`. `evidence` and `approval <slug> ship` refuse while a required step is missing.
