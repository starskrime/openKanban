# Faster flow, same checks: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Review and tests run in parallel, tests run once on the shipped sha, the selftest has no fixed waits, bookkeeping commits drop to checkpoints, and project tasks are reviewed in batches, with no check weakened.

**Architecture:** A `group` key on step-table entries makes consecutive same-group steps an unordered set; one pair-aware helper (`_steps_satisfied`) is the only reader of the table. Items 2, 5 and 6 are flow wording in `SKILL.md` and `flows/*.md` plus tests that pin the board behavior they rely on. Item 3 swaps fixed sleeps in the selftest for polls and a shorter real hook.

**Tech Stack:** Python 3 stdlib (`skills/kanban/board.py`, selftest inside it), Markdown flow files, `skills/kanban/web/board.js` (read only).

**Spec:** `docs/superpowers/specs/2026-11-29-faster-flow-design.md` (read all of it, including "Builder check: settled").

## Global Constraints

- Only the `tests` role runs tests; the lead logs no `tests` entry for a run it did not relay. Every subagent brief names the Superpowers skill to invoke (`superpowers:test-driven-development` for code tasks) and sends every test run to the `tests` role.
- Test command: `python3 skills/kanban/board.py selftest` ends `board.py: selftest passed`. Also `node --check skills/kanban/web/*.js`, `claude plugin validate .`, `claude plugin test .`.
- `step`, `evidence`, `approval ship` keep refusing when the latest `tests` or verification note names a sha that is not the branch tip (`branch_tip_ok`, board.py:1637).
- Old step logs stay valid; `STEPS_ENFORCED_AFTER` stays `"2026-11-28"`.
- Selftest stays one command, python stdlib only, no new dependency.
- Anti-goals: no check weakened (step log, final review on every card, one fix wave, tests green on the shipped sha); shipping on an untested sha; a resume that loses work.
- Every task commits on its worktree branch; the `backlog.md`/scratchpad commits follow Item 5 once it lands.

## Review Focus

- Board states: header pause/resume/verify behave the same in running, pausing, paused, idle and empty Doing (Task Item 5 re-runs them, plus a paused board whose scratchpad was last committed at a checkpoint).
- Real starting state: a scratchpad copied from a pre-change card (old log lines, old wording, three `tests` lines) passes `step`, `verify`, `evidence` (Task Item 1a).
- A pair with only one member logged must not unlock the step after it, in `pane_data` `next_step`, the gate message, `verify`, `evidence`, `/api/card` and `brief` (Task Item 1a).
- A `tests` note on a sha from before a rebase must be refused at `evidence` and `approval ship` (Task Item 2).
- A crash or `pause now` between checkpoints must not lose scratchpad edits (Task Item 5).

---

### Task Item 1a: Unordered review/tests pair in the step engine

**Files:**
- Modify: `skills/kanban/board.py` (`_s` :1321, `STEPS` :1326-1345, `_steps_satisfied` :1387, consumers :739, :1437, :1489-1500, :1553, :1762-1830, :2135, `brief` :686, and the `evidence`/`verify`/ship checks found by grep)
- Test: selftest in `skills/kanban/board.py` (near :5790 and :5828)

**Interfaces:**
- Produces: `_s(name, sizes=_BOTH, proof="none", planning=False, alt_small=False, group=None)` adds `"group": group` to the entry. `steps_groups(framework: str, size: str) -> list[str | None]`, parallel to `steps_expected`. `_steps_satisfied(expected: list[str], entries: list[dict], groups: list[str | None] | None = None) -> list[bool]`; with `groups=None` it behaves exactly as today. `steps_next(expected, groups, entries) -> str`: the earliest unmet step not in the group of the step being asked about; every reader below calls it or `_steps_satisfied`, never its own ordered walk.
- New order (group id `"review"`): superpowers `... subagent-driven-development / test-driven-development, {tests, requesting-code-review}, receiving-code-review, tests, verification-before-completion, finishing-a-development-branch`; speckit `implement, {tests, analyze-final} (analyze-final project only), final-review, verification`; bmad `dev, {tests, code-review}, verification`; plain `implement, {tests, final-review}, verification`.
- Rule: members of a group each need a line after the last step before the group, in any order; the step after the group needs a line after the latest member. The second superpowers `tests` needs `receiving-code-review` logged before it. STAGE_FIRST unchanged.

- [ ] **Step 1: Write the failing tests** in the selftest (name `selftest_pairs`, called from `selftest()`), exact asserts:

```python
ex, gr = ["x", "tests", "rev", "y"], [None, "g", "g", None]
sat = lambda names: _steps_satisfied(ex, [{"name": n} for n in names], gr)
assert sat(["x", "tests", "rev", "y"]) == [True] * 4
assert sat(["x", "rev", "tests", "y"]) == [True] * 4          # both orders
assert sat(["x", "tests"]) == [True, True, False, False]       # one member: pair and next step unmet
assert sat(["x", "rev", "y"]) == [True, False, True, False] or sat(["x", "rev", "y"])[3] is False
assert sat(["x", "tests", "rev"])[3] is False                  # next step still needs its own line
# superpowers, project: old two-tests log with review in the middle, and the three-tests log, stay valid
sp = steps_expected("superpowers", "project")
assert sp[6:10] == ["tests", "requesting-code-review", "receiving-code-review", "tests"]
gsp = steps_groups("superpowers", "project")
assert gsp[6] == gsp[7] == "review" and gsp[8] is None and gsp[9] is None
old = ["brainstorming", "builder-check", "writing-plans", "using-git-worktrees", "subagent-driven-development",
       "tests", "requesting-code-review", "receiving-code-review", "tests", "verification-before-completion"]
assert all(_steps_satisfied(sp, [{"name": n} for n in old], gsp)[:10])
assert all(_steps_satisfied(sp, [{"name": n} for n in old[:5] + ["requesting-code-review", "tests"] + old[7:]], gsp)[:10])
assert _steps_satisfied(sp, [{"name": n} for n in old[:8] + ["tests"] * 0], gsp)[9] is False  # second tests needs a line after receiving
assert steps_groups("speckit", "project")[steps_expected("speckit", "project").index("analyze-final")] == "review"
assert steps_groups("speckit", "small") == [None, None, None, "review", None, None][:len(steps_expected("speckit", "small"))] or \
    steps_groups("speckit", "small").count("review") == 2
assert steps_groups("bmad", "small").count("review") == 2 and steps_groups("none", "small").count("review") == 2
```

(Adjust the two speckit-small asserts to the final list; the fixed fact is that `tests` and `final-review` share the group and `analyze-final` is project-only.)

Then per consumer (`pane_data` `next_step`, the gate message from the :1489 helper, the ship check :1280, `evidence`, `verify`, `/api/card` `steps_expected` plus `brief`), a fixture in each of the four frameworks that logs the pair in both orders and asserts the consumer reports the step after the pair as next, and with one member logged reports the missing member (`'Missing step "<member>"'`). Also `step <slug> tests` with only `requesting-code-review` logged succeeds, and `step <slug> receiving-code-review` before either member is refused with `needs "tests" first` or `needs "requesting-code-review" first` (the earliest unmet member).

- [ ] **Step 2: Run** `python3 skills/kanban/board.py selftest` via the `tests` role. Expected: FAIL (`steps_groups` not defined).
- [ ] **Step 3: Implement** the interfaces above. Grep all consumers of `STEPS`, `steps_expected`, `STAGE_FIRST`, `_steps_satisfied` (list at spec "Builder check" item 2) and move each onto the pair-aware helpers; the `step` command's "needs X first" check (:1810-1816) asks for the earliest unmet predecessor outside the step's own group.
- [ ] **Step 4: Real starting state test:** copy a scratchpad from `docs/superpowers/cards/*.md` of a card shipped before this change (old log, old wording) into a fixture and run `step`, `verify`, `evidence` against it; assert exit 0 and no "Missing step" line.
- [ ] **Step 5: Run** the selftest via the `tests` role; Expected `board.py: selftest passed`. Commit `feat: unordered review/tests pair`.

### Task Item 1b: Parallel dispatch wording

**Files:**
- Modify: `skills/kanban/SKILL.md` (step 7, :129), `skills/kanban/flows/superpowers.md` (section 7 and the Steps table row for `tests`), `flows/speckit.md`, `flows/bmad.md`, `flows/plain.md` ("7. Review")

**Interfaces:**
- Consumes: the pair order from Task Item 1a.

- [ ] **Step 1: Failing check:** add to the selftest a read of the five files asserting each contains `in one message` and the superpowers table row contains `in parallel with `requesting-code-review` (card in Review)`.
- [ ] **Step 2: Run** the selftest via the `tests` role. Expected FAIL.
- [ ] **Step 3: Write the wording:** "when the build is done, `board.py move <slug> review`, then dispatch the `final_review` role and the `tests` role in one message; both report; handle findings in one fix wave. The card stays in Review while both run." Plain/speckit/bmad name their own review step in the pair (speckit: `final-review` stays after `{tests, analyze-final}`).
- [ ] **Step 4: Run** the selftest via the `tests` role; Expected `board.py: selftest passed`. Commit `docs: dispatch review and tests together`.

### Task Item 2: One post-fix test run on the shipped sha

**Files:**
- Modify: `skills/kanban/SKILL.md` (step 7 :129, step 8 :131), `skills/kanban/flows/superpowers.md` (sections 7 and 8, :43), `flows/plain.md:25`, `flows/speckit.md:27`, `flows/bmad.md:27`
- Test: selftest in `board.py`

**Interfaces:**
- Consumes: Task Item 1a pair order. No board.py behavior changes; `branch_tip_ok` already enforces the sha.

- [ ] **Step 1: Write the failing tests** (fixture: superpowers project card, worktree, branch `feat/x`):

```python
sha_old = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
# step tests --note "<cmd> -> ok on <sha_old>" succeeds on the tip
git(wt, "commit", "--allow-empty", "-qm", "rebased"); sha_new = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
code, out = cap(["evidence", slug, "--tests", cmd, "--result", "ok"], d); assert code != 0 and "not the branch tip" in out
code, out = cap(["approval", slug, "ship"], d); assert code != 0 and "not the branch tip" in out
code, out = cap(["step", slug, "tests", "--note", "%s -> ok on %s" % (cmd, sha_new)], d); assert code == 0, out
code, out = cap(["evidence", slug, "--tests", cmd, "--result", "ok"], d); assert code == 0, out
assert [e["name"] for e in read_steps(read(sp))].count("tests") == 2   # parallel run + one post-fix run
for f in ("SKILL.md", "flows/superpowers.md"):
    assert "rerun on the rebased branch" not in read(os.path.join(skill_dir, f)) and "Rebase the branch onto main" in read(os.path.join(skill_dir, f))
```

(Use the nearest existing fixture helper, `st_repo("superpowers")` at :5790; an empty commit stands in for the rebase.)

- [ ] **Step 2: Run** via the `tests` role. Expected FAIL on the wording asserts.
- [ ] **Step 3: Move the rebase** into the end of Review, before the fix wave, in SKILL.md and all four flows: "rebase the branch onto main, then dispatch the fix wave on that sha; the `tests` role runs once after the fix wave on the rebased tip and logs `tests ... on <sha>`; if main moves after the fix wave, rebase again and the `tests` role reruns". In SKILL.md step 8 and flows/superpowers.md section 8 drop "the `tests` role reruns the tests on the rebased branch" and keep "log verification on that sha". Tell the `tests` role: the final run is on the rebased tip, after the fix wave.
- [ ] **Step 4: Run** via the `tests` role; Expected `board.py: selftest passed`. Commit `docs: rebase before the fix wave, one post-fix run`.

### Task Item 3: No fixed waits in the selftest

**Files:**
- Modify: `skills/kanban/board.py` (selftest: slow hook :6400, pings :5430, any other `time.sleep` in a test body; new helper `wait_until`)

**Interfaces:**
- Produces: `wait_until(cond: Callable[[], bool], deadline: float, step: float = 0.02) -> None` in the selftest scope; polls `cond` every `step` s and raises `AssertionError("timed out")` at `deadline` seconds. Product code (`wait_setup` :3544 poll, `git_retry` :191) stays.

- [ ] **Step 1: Measure before.** In a clean checkout run `time python3 skills/kanban/board.py selftest` via the `tests` role; record the wall time in the scratchpad (baseline 1:13.9).
- [ ] **Step 2: Write the changed tests first** (replace the old blocks):

```python
# pings: poll for twice the idle limit instead of 8 x 0.2 s
t0 = time.monotonic()
while time.monotonic() - t0 < 1.0:                        # SETUP_IDLE = 0.5
    assert call(srv, tok, "/api/ping", {}) == (200, {"ok": True})
    time.sleep(0.05)
assert worker.is_alive(), "pings every 0.05 s keep the setup server up for 1.0 s"

# slow hook: the pause commit waits for it
write("#!/bin/sh\nsleep 1.5\n", pc_hook); os.chmod(pc_hook, 0o755)
t0 = time.monotonic()
code = run(["pause"], nr)
assert time.monotonic() - t0 >= 1.4 and code == 0, "the hook ran and the commit finished"
assert git(nr, "status", "--porcelain").stdout == "" and not os.path.exists(os.path.join(nr, ".git", "index.lock"))

# instant: the pause commit path passes timeout None or >= 60 (a regression to a short timeout fails here, no wait)
seen, real = [], subprocess.run
subprocess.run = lambda *a, **k: (seen.append((a[0], k.get("timeout"))), real(*a, **k))[1]
try: run(["pause"], nr2)                                   # fresh repo, no hook
finally: subprocess.run = real
commits = [t for c, t in seen if "commit" in c]
assert commits and all(t is None or t >= 60 for t in commits), commits
```

- [ ] **Step 3: Implement** `wait_until` and swap every other `time.sleep` in a test body (not `time.sleep(30)` child at :5097, killed at once) for it.
- [ ] **Step 4: Measure after:** `time python3 skills/kanban/board.py selftest` via the `tests` role; Expected `board.py: selftest passed`, wall about 66 s (target at most baseline minus 6 s; baseline 1:13.9). Record both times in the card story. Commit `test: replace fixed waits with polls`.

### Task Item 5: Fewer bookkeeping commits

**Files:**
- Modify: `skills/kanban/SKILL.md` (:84 and the pause-now section :142-164), flows' step text where a flow says "commit"
- Test: selftest in `board.py`

**Interfaces:**
- Consumes: existing `pause now` step 5 and `verify`/`gaps` (:466-500); no board.py behavior changes.

- [ ] **Step 1: Write the failing tests:**

```python
# resume: edit the scratchpad between checkpoints, pause now, verify, resume
write(read(sp) + "\n- fact between checkpoints\n", sp)                 # uncommitted on disk
code, out = cap(["verify"], d); assert "uncommitted" in out or code != 0   # gaps refuse before the pause commit
code, out = cap(["pause", "now"], d); assert code == 0, out
code, out = cap(["verify"], d); assert "Nothing would be lost" in out, out
assert "fact between checkpoints" in git(d, "show", "HEAD:" + rel_sp).stdout
cap(["resume"], d); assert "fact between checkpoints" in read(sp)
# header control in every board state, on a board whose scratchpad was last committed at a checkpoint
for state in ("running", "pausing", "paused", "idle", "empty-doing"):
    assert board_state_ok(d, state), state    # reuse the existing pause/resume/verify fixtures, one per state
# wording
for f in ("SKILL.md",):
    t = read(os.path.join(skill_dir, f))
    assert "intake" in t and "build done" in t and "commit before any long wait" in t and "at every step and after every subagent report" not in t
```

(`board_state_ok` is not a new helper: loop over the selftest's existing fixtures for each state and assert the same results they assert today; add the checkpoint-committed variant for paused.)

- [ ] **Step 2: Run** via the `tests` role. Expected FAIL on the wording assert.
- [ ] **Step 3: Rewrite SKILL.md:84:** commit the card and scratchpad on main only at checkpoints: intake, pick (Doing + Scratchpad link), spec+plan (project), build done (after step 6, before `move review`), review done (after the fix wave and green tests, before `move qa`), ship; between them edit files on disk only; "commit before any long wait (a subagent over 10 min, an approval)". `move` and `approval` commits stay. Keep Step, Done, Next action current on disk.
- [ ] **Step 4: Run** via the `tests` role; Expected `board.py: selftest passed`. Commit `docs: commit bookkeeping at checkpoints`.

### Task Item 6: Batch review on project cards

**Files:**
- Modify: `skills/kanban/SKILL.md` (step 6, :128), `skills/kanban/flows/superpowers.md` (section 6)

**Interfaces:** none (wording only).

- [ ] **Step 1: Write the failing check:**

```python
for f in ("SKILL.md", "flows/superpowers.md"):
    t = read(os.path.join(skill_dir, f))
    assert "each task gets one review" not in t
    assert "batches of 2-3 with one `review` call (spec and quality together)" in t
    assert "At most one fix round per batch, no re-review" in t and "The final whole-branch review stays on every card" in t
```

- [ ] **Step 2: Run** via the `tests` role. Expected FAIL.
- [ ] **Step 3: Replace** "each task gets one review" with the spec's sentence verbatim ("for a project card, review small related plan tasks in batches of 2-3 with one `review` call (spec and quality together); a large or unrelated task is reviewed alone. At most one fix round per batch, no re-review; the tests role re-runs those tasks' tests. The final whole-branch review stays on every card."), plus: "small related" means tasks that touch the same files or one module, each under about 100 changed lines; the lead writes the grouping in the scratchpad's Decisions. Small cards unchanged.
- [ ] **Step 4: Run** the selftest, `node --check skills/kanban/web/*.js`, `claude plugin validate .`, `claude plugin test .` via the `tests` role; all pass. Add the CHANGELOG entry and version bump. Commit `docs: batch review on project cards`.

---

## Self-Review

- Spec coverage: Items 1, 2, 3, 5, 6 each have a task; "Builder check: settled" 1 is in Item 3 (1.5 s hook plus the instant timeout assert), 2 is in Item 1a; old-log validity and starting-state test in Item 1a Step 4; spec tests 1-6 map to Items 1a, 1a, 5, 5, 2, 3.
- Types: `steps_groups`, `_steps_satisfied(..., groups)`, `steps_next` named the same everywhere.
- Proportion: wording is quoted only where the spec fixes it.
