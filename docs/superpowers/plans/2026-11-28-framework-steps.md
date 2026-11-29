# Framework Steps Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the chosen framework a checked process: the lead logs each required step with `board.py step`, `gate`/`evidence`/`approval ship`/`archive` refuse when one is missing, briefs name the framework skill, and the card modal shows the steps.

**Architecture:** A `STEPS` table in `skills/kanban/board.py` (per framework, per size) drives a new `step` command that appends to the scratchpad's `## Steps` section (file lock + atomic rename), and a `steps_missing()` check called from the existing gate, evidence, approval-ship and archive paths. `card_story` exposes the section and the expected names; `web/board.js` renders them. SKILL.md, the four flows and the brief template state the same table in prose.

**Tech Stack:** Python 3 stdlib (single file `board.py`, tests are `board.py selftest`), plain JS (`web/board.js`), Markdown flows.

**Spec:** `docs/superpowers/specs/2026-11-28-framework-steps-design.md` (read all of it, including section 12b, which overrides sections 5.2 gate mapping and section 7 Bash deny).

## Global Constraints

- Python 3 stdlib only, no new dependencies; web UI stays plain JS.
- Run tests with `python3 skills/kanban/board.py selftest`. Never run `board.py serve`; tests use a throwaway repo fixture (`do(...)` in `selftest`, ~L2880).
- Only `small` and `project` sizes exist; no or unknown `Size:` uses the project table.
- Step names lowercase, hyphenated, exactly as in spec section 5.1 (superpowers, speckit, bmad, plain tables). Config `framework: none` or missing means plain.
- `step` errors exit 1 with `ERROR: ...`; messages: `step "<name>" needs "<missing>" first`; `not a step of <framework>; allowed: ...`; `ERROR: cannot ship: missing step "<name>" (<framework>, <size>). Run it, or board.py step <slug> <name> --skip "<why>".`; from gate: `Missing step "<name>" ...`; `red result without systematic-debugging`.
- `--skip "<why>"`: reason at least 15 characters; never for `tests`, `verification`, `finishing-a-development-branch`; copied to `## Decisions` as `my call: skipped <name> — why: <why>`. `--skip-planning "<why>"` only for `Kind: bug` with `Hot fix:` in Notes. `--adopt "<name,...>"` logs earlier steps `ADOPTED`.
- Steps line format: `- <n> <name> — <ISO time> — <note>`; skipped: `- <n> <name> — SKIPPED — <why>`. Latest line per name counts; skipped and adopted satisfy checks.
- Scratchpad without `## Steps`: nothing enforced, one line `WARNING: <slug> has no Steps record; framework steps not enforced for this card.`, exit 0. `verify` and `resume` never count it as a gap. Config `"steps": false` disables checks (user-set, default true).
- `Steps` goes into `KEEP` (~L933) and `STORY_KEYS` (~L1312). `step` resolves the scratchpad in the main checkout via `main_checkout()` (~L267).
- Hook stays advisory for briefs and for the lead running config `tests` (`additionalContext`, never deny); the deny added by spec section 7 is NOT built (12b item 8).
- Autonomous rules beat a skill that asks the user: questions become "my call".
- Never `pkill`/`killall`. Commits end with the attribution lines from the session reminder.

## Review Focus

- Old scratchpad (written by the old SKILL.md template, no `## Steps`) through `gate`, `evidence`, `approval ship`, `archive`, `card_story`: must warn and pass (Task 2, Task 4 tests).
- Archived story in `docs/superpowers/cards/` with no Steps: `card_story` returns empty `steps` and the modal says "Steps not recorded" (Task 4).
- Two `step` calls at once (two roles): both lines survive, no truncated file (Task 1 test with two threads).
- A card with no `Size:`, no `Branch:`, or `framework` missing: uses project/plain table, `step` gives a clear error not a traceback (Tasks 1, 2).
- A `--note` containing `<script>`, `|`, newlines or leading `- `: stored on one line, rendered as text only in the modal (Tasks 1, 4).

---

### Task 1: STEPS table and the `step` command

**Files:**
- Modify: `skills/kanban/board.py` (new `STEPS`, helpers and `step()` near `evidence` ~L1080; dispatch in `run`, next to `evidence` ~L1536; module docstring command list; `selftest` ~L2880)

**Interfaces:**
- Produces:
  - `STEPS: dict[str, list[dict]]` keyed `superpowers|speckit|bmad|none`; each entry `{"name": str, "sizes": ("small","project"), "alt_small": bool}` in spec order. For superpowers, `test-driven-development` is small-only, `subagent-driven-development` project-only; `tests` appears twice (before `requesting-code-review`, after `receiving-code-review`). Include the stage map `STAGE_FIRST = {4: ..., 5: "using-git-worktrees", 6: <build step>, 7: "tests", 8: "verification"}` per framework.
  - `steps_expected(framework: str, size: str) -> list[str]` ordered required names (the second `tests` repeated).
  - `read_steps(text: str) -> list[dict]` parsing `## Steps` into `{"n", "name", "when", "note", "state"}` with `state` in `done|skipped|adopted`.
  - `steps_missing(root: str, slug: str, upto: str | None = None) -> str | None` first required step not satisfied (a name, or None; `upto` stops before that name); returns `"~nosteps"` sentinel when the scratchpad has no `## Steps` heading or config `steps` is false (callers treat it as not enforced). Used by Task 2.
  - `step(root, slug, name, note="", skip="", adopt="", skip_planning="", red=False)` raising `BoardError`; CLI: `board.py step <slug> <name> [--note T] [--skip WHY] [--red] [--adopt a,b] [--skip-planning WHY]`.

- [ ] **Step 1: Write failing selftest cases** (new block in `selftest`, unique slugs, throwaway repo fixture with `framework: superpowers`, a Doing card `Size: project`, a scratchpad that has `## Steps` empty). Assertions, with the spec's exact messages:
  - `do("step","fx","bogus")` is `(1, ...)` containing `not a step of superpowers; allowed:`.
  - `do("step","fx","writing-plans","--note","x")` exit 1 containing `needs "brainstorming" first`.
  - Logging `brainstorming` with a spec file committed (`Spec:` path on the card) exits 0 and the scratchpad has `- 1 brainstorming — `; without the committed spec file exit 1.
  - `--skip "short"` exit 1; `--skip "hot fix, outage, no time to plan"` on `builder-check` exits 0, writes `SKIPPED` line and `my call: skipped builder-check` under `## Decisions`; `--skip` on `tests`, `verification`, `finishing-a-development-branch` exit 1.
  - `tests` with note lacking the config `tests` command, or with a stale sha, exits 1; with `"<cmd> -> 12 passed on <tip sha>"` exits 0. A sha that is an ancestor whose later commits touch only `docs/`, `backlog.md` or the scratchpad is accepted (12b item 6).
  - `--red` writes `RED` into the note; `--adopt "brainstorming,builder-check"` logs two `ADOPTED` lines once (second adopt exits 1).
  - Notes with newline, leading `- ` and `—` land on one line (newlines become spaces).
  - Two `threading.Thread` calls to `step` for different steps (order satisfied) both appear in the file.
  - Same checks for a speckit, bmad and plain fixture: first required step logs; out-of-order refused; unknown name lists allowed names.

- [ ] **Step 2: Run** `python3 skills/kanban/board.py selftest`. Expected: FAIL (unknown command `step`).

- [ ] **Step 3: Implement** `STEPS`, `steps_expected`, `read_steps`, `steps_missing`, `step`. Approach: parse config `framework` and the card's `Size:`; proofs per spec 5.2 and 12b item 4 (committed `Spec:`/`Plan:` file via `git log -- <path>`; `Branch:` exists as `refs/heads/` with worktree path; speckit `specs/NNN-*/spec.md|plan.md|tasks.md` committed; bmad `_bmad-output/` file newer than card start else note; plain `plan` needs `## Plan` text; others non-empty note); `tests`/`verification` note check as 12b item 6 using the same branch-tip logic `evidence` uses (extract a shared `branch_tip_ok(root, branch, sha)` from `evidence`). Write with `fcntl.flock` on a sidecar lock file plus temp file and `os.replace`; create `## Steps` before `## Done` when absent. Add `Steps` handling so `scratchpad_sections` reads it unchanged.

- [ ] **Step 4: Run** `python3 skills/kanban/board.py selftest`. Expected: PASS (all earlier cases too).

- [ ] **Step 5: Commit** `git add skills/kanban/board.py && git commit -m "board.py step: framework step table and log command"`

### Task 2: Enforcement at gate, evidence, approval ship, archive, retro

**Files:**
- Modify: `skills/kanban/board.py` (`run` gate branch ~L1623; `evidence` ~L1080; `approval` ~L2398; `archive` ~L954 and `KEEP` ~L933; `retro` ~L1152; `status` ~L479; `DEFAULTS` ~L77 gets `"steps": True`; config merge)
- Test: `selftest`

**Interfaces:**
- Consumes: `steps_missing`, `read_steps`, `steps_expected` (Task 1).
- Produces: `steps_gate_message(root, slug, board) -> str` (empty when fine) and `red_unresolved(steps: list[dict], tests_text: str) -> bool` (12b item 2: `RED`, `FAIL`, `failed`, `N failed` with N>0, case-insensitive, in `## Tests` or a `tests` step note; unresolved when no `systematic-debugging` line follows it in log order before the next `tests`).

- [ ] **Step 1: Failing tests** (per framework fixture, superpowers, speckit, bmad, plain):
  - all steps logged in order: `do("gate")` output contains `Go on.`, `evidence` exits 0, `approval <slug> ship` exits as before.
  - one middle step missing: `evidence` and `approval ship` exit 1 with `cannot ship: missing step "<name>"`; `gate` mid-way (only early steps logged) exits 0 and prints `next: <name>`; gate exits 1 with `Missing step "<name>"` when a later step is logged over a gap or `## Step` names a later stage (12b item 1).
  - `finishing-a-development-branch` missing: `evidence` passes, `archive` exits 1.
  - red `tests` step (`--red`) and no `systematic-debugging`: `evidence` exit 1 containing `red result without systematic-debugging`; after logging it with a root-cause note and a new green `tests`, exit 0.
  - `evidence --tests` differs from config `tests` or from the latest `tests` step's command: exit 1 `evidence tests command differs from the tests step`.
  - Back-compat: old-template scratchpad (Ledger, no `## Steps`): `gate`, `evidence`, `approval ship`, `archive` exit as before plus one `WARNING: <slug> has no Steps record` line; `verify`/`resume` unchanged; config `"steps": false` skips checks.
  - `retro` with a SKIPPED step not named in the line prints a warning, exit 0. `status` shows `skipped steps: N`. Archive trims to `KEEP` including `Steps`; a slug with an existing `docs/superpowers/cards/<slug>.md` still fails as today (use fresh slugs).

- [ ] **Step 2: Run** selftest. Expected: FAIL on the new cases.

- [ ] **Step 3: Implement** the helpers above and call them: in `gate` after `stop_reason`/`pad_reason`, in `evidence` and `approval(..., "ship")` before they act (exempting `finishing-a-development-branch` in both), in `archive` for `finishing-a-development-branch`. Add `"Steps"` to `KEEP`. `retro` and `status` additions are message-only.

- [ ] **Step 4: Run** selftest. Expected: PASS.

- [ ] **Step 5: Commit** `git commit -am "board.py: refuse gate, ship and archive when a framework step is missing"`

### Task 3: `board.py brief` and hook reminders

**Files:**
- Modify: `skills/kanban/board.py` (`run` dispatch; `hook` ~L899, additive only)
- Test: `selftest`

**Interfaces:**
- Consumes: `STEPS`, `steps_expected` (Task 1).
- Produces: `brief(root, slug, step_name, role=None) -> str` printing the header of spec section 6.1 (Framework, Step, Role, `Invoke first:`, card words verbatim, `When done run: board.py step <slug> <step> --note "<proof>"` for the tests role per section 7, the `Autonomous:` line). `INVOKE: dict[framework][step] -> str` skill or command text (lead-only conduct steps marked `lead only`). CLI `board.py brief <slug> <step> [--role <role>]`; unknown step exit 1.

- [ ] **Step 1: Failing tests:** `do("brief","fx","test-driven-development","--role","implement")` exit 0, output has `Framework: superpowers`, `Invoke first: superpowers:test-driven-development`, the card words; role `tests` output has `board.py step fx tests --note`; `brief fx receiving-code-review` says lead only; unknown step exit 1. Hook: an Agent call with a board-role description and a prompt without `Framework:`/`Invoke first:` returns `additionalContext` containing `board.py brief` and `permissionDecision` is absent (not deny); a Bash call from the lead whose command equals config `tests` returns the reminder (no deny); empty config `tests` returns None; a non-board Agent (`other:`, `intake:`) is untouched; pause deny behaviour unchanged (existing cases).

- [ ] **Step 2: Run** selftest. Expected: FAIL.

- [ ] **Step 3: Implement** `brief` and `INVOKE`, and the two reminder paths in `hook` (reminder only once per call, `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": ...}}`, no `permissionDecision`). Keep the hook's current early returns; add reminders after the deny checks pass.

- [ ] **Step 4: Run** selftest. Expected: PASS.

- [ ] **Step 5: Commit** `git commit -am "board.py brief and advisory hook reminders for framework steps"`

### Task 4: Card modal shows Steps

**Files:**
- Modify: `skills/kanban/board.py` (`STORY_KEYS` ~L1312, `card_story` ~L1369: `fields.framework`, `fields.steps_expected`); `skills/kanban/web/board.js` (`openCard` facts column, before "Done" ~L1081, using `section`, `el`, `mdSection` helpers); `skills/kanban/web/app.css` (Steps block classes)
- Test: `selftest` plus a browser check

**Interfaces:**
- Consumes: `read_steps`, `steps_expected` (Task 1).
- Produces: `card_story(...)["sections"]["steps"]` (raw `## Steps` text, `""` for old cards) and `["fields"]["framework"]`, `["fields"]["steps_expected"]` (list of names).

- [ ] **Step 1: Failing selftest cases:** `card_story` for a Doing card with Steps returns `sections.steps` containing the lines and `fields.steps_expected == steps_expected("superpowers","project")`; an old-template scratchpad returns `steps == ""` and no exception; an archived story file (written by the old `archive`, no Steps) loads; one archived after Task 2 keeps `## Steps` through `KEEP`.

- [ ] **Step 2: Run** selftest. Expected: FAIL (`KeyError`/missing key).

- [ ] **Step 3: Implement** the board.py fields; in `board.js` add `stepsBlock(s, d)` in `openCard`: per expected name a row, done (`[x]` name, time, note as text), pending greyed, first pending labelled "next", skipped struck with reason, adopted labelled; empty `steps` shows "Steps not recorded for this card" with no warning colour. Text through `el`/`textContent` only.

- [ ] **Step 4: Run** selftest. Expected: PASS. Then browser check on a throwaway copy: copy the repo to the scratchpad dir (`cp -R` of `skills/kanban` and a fixture project with three cards: new with a skipped step and a `<script>alert(1)</script>` note, an old-template one, an archived one), start the board server from the copy only through the existing selftest-style invocation approved for tests, NOT from the real checkout and not with the real board; open the page in the browser tool, open each card modal, confirm: the new card lists done/next/skipped rows, the script note appears as plain text, the old and archived cards say "Steps not recorded". If no server can be started safely, render `openCard` against the `card_story` JSON payload with node and a minimal DOM stub and assert the same three outcomes.

- [ ] **Step 5: Commit** `git commit -am "web board: Steps block in the card modal"`

### Task 5: SKILL.md, four flows, brief template, docs, CHANGELOG

**Files:**
- Modify: `skills/kanban/SKILL.md` ("Roles", "Never", Size/step list ~L111, scratchpad template ~L152 adds `## Steps`); `skills/kanban/flows/superpowers.md`, `speckit.md`, `bmad.md`, `plain.md`; `skills/kanban/setup.md` (document `"steps"` key); `CHANGELOG.md`; `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` version to `0.23.0`
- Test: `selftest` (docstring and doc-consistency cases)

**Interfaces:**
- Consumes: step names from Task 1, `board.py brief` from Task 3.

- [ ] **Step 1: Failing doc-consistency test in `selftest`:** for each framework, every name in `steps_expected(fw, size)` for both sizes appears in that flow file and in SKILL.md, the SKILL.md brief template contains `Invoke first:` and `board.py step`, and `plugin.json` version equals the top `## [x.y.z]` heading of `CHANGELOG.md`.

- [ ] **Step 2: Run** selftest. Expected: FAIL.

- [ ] **Step 3: Write the docs.** Each flow: a "Steps" table copied from spec 5.1 (its framework), the instruction "invoke the skill, then `board.py step <slug> <name> --note ...` right after it ran; never log a step you did not run", the skip and `--adopt` rules, and one line per step saying who invokes. SKILL.md: the brief header of spec 6.1 (one canonical copy; flows point to it), lead conduct from 6.2 under "Never" (lead never runs the test command; native mode says so in the note), the `## Steps` heading in the scratchpad template, `board.py brief`/`step` in the command list, evidence/ship/archive refusal behaviour. CHANGELOG `## [0.23.0] - 2026-11-28` under Added/Fixed: step log, refusals, brief, modal, `steps` off switch, reminders; bump versions.

- [ ] **Step 4: Run** selftest. Expected: PASS.

- [ ] **Step 5: Commit** `git add -A && git commit -m "framework steps: SKILL.md, flows, brief template, changelog 0.23.0"`

## Self-review

- Spec coverage: sections 5.1-5.3 (Tasks 1, 2), 6.1-6.3 (Tasks 3, 5), 7 and 12b item 8 (Tasks 1, 3), 8 (Task 4), 9 (Tasks 2, 4), 10 contract (Tasks 1, 2), 11 fixtures (Tasks 1-4), 12b items 1-8 (Tasks 1-3). Status skipped count and retro warning in Task 2.
- Types: `steps_expected`, `read_steps`, `steps_missing`, `step`, `brief`, `INVOKE` named the same where consumed.
- Proportion: bodies left to the implementer; tests carry the spec's exact messages.
