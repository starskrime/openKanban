# Parallel cards: design

Card: "also i want to have ability to setup count of parallel running tickets and we need to have all that ecosystem to make sure it is really isolated and does not affect each other". Research: docs/superpowers/specs/2026-11-29-parallel-cards-research.md. B = skills/kanban/board.py. Line numbers are from the research and may drift; read the code before editing.

## Intent and why
Today the board holds one in-flight card (WIP 1 across Doing, Ready for Review and QA). The user wants a setting for how many cards run at once, and wants them truly isolated: one card must not corrupt, block or mis-version another. The hard part is not the count. It is the shared state on main (backlog.md, CHANGELOG.md, plugin.json, the lead claim, the Board: line) that today is safe only because there is one writer.

## Goals
- A `parallel` setting (default 1, max 4), set in kanban.json and on the setup/Configuration page.
- With N=2, two cards build at once in separate worktrees and branches, and both ship cleanly, one at a time, with distinct versions and no lost backlog.md update.
- Pause, pause now, verify and resume work with N cards.
- Status, pane_data, the web board and the band show every in-flight card.

## Non-goals
- More than 4 cards (my call: hard cap 4; the cap is one constant).
- Parallel tasks inside one card. A card's own flow, steps and subagent order stay as today.
- Changing how a single card flows (picks, steps, reviews, approval, archive).

## Anti-goals (each needs a test)
- N=1 behaving differently from today (same output text, same refusals, same files).
- A lost backlog.md update (two read-modify-write cycles interleaving).
- Two cards claiming the same version.
- A card shipped on an untested sha (it must be rebased on the latest main and retested inside the ship lock).
- One card's pause, failure or Blocked stopping or corrupting another.
- A subagent's work landing in the wrong card (wrong worktree, branch, scratchpad or commit).

## Constraints
- Python stdlib only (flock via `fcntl`). No new dependencies.
- Web: CSP stays as is; all dynamic text via textContent, never innerHTML.
- The `Board:` line in backlog.md is written only by board.py, never by hand.
- Only the tests role runs tests. The builder writes tests; the tests role runs them. Every subagent brief names the Superpowers skill to invoke.

## Approaches
A. Per-card sessions: each card gets its own Claude session and lead.
B. One lead dispatching subagents for N cards.

My call: B. The whole framework (hook, gate, lead claim, pause, Board: line, the lead's loop in SKILL.md) assumes one lead session that dispatches subagents. A makes N leads race on the board and needs cross-session coordination, a second UI, and a way for the human to watch N terminals. B keeps one conversation, one pause switch and one place to read status. The cost is that the lead must interleave cards and tell the hook which card each subagent works on (see Claims). The board lock still protects against two board.py processes (lead plus hook plus web server), so A stays possible later.

## The design

### 1. The setting
- B:80-87 DEFAULTS gets `"parallel": 1`. check_setup (B:3272) validates an int in 1..4, rejects others with the existing error style, and copies it into the config dict like `prompt_optimizer`. load_config merges over DEFAULTS, so old files read 1.
- web/setup.html and web/setup.js get a number field (the Configuration page uses the same page via /api/config). Text via textContent.
- `Board.limit` returns the configured N. The existing selftest that asserts config equals DEFAULTS is updated.
- my call: changing N while cards are in flight is allowed. Raising takes effect at the next pick. Lowering below the current count means no new picks until the count falls; nothing is stopped or refused for existing cards (the S2 refusal in section 5 only guards `move`).

### 2. The board lock
- File: `<git common dir>/kanban-board.lock` (common dir, so every worktree and main share it). `flock(LOCK_EX)`.
- Scope: one critical section = read backlog.md, change it, write_atomic, commit (including git_retry). The lock covers the whole cycle, not just the write, or two cycles still lose an update.
- Commands that take it: every Board mutation: move, pick, pause, pause now, resume, approval, archive, Board.set, set Blocked, the lead's Board: line writer, and `save_board` callers. Read-only commands (status, pane_data, gate) do not take it.
- Timeout: my call: wait up to 60 s polling `LOCK_NB` every 0.1 s, then raise BoardError "board lock busy (held by <pid>)". Never wait forever. The holder writes its pid into the lock file for the message.
- Re-entrancy: a thread-local depth counter so a mutator calling another mutator does not deadlock.
- git_retry (B:179-190) waits longer on index.lock (my call: 20 tries x 0.25 s). Per-worktree indexes are separate; only main's index is shared, and the board lock already serializes writes to it.
- The existing per-slug step lock (B:1706-1718) is unchanged.
- Locks are released by process exit, so a crashed process never leaves a stale lock.

### 3. Per-card lead claims and how the hook and gate find the card
- The single `.claude/kanban-lead` file becomes a directory `.claude/kanban-lead.d/<slug>`, each holding `{card, session}`. my call: when N=1 and a legacy file exists, read it as a claim for the first card, and delete it on the first write.
- write_lead and drop_lead take a slug. The hook (B:964-1000) writes the claim when the lead starts a card (B:990-991, B:2505-2507).
- Card identity of a call, in order: (1) the call's `cwd` is under `.claude/worktrees/<slug>`; (2) the description starts with `card:<slug>`; (3) the call is from the main checkout with no prefix.
- The main-checkout case: a call with no card identity is allowed only if its description is `other:` or `intake:` (today's rule), or if exactly one card is in flight (so N=1 stays as today). With 2 or more in flight and no identity, the hook denies with a message naming the `card:<slug>:` prefix. my call.
- lead_reason checks the claim for the identified card: the session must match that card's claim. A subagent for card A never passes under card B's claim.
- `gate` takes an optional slug: `gate <slug>`. Without it and with N=1 it behaves as today; with several in flight and no slug it reports every card's reason.
- pad_reason (B:423) is checked for the identified card, not only the first.
- Step briefs (B:1587) carry the slug, worktree path, branch and the `card:<slug>:` prefix so the lead can paste them.

### 4. Pick up to N
- `pick` loops: while `len(inflight) < N` and Backlog has a card, move the head to Doing. It prints each pick. At N=1 the output is identical to today. If full, it prints the in-flight cards and returns, as it does now for one.
- The whole pick (read, move, commit) is one board-lock section so two picks cannot take the same card.
- "Next:" lists the Backlog head only. my call: `pick` never picks a card whose scratchpad says Blocked.

### 5. The S2 refusal only above N
- move_inflight (B:1023-1038) and the gate warning (B:2429) refuse and warn only when `len(inflight) > N` (the board was edited by hand or N was lowered). Message text for N=1 stays "more than one card in flight". Below that, any in-flight card can be moved by slug.

### 6. The ship lock
- File: `<git common dir>/kanban-ship.lock`, `flock`, no timeout shorter than a ship: my call: wait up to 30 min, then fail with the holder's card in the message.
- Covers, in order: take lock, rebase the card branch on the latest main, rerun the tests (via the tests role), compute the version, write the CHANGELOG section, merge into main, run scripts/release.sh, archive the card, release lock.
- Releases on failure: the lock is a flock held by the ship process, so any exit (error, signal, crash) frees it. On failure the card goes to Blocked with the reason in its scratchpad; main is left at the last good commit (the merge is fast-forward only after the tests pass; if release.sh fails after the merge the board.py ship command resets nothing on main and reports the half-done state, my call, because a force reset is more dangerous than a human fix). Other cards are not touched.
- A card whose rebase moved main must rerun tests even if they passed before. This is what prevents shipping an untested sha.

### 7. The version computed at ship
- Inside the ship lock: read the latest `v*` tag (by version sort) and a kind from the card: `feat` gives minor, `fix` gives patch (my call: `kind` is a field in the scratchpad Card section, default `feat`, set at pick from the backlog prefix if present). Next version = bump of the latest tag.
- The CHANGELOG `[X.Y.Z]` section is written at ship, after the rebase, from the card's own notes (my call: the card keeps its entry in the scratchpad `Release` section; nothing edits CHANGELOG.md on the card branch, so two branches never conflict there).
- scripts/release.sh is unchanged: it gets the version as an argument, requires clean main and a CHANGELOG section, runs the full selftest, bumps plugin.json, tags and pushes. Because only one ship runs at a time, versions are distinct and in order.
- Cards never write a version before ship. SKILL.md and flows lose "plan v0.X.0 at pick".

### 8. Pause, pause now, verify, resume
- `pause`: sets `Board: pausing after in-flight cards: A, B`. my call: the state is a list. It ends when no in-flight card remains (stop_reason B:419 compares the set, not one title). Cards finish their own flow; no new pick.
- `pause now`: stops every card at its next safe point (the hook denies every card's calls through stop_reason). All cards' scratchpads get a checkpoint.
- `verify`: checks each in-flight card (claim exists, worktree exists, branch matches, scratchpad readable) and reports per card.
- `resume`: resumes all paused cards; with `resume <slug>` only that card (my call). The Board: line names all paused cards. The writer stays board.py; the parser (B:377) accepts the old single-title form.
- One card Blocked or failing: only that card's claim stops; the others keep their claims and the pause state is untouched.

### 9. Status, pane_data, web board, band
- status prints "In flight: n/N", then one line per card (title, column, worktree, last checkpoint). The WARNING line only when n > N.
- pane_data (B:726-752) keeps `doing` (first card) and `column`/`col` for old consumers, and adds `cards`: a list of `{title, slug, column, ...}` (the same fields as `doing`).
- Web board: renderNow in web/board.js (:213, 274-276, 315, 386-389, 1010) draws one tile per in-flight card per column. Empty Doing shows nothing as today. All text via textContent. /api/start refuses only when the count is at N (message "use Resume" if paused cards exist).
- Band (hooks/register.tsx:106, 134-135, 227-235): "D{n}" with n the in-flight count, one line per card, "Nothing in Doing" at 0.
- Test every state from the lessons: running, pausing, paused, idle, empty Doing, for N=1 and N=2, for the header control.

### 10. Metrics
- notify (B:3125-3200) and metrics (B:2541-2760) key by title/events. The builder checks every event carries the slug and adds it where missing. Per-card cycle time is unchanged; add a `parallel` field on pick events (count in flight at that moment) so wait time can be told from work time. my call.

### 11. SKILL.md and flows
- SKILL.md :23, :70-77, :149 and flows/superpowers.md: "WIP limit N (setting `parallel`, default 1)", and the lead's loop: pick up to N; for each in-flight card advance one step, always dispatching with the `card:<slug>:` prefix and the card's worktree; ship one card at a time under the ship lock; after each ship, rebase the others.
- README: one paragraph and the setting. Text for N=1 stays valid.

## How today's boards and stories keep working
- Default N=1: the same pick, refusal text, status text ("In flight: 1/1"), `doing` key and Board: line form. The legacy lead file is read.
- A board with one card and N>1 works: the same path with a list of one.
- Existing selftests stay unchanged except the assertions the setting or wording touches (config defaults, status line).
- A backlog.md with an old `Board: pausing ... after "X"` line parses.

## Tests the builder must add (the tests role runs them)
- Setting: default 1, 1..4 accepted, 0 and 5 and a string rejected, old file reads 1, the page saves it.
- Real concurrency, board lock: two processes (multiprocessing, not threads) each do 20 moves/sets on different cards through board.py in a temp git repo; afterward every change is present and backlog.md parses (no lost update); a held lock times out with the BoardError.
- Real concurrency, ship lock: two ship runs started together in a temp repo with a fake tests command and a fake release; they run one after the other (timestamps do not overlap), versions are distinct and ascending, and a ship that fails frees the lock for the second.
- Pick up to N, no pick above N, S2 refusal only above N, N=1 identical.
- Claims: per-card hook allow/deny by cwd, by prefix, no identity with 1 vs 2 cards; the legacy file.
- Pause, pause now, verify, resume with 2 cards, Blocked on one, in every board state (running, pausing, paused, idle, empty Doing).
- pane_data keeps `doing` and adds `cards`; web tile count; band text.
- The real starting state: run against a copy of this repo's own backlog.md, scratchpads and legacy lead file, not only a clean fixture.

## Left to the builder
- Exact file names and helper placement; the lock helper shape.
- The ship command's name and flags (a `ship <slug>` in board.py is my suggestion).
- How the half-failed release is reported.
- Wording of messages that are not asserted by old tests.
- Per-card env/ports for project tests that use fixed ports (board.py itself uses port 0): pass `KANBAN_CARD` and a port base in the step brief; no code change otherwise.
- graphify: `graphify update .` runs on main only, under the board lock if scripted; worktrees query read-only.
- Task order for the plan (suggested: setting, board lock, claims and hook, pick and S2, ship lock and version, pause, UI, docs, tests).

## Builder check: settled (2026-11-29)
1. my call: ship holds the board lock for its whole window: merge, version/CHANGELOG commit and release.sh. While it does, other cards' *mutating* board.py calls wait on the lock (blocking, up to the ship-lock timeout) and print `waiting: <title> is shipping`. Read-only commands (status, json, gate, pick) never take it. Subagents working in worktrees are unaffected. Why: release.sh needs a clean main tree, and a short wait on bookkeeping is cheaper than a second release path.
2. my call: one global lock order, **ship → board → step** (per-slug), never the reverse. Every function that takes more than one takes them in that order. A selftest asserts it by taking them from two threads.
3. my call: no new `kind` field. The bump comes from the card's existing `Kind:` and its branch prefix: `fix/` or `Kind: bug` → patch; `feat/` or anything else → minor. There is no major bump (the user does that by hand). The CHANGELOG section heading uses Fixed or Added from the same kind.
4. my call: dispatch calls (Agent, SendMessage, Workflow) identify the card only by the `card:<slug>` description prefix. Bash also accepts a cwd inside `.claude/worktrees/<slug>` when the hook payload carries a cwd. With one card in flight no prefix is needed, as today. With 2 or more, a dispatch without a prefix is denied with the message `name the card: card:<slug> …`.
5. my call: on a rebase conflict or a red retest inside ship, ship runs `git rebase --abort` (conflict only), releases both locks, and moves the card back to Doing as a finding, not Blocked. The lead fixes it like any finding. It goes to Blocked only for something only the user can do.
6. my call: a hand edit of backlog.md during a move is out of scope. backlog.md stays user-editable as today, and the lock protects board.py's own writes.
