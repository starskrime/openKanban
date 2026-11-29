# Framework steps really used: design

Card: "i see the bug. project configured to use superpowers as spec driven developement framwrok but process does not use att all. we need to ake sure selected each framework will be used accordingly best practice of sdlc" (user, 2026-11-28). Size: project. Kind: bug, branch `fix/framework-steps`.

Questions were opted out (autonomous card). Everything below that the user did not say is "my call", with a reason.

## 1. Intent and why

A project that picks Superpowers (or Spec Kit, BMAD) still got a process that skipped the framework: briefs named no skill, the lead ran tests itself, and nothing on the board recorded or checked which steps ran. The flow files say what to do, but only as prose the lead can drift from. This design makes the framework a checked process: each framework defines its required steps, the lead records each step when it ran (`board.py step`), and gate/ship refuse when a required earlier step is missing. The card modal shows the steps, so the user can see for themselves what ran.

Done when: a new card on a Superpowers project shows each Superpowers step done in order; ship refuses when one is missing; the same holds for a Spec Kit and a BMAD fixture.

## 2. Goals, non-goals, anti-goals

Goals
- One table of required steps per framework and size, in code (`STEPS` in board.py), mirrored in each flow file and in SKILL.md.
- `board.py step <slug> <name> [--note "<text>"]` appends to the scratchpad's `## Steps` section; only names the framework defines are accepted.
- `board.py gate` and the ship path (`evidence`, `approval <slug> ship`) refuse with a message naming the missing step: `evidence` and `gate` exit 1, `approval ship` exits 2 (an error to fix, not a wait on the user).
- Every subagent brief names the framework skill or command it must invoke (brief template, section 6).
- The tests-role-only rule becomes checkable (section 7).
- The card modal lists the steps done (section 8).
- Old cards and stories keep working (section 9).

Non-goals
- Not verifying that the skill truly ran inside a subagent (board.py cannot see a transcript). It checks that the lead logged it, in order, with the step's artifact where one exists (section 5).
- No change to the approval gates, pause/resume, release, or review limits (one review per task, at most one fix round).
- No new framework, no new config keys beyond the optional `steps` off switch (section 10).
- Autonomous rules still beat a skill that asks the user: questions become "my call".

Anti-goals (the design fails if)
- A step is logged that did not run (fake logging). The lead logs a step only after it ran, and `--note` carries the proof (commit sha, file path, command). The checks that can be mechanical are (section 5).
- A hot fix is blocked forever by a missing step. There is always an escape that records why (section 5.3).
- The process gets heavier for small cards than their size warrants: small cards keep the small path.

## 3. Constraints

- Python 3 stdlib, single file board.py; the web UI is plain JS (web/board.js); no new dependencies.
- Scratchpad format is read by `scratchpad_sections` (heading to body); a new `## Steps` heading must fit it, and the resume/verify checks must not call it a gap when absent (back-compat).
- `archive` trims scratchpads to `KEEP` (board.py ~L1058) and the details panel reads `STORY_KEYS` (~L1312): `Steps` is added to both so shipped stories show it.
- The hook (`hook`, ~L899) only denies on pause, lessons and missing scratchpad today; it stays that way (section 6.3).
- Never `board.py serve` in tests of this card; tests use a throwaway repo fixture.

## 4. Approaches

A. Prose only: tighten SKILL.md and the flows, no code. Cheapest, but it is the exact failure that happened: nothing fails when the lead skips a step. Rejected.

B. Log and check in board.py (chosen): a `step` command writes to the scratchpad, a `STEPS` table drives gate/ship checks, the modal reads the section. The check is a thin gate on the lead's honesty plus cheap mechanical proofs; it stays deterministic and testable with fixtures.

C. Hook-enforced: the PreToolUse hook denies any Agent call whose brief lacks the skill name, and denies Bash test commands from the lead. Strongest, but brittle (matching brief text, telling lead from subagent already needs `lead_reason`) and would block hot fixes. Only a light version is taken: the hook adds a one-line reminder, never a deny (section 6.3).

Pick: B, with C's brief-template check kept as a reminder. My call, because the user asked for the process to be used and for gates, not for sandboxing the lead; B is the smallest thing that makes a skipped step visible and refusable.

## 5. Required steps

### 5.1 The step table

Names are lowercase, hyphenated, and are the step's id in `board.py step`. `skill` is what the lead (or the role's brief) invokes. Steps run in this order; a step may be logged only when every earlier required step of the card's size is logged (or escaped, 5.3).

Superpowers (`framework: superpowers`)

| # | step name | skill invoked | size | logged by |
|---|---|---|---|---|
| 1 | `brainstorming` | `superpowers:brainstorming`, questions opted out | project | lead, after the spec file exists |
| 2 | `builder-check` | the brainstorming skill's builder check (`builder-check-prompt.md`) | project | lead, after the check came back and the "theirs" pile was settled |
| 3 | `writing-plans` | `superpowers:writing-plans` | project | lead, after the plan file exists |
| 4 | `using-git-worktrees` | `superpowers:using-git-worktrees` | small, project | lead, after the worktree exists and `Branch:` is written |
| 5a | `test-driven-development` | `superpowers:test-driven-development` | small (the one implementer) | lead, after the implementer reports |
| 5b | `subagent-driven-development` | `superpowers:subagent-driven-development` | project | lead, after all plan tasks are Done |
| 6 | `tests` | the tests role runs config `tests` (section 7) | small, project | the tests role's brief ends with the `board.py step` line; the lead only relays if the role is `native` |
| 7 | `requesting-code-review` | `superpowers:requesting-code-review`, `final_review` role | small, project | lead |
| 8 | `receiving-code-review` | `superpowers:receiving-code-review`, one fix wave | small, project | lead |
| 9 | `verification-before-completion` | `superpowers:verification-before-completion`, evidence before green | small, project | lead |
| 10 | `finishing-a-development-branch` | `superpowers:finishing-a-development-branch`, always "merge locally" | small, project | lead, after merge, before `retro` |

- Small cards skip 1 to 3 and use 5a instead of 5b. Step 6 (`tests`) is required before 7 and again after 8 (the full run, section 7).
- Conditional: `systematic-debugging` (`superpowers:systematic-debugging`) is logged whenever a test went red, with the root cause in `--note`. It is never required, but when the Tests section shows a red result and no `systematic-debugging` step follows it before the next `tests` step, ship refuses (message: "red result without systematic-debugging"). This is the one cross-check not about order.

Spec Kit (`framework: speckit`), command names resolved from what is installed (hyphen or dot form), logged without the prefix:

| order | step | size |
|---|---|---|
| 1 | `using-git-worktrees` (isolate first: `/speckit-specify` may branch) | project (small uses plain isolate, still logs it) |
| 2 | `specify` | project |
| 3 | `clarify` (answers recorded as "my call") | project |
| 4 | `plan` | project |
| 5 | `tasks` | project |
| 6 | `analyze` | project |
| 7 | `implement` (plus `converge` when that command is installed) | project; small logs `implement` as its build step with the plain flow |
| 8 | `tests` | small, project |
| 9 | `analyze-final` (the second `/speckit-analyze`) | project |
| 10 | `final-review` (the `final_review` role, one fix wave, one scoped check) | small, project |
| 11 | `verification` (evidence before green) | small, project |

BMAD (`framework: bmad`), names resolved from what is installed (v6 and v7 differ; the table is by role, the `--note` carries the skill actually used):

| order | step | agent / skill | size |
|---|---|---|---|
| 1 | `analyst` | clarify (brief or brainstorming) | project |
| 2 | `pm` | PRD | project |
| 3 | `architect` | architecture | project |
| 4 | `po` | stories / sprint planning | project |
| 5 | `using-git-worktrees` | plain isolate | small, project |
| 6 | `dev` | `dev-story` / `bmad-agent-dev` / `bmad-build` per story | small, project |
| 7 | `tests` | tests role | small, project |
| 8 | `code-review` | `bmad-code-review` per story, then final review | small, project |
| 9 | `verification` | evidence before green | small, project |

Plain (`framework: none`)

| order | step | size |
|---|---|---|
| 1 | `plan` (short plan in the scratchpad) | project |
| 2 | `using-git-worktrees` (the plain isolate, named the same for one display) | small, project |
| 3 | `implement` | small, project |
| 4 | `tests` | small, project |
| 5 | `final-review` | small, project |
| 6 | `verification` | small, project |

My call: the plain table is the existing flow made visible, so plain cards gain a Steps list and the same refusals; it adds no new work.

Unknown names fail: `board.py step <slug> bogus` exits 1 with "not a step of superpowers; allowed: ...".

### 5.2 What the checks are

`board.py step <slug> <name> [--note "<text>"]`
- Needs the scratchpad (`docs/superpowers/scratchpads/<slug>.md`, same lookup as `evidence`) and reads config `framework` and the card's `Size:`.
- Appends one line under `## Steps` (creating the heading before `## Done` when absent): `- <n> <name> — <ISO time> — <note>` in the order logged. Re-logging a name replaces nothing: a second line is allowed (a redo after a fix wave), and the latest counts.
- Refuses (exit 1, `ERROR: ...`) when: the name is not defined for the framework, or an earlier required step of this card's size is not logged (message `step "<name>" needs "<missing>" first`), or `--note` is empty for the steps that need proof (below).
- Proof by step, mechanical where it is cheap:
  - `brainstorming`, `specify`, `plan`, `writing-plans`: a spec or plan file named in the card's `Spec:`/`Plan:` fields exists and is committed (`git log -- <path>` non-empty).
  - `using-git-worktrees`: `Branch:` on the scratchpad names a branch that exists (`refs/heads/`) and its worktree path exists.
  - `tests`, `verification`: `--note` must carry the command and its result; the sha it ran on must equal the branch tip or the rebased sha (compared as in `evidence`, which already reads the branch).
  - `systematic-debugging`: `--note` must say the root cause (non-empty).
  - others: any non-empty `--note`, or none for the pure invocation steps. The file proofs are my call: they are cheap, deterministic, and they catch the common fake.

`board.py gate`
- Gains one more check after `stop_reason`/`pad_reason`: for the card in Doing, the step its `Phase`/`Step` section names must have all earlier required steps logged. The gate message names the first missing one, e.g. `Missing step "brainstorming" (superpowers, project). Run it, then board.py step <slug> brainstorming --note ...`. Exit 1, same exit code `gate` already uses for a reason.
- Not enforced when the scratchpad has no `## Steps` heading (section 9).

Ship refusal: `board.py evidence <slug> ...` and `board.py approval <slug> ship` (the two calls that precede every merge in all four flows) run `steps_missing(root, slug)` first. Any required step still missing makes `evidence` exit 1 and `approval ship` exit 2, with `ERROR: cannot ship: missing step "<name>" (<framework>, <size>). Run it, or board.py step <slug> <name> --skip "<why>".` `finishing-a-development-branch` is exempt from the check at `evidence` (it runs after) and is checked by `archive` instead: `archive <slug>` refuses when it is missing, so a card cannot be filed away without it.

My call on the enforcement points: `evidence` and `approval ship` are already mandatory and already read the scratchpad; adding the check there needs no new mandatory command in the flows.

### 5.3 The escape: recorded, never silent

`board.py step <slug> <name> --skip "<why>"` logs the step as skipped: `- <n> <name> — SKIPPED — <why>`. It satisfies later checks, shows in the modal in a different style (struck, with the reason), and is copied into the scratchpad's `## Decisions` as `my call: skipped <name> — why: <why>`. Rules:
- `--skip` needs a non-empty reason of at least 15 characters; otherwise exit 1.
- Only for a hot fix, an outage, or a step the flow itself says is not applicable (for example `systematic-debugging` when nothing went red is not a step at all, so it needs no skip). The reason is the user's audit trail; the retro line must mention a skipped step (`retro` warns when a SKIPPED step exists and the line does not name it, message only, no refusal).
- Skipping is allowed for every step except `tests`, `verification` and `finishing-a-development-branch`: those three are evidence, not process, and a hot fix still shows green (my call).
- A card with `Kind: bug` and a note `Hot fix:` in its Notes may skip the planning steps in one go (`--skip-planning "<why>"` logs each as skipped). My call: hot fixes are exactly when a planning wave is unaffordable.

This keeps the anti-goal: no step blocks forever, and no skip is invisible.

## 6. Brief template, lead conduct, and hook

### 6.1 Brief template (in each flow, in SKILL.md "Roles")

Every subagent brief starts with a header the lead pastes (text given by the flow):

```
Framework: <superpowers|speckit|bmad|plain>   Step: <step name from board.py>   Role: <implement|tests|review|final_review|research>
Invoke first: <skill or command, e.g. superpowers:test-driven-development>
Card: <user's words verbatim>   Task: <plan task n of m, files with line ranges>
Rules: <CLAUDE.md rules that apply> <lessons from .claude/kanban-lessons.md>
[graphify line when config graphify is true]
Autonomous: where the skill asks the user, decide, and write "my call: <decision> — why: <reason>".
When done run: board.py step <slug> <step name> --note "<proof>"      (tests role only for step tests; see section 7)
Reply in <=10 lines: what changed (files), test result, open issues.
```

Per role, the "Invoke first" line is fixed by the framework table: `research` invokes brainstorming/specify/analyst; `implement` invokes test-driven-development (small) or the plan-task skill for subagent-driven-development (project); `tests` invokes `superpowers:test-driven-development` only to write tests and `superpowers:systematic-debugging` when red; `review` and `final_review` invoke `superpowers:requesting-code-review`; the lead alone invokes `receiving-code-review`, `verification-before-completion`, `finishing-a-development-branch` (these are the lead's conduct skills: they judge subagent output and cannot be delegated).

### 6.2 Lead conduct (SKILL.md "Never")

- The lead invokes the skill for every step it owns before it acts, and logs the step after.
- The lead never runs the test command itself; the tests role does, subagent or native. In native mode the lead acts as the tests role and says so in the step note (`--note "native tests role: <cmd> -> <result>"`).
- The lead never logs a step for a skill it did not invoke.

### 6.3 Hook (light, my call)

`hook` already sees Agent calls (via `lead_reason`). A call whose description starts with a board role but whose prompt lacks `Framework:` or `Invoke first:` is allowed but the hook adds `additionalContext` once: "Name the framework skill in this brief (board.py brief <step>)". No deny. A deny risks breaking intake, research and other-work agents; the board.py `step` checks are the enforcement, not the hook. Small extra: `board.py brief <slug> <step> [--role <role>]` prints the filled header (card text, framework, step, invoke line, step command) so the lead pastes it instead of typing it. My call: this makes the right behaviour the cheapest, which is the real fix for the root cause (the lead forgot).

## 7. Making "only the tests role runs tests" checkable

- The brief for the `tests` role ends with `board.py step <slug> tests --note "<cmd> -> <result> on <sha>"`. The step is logged from inside the role's run, so a `tests` line exists only if the role ran.
- `step` refuses `tests` unless `--note` has a sha that is the branch tip (or its parent for a rebased branch), a command equal to config `tests` (or, when config `tests` is empty, anything non-empty), and a result text. This stops a lead pasting a made-up result without the command.
- `evidence`'s `--tests` command must equal config `tests` and the latest `tests` step's command; a mismatch exits 1 ("evidence tests command differs from the tests step").
- Role hint for the lead: the PreToolUse hook already knows the lead (`lead_reason`, `write_lead`). A Bash call from the lead whose command equals config `tests` (after trimming) is denied with "tests run only through the tests role (dispatch it, or act as it natively and log `tests`)". Native mode is allowed via the one-line `other:`-style bypass `tests-native:` in the Bash `description`, which the step note must then mention. My call: this closes the loophole the user hit (lead ran tests itself) while keeping native mode legal and visible. If the hook cannot tell the lead for a call, it allows it; the step check still holds.

Residual risk, said plainly: a lead could still run the test command in a temp shell with a different spelling. That is not stopped, only the evidence trail and the common case are.

## 8. Card modal

`card_story` (board.py ~L1369) gains `steps` in `sections` through `STORY_KEYS` (`"steps": "Steps"`), and `fields.framework` and `fields.steps_expected` (the ordered required names for this card's framework and size, so the modal can show not-yet-done ones). board.js `openCard` (modal sections near L1040 to L1090) adds a "Steps" block in the facts column, before "Done":

```
Steps (superpowers, project)
  [x] brainstorming            2026-11-28 10:02   spec committed
  [x] builder-check
  [x] writing-plans
  [ ] using-git-worktrees      <- next
  [ ] subagent-driven-development
  ...
  [~] finishing-a-development-branch   SKIPPED: hot fix, ...
```

- Done steps: the logged line; pending ones greyed; skipped ones struck with the reason; the first pending is marked "next".
- A card without a Steps section (old card) shows "Steps not recorded for this card" in the same block, no warning colour.
- Shipped story files keep `## Steps` through `KEEP`, so the modal shows them for archived cards too.
- Text only through existing `mdSection`/`el` helpers, no HTML injection of `--note` text (the existing escape path is reused).

## 9. Back-compat

- A scratchpad without a `## Steps` heading: `step` creates it on first use; `gate`, `evidence`, `approval ship`, `archive` do not enforce, and print one warning line: `WARNING: <slug> has no Steps record; framework steps not enforced for this card.` Exit 0.
- A card whose first `step` call comes mid-way (the card started before this release): the steps already behind it are not required retroactively. `step` accepts an `--adopt "<name,...>"` flag that logs earlier steps as `ADOPTED` (not skipped, not run), once, with note "started before framework steps". My call: it keeps the order rule honest without forcing a redo of work already shipped in the branch.
- Shipped stories in `docs/superpowers/cards/` with no Steps: modal shows "Steps not recorded".
- `verify` and `resume` do not treat a missing or partial Steps section as a gap.
- Config `framework` missing means plain; the plain table applies only to cards that have a Steps section.
- An off switch: `.claude/kanban.json` `"steps": false` disables the checks (steps still recordable). Default true for new cards. My call: the user's projects with their own process can opt out; it is a user-set key like `gates`, never edited by the lead.

## 10. The gate/ship message contract (testable)

- Missing step: exit 1 (`approval ship`: exit 2), one line `ERROR: cannot ship: missing step "<name>" ...` or, from `gate`, `Missing step "<name>" ...`.
- Unknown step name: exit 1, names the allowed list.
- Out of order: exit 1, `step "<name>" needs "<missing>" first`.
- Skip without reason: exit 1.
- Red without systematic-debugging: exit 1, names it.
- Nothing missing: exit 0, silent (gate prints "Go on.").
- Adopted/skipped steps count as satisfied; skipped shows in `board.py status` as a count, not a failure.

## 11. Fixtures and tests (builder plans; the tests role runs them)

board.py already runs a self-test (`do(...)` fixtures, ~L3182). Add, per framework (superpowers, speckit, bmad, plain), a fixture repo with a Doing card and scratchpad:
- all steps logged in order: gate "Go on.", `evidence` passes.
- one step missing in the middle: `evidence` (exit 1) and `approval ship` (exit 2) name that step.
- out of order logging refused; unknown name refused.
- `--skip` logs, satisfies the check, is written to Decisions; `tests` skip refused; short reason refused.
- red test with no `systematic-debugging` refused; with it, passes.
- `tests` note without the config command or with a stale sha refused.
- scratchpad without `## Steps`: warning, exit 0.
- Real starting state, not only a clean fixture (the start-button lesson): a fixture scratchpad written by the old SKILL.md template (no Steps heading, with Ledger) and a card archived to `docs/superpowers/cards/` earlier must still load in `card_story` and `archive`; use a unique slug (archive fails when `docs/superpowers/cards/<slug>.md` exists).
- Modal: `card_story` returns `steps` and `fields.steps_expected`; board.js renders Steps for a new card, a skipped step, and an old card. No `board.py serve` in these tests; the JS is checked against the `card_story` payload and by the existing node/DOM check if present, otherwise by reading the render function against a fixture payload.

## 12. Decisions for the builder, and what is left to them

Left to the builder: exact helper names, whether `STEPS` lives as a dict or a small table module, the timestamp format, the wording of messages beyond the contract above, CSS of the Steps block, and the order of changes among SKILL.md, the four flows, board.py and board.js (plan tasks of one commit each).

My calls in this doc (check these while reading):
1. Approach B (log and check in board.py); hook is a reminder only, not a deny for briefs.
2. Step tables as above, including `builder-check` as its own step and plain gaining a Steps list.
3. Enforcement at `gate`, `evidence`, `approval ship`, and `archive` (for `finishing-a-development-branch`).
4. Proofs: committed spec/plan files, existing branch, tests note with command, result and sha.
5. `--skip` with a reason; `tests`, `verification` and `finishing-a-development-branch` cannot be skipped; hot fix `--skip-planning`.
6. `--adopt` for cards already underway; back-compat is "no Steps section means not enforced, warned".
7. `board.py brief` helper, and a Bash deny for the lead running config `tests` unless `tests-native:` is stated.
8. `"steps": false` config off switch.
9. Superpowers skill names are the ones in the flow today (the Superpowers plugin); speckit and bmad step names are by role because their commands differ by version.

## 12b. Builder check: questions and how they were settled

A fresh subagent read this doc cold (builder-check-prompt.md). Nothing was "theirs" (only the user could answer); every item is answered or settled as a marked call.

1. Gate mapping (Phase/Step to step name). Answered by design: `gate` does not read `Phase`. It requires that every step the card's size lists BEFORE the first not-yet-logged step is consistent, i.e. it computes `next_step` = first unlogged required step and prints it as "next: <name>" (exit 0 when the card is simply mid-way). Exit 1 only when a LATER step is logged while an earlier one is missing (out of order) or when the scratchpad `## Step` heading names a stage past a missing step: stage-to-first-required-step map is a table in `STEPS` (4 -> brainstorming/specify/analyst/plan, 5 -> using-git-worktrees, 6 -> build step, 7 -> tests, 8 -> verification). My call.
2. Red check. My call: red means a line in `## Tests` or a `tests` step note containing `RED`, `FAIL`, `failed` or a non-zero count (`N failed`, N>0), case-insensitive; `step tests` takes an optional `--red` flag that writes `RED` into the note, so the tests role states it explicitly and the check does not parse prose. `systematic-debugging` must be logged after that line (log order) before the next `tests`.
3. Repeats. My call: presence plus order by log position. Required order is checked on the LATEST line per name; `tests` is required twice: once before `requesting-code-review` and once after `receiving-code-review` (the second is named `tests` again; "after" means later in log order than the latest `receiving-code-review`). A redo of an early step does not invalidate later ones; a fix wave is simply logged again.
4. Proofs outside Superpowers. My call: proofs are best-effort and only where an artifact path is known. Spec Kit `specify/plan/tasks`: a `specs/NNN-*/spec.md|plan.md|tasks.md` file exists in the worktree and is committed; `clarify`, `analyze`, `analyze-final`, `converge`: non-empty note only. BMAD `analyst/pm/architect/po`: a file under `_bmad-output/` newer than the card's start, else a non-empty note. Plain `plan`: a `## Plan` heading or plan text in the scratchpad. `Spec:`/`Plan:` card fields exist today (`card_story` reads them); when absent the step needs a note instead.
5. Sizes. Only `small` and `project` exist (SKILL.md step 3). A card with no `Size:` or another value uses the project table; `Kind` other than bug/feature only affects the branch prefix. My call.
6. Sha. My call: the proof sha must equal the branch tip OR any ancestor of the tip whose later commits touch only docs/, backlog.md or the scratchpad (a lead's scratchpad commit does not invalidate). Read from the worktree's branch (`refs/heads/<Branch>`) in the main repo, as `evidence` does. After a rebase the tests step is re-logged on the rebased sha (flows already say so); `evidence` requires the latest `tests` and `verification` sha to match the tip.
7. Running `step` from a worktree and concurrency. My call: `step` resolves the main checkout with `main_checkout()` (already used by other commands) and writes the scratchpad there. Appends take an exclusive file lock (`fcntl.flock`) and write atomically (temp file + rename, as safe-board-writes does). Parallel roles are safe.
8. Bash deny. My call: demoted to a reminder, not a deny: the hook adds `additionalContext` when the lead's Bash command equals config `tests`. Not applied when config `tests` is empty. A wrapper form (`npm test -- x`) is not matched, which is acceptable because the step check, not the hook, is the enforcement. This replaces the deny described in section 7 (section 7's step-note checks stand).

## 13. Open for the user (none blocking)

None. If the user disagrees with a call above, the table in section 5 and the skip rules in 5.3 are the two places that change behaviour; both are data in `STEPS`, not code paths.
