# Parallel Cards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A `parallel` setting (default 1, max 4) lets N cards run at once, each isolated, shipping one at a time with distinct versions.

**Architecture:** One lead dispatches subagents for N cards (approach B). Shared state on main is guarded by two flocks in the git common dir, taken in the order ship -> board -> step. Cards are identified by a `card:<slug>` description prefix or a worktree cwd. Version and CHANGELOG are written at ship, after rebase and retest.

**Tech Stack:** Python 3 stdlib (`fcntl`, `multiprocessing`), vanilla JS web board, TSX band (hooks/register.tsx).

**Spec:** `docs/superpowers/specs/2026-11-29-parallel-cards-design.md` (its "Builder check: settled" section is binding). File map: `docs/superpowers/specs/2026-11-29-parallel-cards-research.md`. `B` = `skills/kanban/board.py`; line numbers drift, read the code first.

**Review batches:** [2,3] (lock helpers, one module section), [4,5] (claims and hook), [6] alone, [9,10] not batched (different files). Every other task is reviewed alone. Small tasks (each under ~100 changed lines): 1, 3, 6, 9.

## Global Constraints

- Python stdlib only; flock via `fcntl`. No new dependencies.
- `parallel` default 1, max 4 (one constant `MAX_PARALLEL = 4`); N=1 output text, refusals and files identical to today.
- Lock order is ship -> board -> step (per-slug), never reverse.
- Board lock: `<git common dir>/kanban-board.lock`, `LOCK_NB` poll every 0.1 s, 60 s timeout, `BoardError("board lock busy (held by <pid>)")`; thread-local re-entrancy. Ship lock: `<git common dir>/kanban-ship.lock`, wait up to 30 min.
- git_retry: 20 tries x 0.25 s.
- Web: CSP unchanged; dynamic text via textContent, never innerHTML.
- The `Board:` line is written only by board.py. Old `Board: pausing ... after "X"` form must still parse.
- Hook message for a dispatch with 2+ cards and no prefix: `name the card: card:<slug> ...`. Ship waiting message: `waiting: <title> is shipping`.
- Bump: `fix/` branch or `Kind: bug` -> patch; else minor; never major. No `kind` field.
- Only the tests role runs tests. Every subagent brief names the Superpowers skill to invoke (implementer: `superpowers:test-driven-development`; reviewer: `superpowers:requesting-code-review`; tests role: `superpowers:verification-before-completion`).
- Test commands (tests role): `python3 skills/kanban/board.py selftest` (ends `board.py: selftest passed`), `node --check skills/kanban/web/*.js`, `claude plugin validate .`, `claude plugin test .` (hooks/register.test.tsx). Never run `board.py serve`; never pkill/killall.
- Every task keeps the whole selftest green. New selftests are functions `selftest_parallel_*` in B, called from `selftest()` (B:4198).

## Review Focus

- Lower N while 3 cards are in flight: no new pick, nothing stopped, no S2 refusal on `move` (test in Task 6).
- Board states running, pausing, paused, idle, empty Doing, at N=1 and N=2, for the header control and `pause`/`resume` (Tasks 8, 10).
- Real starting state: a copy of this repo's own backlog.md, scratchpads and legacy `.claude/kanban-lead` file, with no `parallel` key in kanban.json (Task 11).
- Ship fails (red retest, rebase conflict, release.sh error) and the second ship still runs; card returns to Doing as a finding (Task 7).
- A subagent call with no identity while 2 cards run, and a card slug that is a prefix of another (`a` vs `a-2`) (Task 5).

---

### Task 1: The `parallel` setting

**Files:**
- Modify: `skills/kanban/board.py` (DEFAULTS B:80-87, `check_setup` B:3272, config dict B:3299-3304, `Board.limit`, selftest config-equals-DEFAULTS at B:4268-4280)
- Modify: `skills/kanban/web/setup.html`, `skills/kanban/web/setup.js`

**Interfaces:**
- Produces: `MAX_PARALLEL = 4`; `Board.limit -> int` (configured N, default 1); `DEFAULTS["parallel"] = 1`.

- [ ] **Step 1: Write failing test `selftest_parallel_setting()`**
```python
assert DEFAULTS["parallel"] == 1 and MAX_PARALLEL == 4
for ok in (1, 2, 4): assert check_setup({**base, "parallel": ok})["parallel"] == ok
for bad in (0, 5, "2", True, 1.5):
    try: check_setup({**base, "parallel": bad}); assert False, bad
    except BoardError: pass
assert load_config(repo_without_key)["parallel"] == 1      # old file reads 1
assert Board(repo_with_parallel_2).limit == 2
```
Also assert the setup.js source contains a `parallel` field and no `innerHTML`.
- [ ] **Step 2:** Tests role runs selftest; expect FAIL (`MAX_PARALLEL` undefined).
- [ ] **Step 3:** Add the constant, the DEFAULTS key, `check_setup` validation (int, not bool, 1..MAX_PARALLEL, existing error style), copy into config like `prompt_optimizer`, `Board.limit` property. Update the config==DEFAULTS selftest.
- [ ] **Step 4:** Add a number field (min 1, max 4) to setup.html/setup.js, saved through `/api/config`; text via textContent.
- [ ] **Step 5:** Tests role runs selftest + `node --check skills/kanban/web/*.js`; expect pass. Commit `feat: parallel setting`.

### Task 2: The board lock

**Files:**
- Modify: `skills/kanban/board.py` (new `board_lock(root)` context manager near `_steps_lock` B:1706; `git_retry` B:178-190; every mutator: `move`, `archive`, pick, pause, resume, approval, `Board.set`, set Blocked, Board:-line writer, `save_board` callers)

**Interfaces:**
- Produces: `board_lock(root, timeout=60.0)` context manager, re-entrant per thread, writes pid into the lock file; read-only commands (status, json, gate, pick's read path) never take it.

- [ ] **Step 1: Write failing tests**
```python
def _race(root, tag, n=20):   # module-level so multiprocessing can import it
    for i in range(n):
        move_card_set_note(root, "card-%s" % tag, "%s-%d" % (tag, i))   # Board.set on its own card
def selftest_parallel_board_lock():
    # temp git repo, backlog with cards a and b
    p1 = multiprocessing.Process(target=_race, args=(root, "a")); p2 = ...(…, "b")
    start both; join both; assert both exitcode == 0
    for tag in "ab": assert "%s-19" % tag in read(backlog) and "a-0" ... all 40 values present as commits or final notes
    Board(root)                       # parses
    assert git log has >= 40 board commits
    # timeout: hold lock in a child process, then
    try: board_lock(root, timeout=0.5).__enter__(); assert False
    except BoardError as e: assert "board lock busy (held by" in str(e)
    # re-entrancy
    with board_lock(root):
        with board_lock(root): pass
```
Use a per-card field each process owns so "no lost update" is checkable: after the race both cards hold their last value (`a-19`, `b-19`) and the commit count is exactly 40 more than before.
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement `board_lock` (flock `LOCK_EX|LOCK_NB` poll). Wrap each mutator's whole read-modify-write-commit cycle, including `git_retry`, in it. Raise `git_retry` to 20 x 0.25 s.
- [ ] **Step 4:** Tests role runs selftest; expect pass; the unlocked version of the race (comment the lock out locally) must lose updates, proving the test bites. Commit `feat: board lock`.

### Task 3: Ship lock primitive and lock order

**Files:**
- Modify: `skills/kanban/board.py` (new `ship_lock(root, timeout=1800)`; `_steps_lock` B:1706 and `board_lock` call a shared `_order_check`)

**Interfaces:**
- Consumes: `board_lock`, `_steps_lock`.
- Produces: `ship_lock(root, timeout=1800.0)` context manager recording the holder's card title for the timeout message; a thread-local list of held lock ranks (ship=0, board=1, step=2); taking a lower rank while a higher one is held raises `BoardError("lock order: ship -> board -> step")`.

- [ ] **Step 1: Write failing test `selftest_parallel_lock_order()`**
```python
def worker(order, results):   # two threads, each takes locks in a different legal subset
    with ship_lock(root): 
        with board_lock(root):
            with _steps_lock(root, "a"): results.append("ok")
t1, t2 = Thread(...), Thread(...); start; join (join timeout 20); assert results == ["ok", "ok"]
# reverse order is refused, not deadlocked
with board_lock(root):
    try: ship_lock(root).__enter__(); assert False
    except BoardError as e: assert "lock order" in str(e)
with _steps_lock(root, "a"):
    try: board_lock(root).__enter__(); assert False
    except BoardError as e: assert "lock order" in str(e)
```
The second thread must wait for the first (assert the two critical sections do not overlap via recorded monotonic timestamps).
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement the two functions and the rank check. Audit existing callers that take step then board (e.g. step logging then board write) and reorder them to ship -> board -> step.
- [ ] **Step 4:** Tests role runs selftest; expect pass. Commit `feat: ship lock and lock order`.

### Task 4: Per-card lead claims

**Files:**
- Modify: `skills/kanban/board.py` (`lead_reason` B:902, `write_lead` B:923, `drop_lead` B:936, hook write B:990-991, prompt write B:2505-2507)

**Interfaces:**
- Produces: `write_lead(root, card, sid)` writes `.claude/kanban-lead.d/<slug>` JSON `{card, session}`; `drop_lead(root, slug=None)` (None drops all); `read_leads(root) -> dict[slug, {card, session}]` which reads a legacy `.claude/kanban-lead` as the claim of the first in-flight card and deletes it on the next `write_lead`; `lead_reason(root, board, call, slug)` checks that card's claim only.

- [ ] **Step 1: Write failing test `selftest_parallel_claims()`**
```python
write_lead(root, "Card A", "s1"); write_lead(root, "Card B", "s2")
assert set(read_leads(root)) == {"card-a", "card-b"}
assert lead_reason(root, board, call_s1, "card-a") is None
assert "claim" in lead_reason(root, board, call_s1, "card-b")      # A's session never passes under B
drop_lead(root, "card-a"); assert set(read_leads(root)) == {"card-b"}
# legacy file
legacy = copy of this repo's real .claude/kanban-lead shape; assert read_leads(root_legacy)[first_slug]["session"] == legacy_session
write_lead(root_legacy, "Card B", "s9"); assert not exists(legacy path)
# N=1 text identical: lead_reason for a single card returns the same string as before
```
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement; keep the N=1 reason strings byte-identical.
- [ ] **Step 4:** Tests role runs selftest; expect pass. Commit `feat: per-card lead claims`.

### Task 5: Card identity in the hook and `gate <slug>`

**Files:**
- Modify: `skills/kanban/board.py` (`hook` B:964-1000, `pad_reason` B:423, `stop_reason` B:415, `gate` B:2425-2434, `step_brief` B:1587)

**Interfaces:**
- Consumes: `read_leads`, `lead_reason(..., slug)`.
- Produces: `card_identity(root, board, call) -> slug | None | "?"`: dispatch calls (Agent, SendMessage, Workflow) use only a `card:<slug>` prefix of the description (exact slug match, so `a` never matches `a-2`); Bash also accepts a cwd inside `.claude/worktrees/<slug>/`; with exactly one card in flight no prefix is needed. `pad_reason(slug=None)` checks that card (None = every card). CLI `gate [<slug>]`: with no slug and several cards it prints every card's reason. `step_brief` output carries slug, worktree path, branch and the `card:<slug>:` prefix.

- [ ] **Step 1: Write failing test `selftest_parallel_hook()`**
```python
# two cards in flight
assert hook(root, agent_call("card:card-a: implement"))   allowed (session s1)
assert hook(root, agent_call("implement"))                denied, "name the card: card:" in reason
assert hook(root, agent_call("other: tidy"))              allowed
assert hook(root, agent_call("card:card-a-2: x"))         resolves to card-a-2, not card-a
assert hook(root, bash_call(cwd=root+"/.claude/worktrees/card-b")) uses card-b's claim
assert hook(root, agent_call("card:card-b: x"), session="s1") denied (A's session under B)
# one card in flight: no prefix needed, same allow/deny text as before
# pausing/paused state for one card denies only that card's calls; the other card is allowed
```
Also assert `gate` with no slug lists both cards' reasons and `gate card-a` only A's; `step_brief` contains `card:card-a:`.
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement. `stop_reason` stays global for `pause now`; per-card Blocked affects only that card's claim.
- [ ] **Step 4:** Tests role runs selftest; expect pass. Commit `feat: card identity in hook and gate`.

### Task 6: Pick up to N and S2 only above N

**Files:**
- Modify: `skills/kanban/board.py` (`pick` B:600, `move_inflight` B:1023-1038, gate WARNING B:2429, `Board.doing_all`)

**Interfaces:**
- Produces: `Board.doing_all` (list of in-flight cards, INFLIGHT order); `Board.doing` stays the first. `pick` loops while `len(inflight) < limit` and Backlog has a pickable head; a card whose scratchpad says Blocked is skipped. The pick is one `board_lock` section. S2 refusal text `more than one card in flight` only when `len(inflight) > limit`.

- [ ] **Step 1: Write failing test `selftest_parallel_pick()`**
```python
# N=1: pick output byte-identical to the stored pre-change text; second pick prints the in-flight card, picks nothing
# N=2, 3 in Backlog: one pick -> 2 in Doing, 1 left; second pick -> prints both in flight, picks nothing
# N=2, one in flight: pick picks exactly one more
# head Blocked in scratchpad: skipped, next card taken
# two processes pick at once with N=2 and 2 cards: each card taken exactly once (no duplicate)
# lower N 3->1 with 3 in flight: pick takes nothing; move(slug) of any of the 3 works only if len<=limit else the S2 text; at N=3 any in-flight card moves by slug
```
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement. Existing S2 selftests (B:3867-3873) keep passing at N=1.
- [ ] **Step 4:** Tests role runs selftest; expect pass. Commit `feat: pick up to N`.

### Task 7: `ship <slug>`: rebase, retest, version, CHANGELOG, release

**Files:**
- Modify: `skills/kanban/board.py` (new `ship(root, slug, tests_cmd=None, release_cmd=None)`, `ship_version(root, slug)`, CLI `ship`; the board lock is waited on with the `waiting: <title> is shipping` message by other mutators)
- Unchanged: `scripts/release.sh`

**Interfaces:**
- Consumes: `ship_lock`, `board_lock`, `archive`, scratchpad `Release` section and `Kind:`.
- Produces: `ship_version(root, slug) -> "X.Y.Z"` (latest `v*` tag by `--sort=-v:refname`; patch for `fix/` or `Kind: bug`, else minor). `ship` holds ship lock, then board lock for the whole window: rebase the branch on main, run the tests command, write the CHANGELOG section (Fixed or Added) from the card's `Release` section, fast-forward merge, run release (default `scripts/release.sh <version>`), archive. Failure: `git rebase --abort` on conflict, locks freed, card moved back to Doing as a finding; half-done release is reported, main not reset.

- [ ] **Step 1: Write failing tests `selftest_parallel_ship()`**
```python
assert ship_version(r, "fix-x") == "0.28.1" and ship_version(r, "feat-y") == "0.29.0"   # latest tag v0.28.0
# two ships, started together in two multiprocessing.Process, fake tests cmd and fake release that each append (start,end) monotonic times and the version to a log
assert intervals do not overlap
assert versions == sorted(versions) and len(set(versions)) == 2
assert both CHANGELOG sections present, plugin tags distinct, backlog.md has both cards archived (no lost update)
# second ship rebases on the first's main: its tests ran on the rebased sha (log records `git rev-parse HEAD` == main tip at merge time)
# failure frees the lock: ship 1 with tests cmd `false` -> card back in Doing with a finding, rc != 0; ship 2 still completes with version 0.29.0 (no version consumed by the failure)
# rebase conflict: ship aborts rebase (no .git/rebase-merge), card in Doing, other ship unaffected
# release fails after merge: message names the half-done state, main HEAD unchanged by ship
# a mutator during ship prints "waiting: <title> is shipping" and finishes after it
```
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement as above; the tests command comes from kanban.json `tests`, overridable by argument for the selftest.
- [ ] **Step 4:** Tests role runs selftest; expect pass. Commit `feat: ship under lock with version at ship`.

### Task 8: Pause, pause now, verify, resume with N cards

**Files:**
- Modify: `skills/kanban/board.py` (Board: parser B:377, `stop_reason` B:415-421, `pause`/`resume` B:568-596, verify command, pause-now checkpoint)

**Interfaces:**
- Produces: `Board.paused_cards -> list[str]` (parsed from `Board: pausing after in-flight cards: A, B`, still accepting `after "X"`); pausing ends when none of the listed cards remains in flight; `pause now` stops every card and checkpoints each scratchpad; `verify` prints one line per card (claim, worktree, branch, scratchpad); `resume` resumes all, `resume <slug>` one.

- [ ] **Step 1: Write failing test `selftest_parallel_pause()`** for each state, at N=1 and N=2:
```python
# idle (no cards, no pause): pause -> "Board: paused"-style text unchanged at N=1; resume says nothing to resume
# running 2 cards: pause -> line lists both; after A leaves Doing still pausing; after B leaves -> stop_reason ends (not paused-forever)
# pausing: second pause is idempotent; resume clears it
# paused (pause now): both cards' calls denied by the hook; both scratchpads have a checkpoint; resume card-a -> only A allowed, line names B
# empty Doing + pausing line: parses, ends at once
# old-form line `Board: pausing ... after "X"` parses to ["X"]
# Blocked on card-a: card-b's claim and the pause state are untouched
# verify: two cards -> two report lines; missing worktree for one -> that line only says so
```
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement; the Board: line is still written only by board.py under the board lock; N=1 text unchanged.
- [ ] **Step 4:** Tests role runs selftest; expect pass. Commit `feat: pause verify resume for N cards`.

### Task 9: Status and pane_data

**Files:**
- Modify: `skills/kanban/board.py` (`status` B:516-566, `pane_data` B:726-752)

**Interfaces:**
- Produces: status line `In flight: n/N`, one line per card (title, column, worktree, last checkpoint); `WARNING: more than one card in flight` only when n > N. `pane_data` keeps `doing`, `column`, `col` (first card) and adds `cards: [{title, slug, column, ...same fields as doing}]` (empty list when none).

- [ ] **Step 1: Write failing test `selftest_parallel_status()`**
```python
# N=1, one card: "In flight: 1/1" (existing asserts B:4076-4094 unchanged); N=2, two cards: "In flight: 2/2" and two card lines, no WARNING
# N=1 with 2 cards (hand edit): WARNING present; N=2 with 3: WARNING present
# empty Doing: pane_data()["cards"] == [] and "doing" falsy as today; one card: cards[0] == doing fields
# running, pausing, paused boards: status shows the pause state and every card
```
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Tests role runs selftest; expect pass. Commit `feat: status and pane_data list every card`.

### Task 10: Web board, `/api/start` and band

**Files:**
- Modify: `skills/kanban/web/board.js` (:213, 274-276, 315, 386-389, 1010), `skills/kanban/board.py` (`/api/start` B:3525-3527), `hooks/register.tsx` (:106, 134-135, 227-235), `hooks/register.test.tsx`

**Interfaces:**
- Consumes: `pane_data()["cards"]`.
- Produces: one tile per in-flight card per column via textContent; `/api/start` refuses only when the count is at N (message mentions Resume when paused cards exist); band shows `D{n}`, one line per card, `Nothing in Doing` at 0.

- [ ] **Step 1: Write failing tests**
In selftest `selftest_parallel_web()` (ephemeral port via the existing helper, never `serve`): `/api/start` with 1 card at N=2 succeeds, at N=1 refuses with today's text; with a paused card the refusal says Resume; the served board.js has no new `innerHTML`; the pane_data JSON carries `cards`. In `hooks/register.test.tsx`: band for 0 cards (`Nothing in Doing`, `D0`), 1 card (`D1`, the same text as before), 2 cards (`D2`, two lines), each in running, pausing, paused, idle.
- [ ] **Step 2:** Tests role runs selftest and `claude plugin test .`; expect FAIL.
- [ ] **Step 3:** Implement the renderNow loop, start check and band.
- [ ] **Step 4:** Tests role runs selftest, `node --check skills/kanban/web/*.js`, `claude plugin validate .`, `claude plugin test .`; expect pass. Commit `feat: web board and band show every card`.

### Task 11: Docs, metrics slug, real-starting-state test

**Files:**
- Modify: `skills/kanban/SKILL.md` (:23, :70-77, :149), `skills/kanban/flows/superpowers.md`, `README.md`, `skills/kanban/board.py` (`notify` B:3125-3200, `metrics` B:2541-2760)

**Interfaces:**
- Produces: every notify/metrics event carries `slug`; pick events carry `parallel` (count in flight then). Docs say "WIP limit N (setting `parallel`, default 1)", the lead's loop (pick up to N, advance each card with the `card:<slug>:` prefix and its worktree, ship one at a time under the ship lock, rebase the others after each ship), and drop "plan v0.X.0 at pick". README gets one paragraph and the setting.

- [ ] **Step 1: Write failing tests `selftest_parallel_real_state()` and `selftest_parallel_events()`**
```python
# copy this repo's own backlog.md, docs/superpowers/scratchpads/, .claude/kanban.json (no parallel key) and any legacy .claude/kanban-lead into a temp git repo
b = Board(copy); assert b.limit == 1; status text and pane_data parse; pick/pause/resume round trip leaves backlog.md parsing
# set parallel 2 in the copy: pick fills 2, status "In flight: 2/2"
# every event written by notify/metrics for a pick, move, ship has a "slug"; pick event has "parallel" == count in flight
# docs: SKILL.md contains "WIP limit N" and not "WIP limit 1: one card across"; no doc line says "plan v0." at pick
```
- [ ] **Step 2:** Tests role runs selftest; expect FAIL.
- [ ] **Step 3:** Add slug/`parallel` to events; edit SKILL.md, flows and README. Step briefs mention `KANBAN_CARD` and a port base for project tests with fixed ports.
- [ ] **Step 4:** Tests role runs the full list (selftest, `node --check`, `claude plugin validate .`, `claude plugin test .`); expect all pass. Commit `docs: parallel cards`.

---

## Self-Review

- Spec coverage: setting (1), board lock (2), lock order and ship lock (3), claims (4), identity/gate/briefs (5), pick/S2 (6), ship/version/CHANGELOG/rollback (7), pause family (8), status/pane (9), web/band (10), metrics/docs/real state (11). Sections 1-11 and the six settled builder checks each map to a task.
- Types: `board_lock`, `ship_lock`, `_steps_lock`, `read_leads`, `write_lead`, `drop_lead`, `lead_reason(..., slug)`, `card_identity`, `Board.limit`, `Board.doing_all`, `Board.paused_cards`, `ship`, `ship_version` are named the same wherever they appear.
- Proportion: one page of steps per task; code blocks are assertions only.
