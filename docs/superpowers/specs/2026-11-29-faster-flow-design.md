# Faster flow, same checks: design

Date 2026-11-29. Size: project. Card: "add 1, 2, 3 and 5 as a card on top" / "at 6 also". Files: `skills/kanban/board.py`, `skills/kanban/SKILL.md`, `skills/kanban/flows/{superpowers,speckit,bmad,plain}.md`. Every line marked "my call" is an assumption the user has not confirmed.

## Intent and why
The report "Why the board got slower" (`docs/superpowers/cards/slowdown-report.md`) found that v0.23.0's enforced steps doubled project time (28 to 57-64 min), moved the small-card median from 14 to 17 min, and grew the selftest from 53 to 71 s. A card runs the tests twice, makes about 11 `backlog.md` commits, and waits for the review and the tests one after the other. This card removes the waiting and the repeated work. It does not remove a check.

## Goals, non-goals, anti-goals
Goals: (1) review and tests run in parallel; (2) tests run once after the rebase and fix wave; (3) the selftest has no fixed waits (about 8 s of 74 s, so expect about 66 s); (5) fewer bookkeeping commits; (6) project tasks reviewed in batches of 2-3.
Non-goals: item 4 (a smaller review model on small cards); cutting git calls in the selftest fixtures (the lead's earlier 30-40 s estimate was wrong; only if the user asks).
Anti-goals, none may happen: any check weakened (the step log, the final review on every card, one fix wave, tests green on the shipped sha); tests run by anyone but the `tests` role; shipping on a sha that was not tested; a resume that loses work.

## Constraints
- Only `tests` runs tests. The lead logs no `tests` entry for a run it did not relay.
- `step`, `evidence`, `approval ship` keep refusing when the latest `tests` or verification note names a sha that is not the branch tip (`branch_tip_ok`, board.py:1637: tip, or an ancestor with only `docs/`/`backlog.md` after it).
- Old step logs stay valid (see "Cards in flight").
- The selftest stays one command with no new dependency; python stdlib only.

## Item 1: review and tests in parallel
Approaches: (a) leave the order and just dispatch both anyway, so the log lies about order; (b) make the pair unordered in the table, so either log order passes; (c) drop one of the two. Chosen (b): both are read-only on the branch, and (c) weakens a check. My call.

New STEPS order (a pair `{A, B}` is unordered; every other step keeps its place):
- superpowers: brainstorming, builder-check, writing-plans, using-git-worktrees, test-driven-development (small) / subagent-driven-development (project), then `{tests, requesting-code-review}`, receiving-code-review, tests (the shipped-sha run), verification-before-completion, finishing-a-development-branch.
- speckit: ..., implement, `{tests, analyze-final}` for project, then `final-review`, verification. My call: `final-review` is the review; `analyze-final` is read-only too, so it joins the pair; `final-review` stays after both.
- bmad: ..., dev, `{tests, code-review}`, verification.
- plain: ..., implement, `{tests, final-review}`, verification.

Mechanics: add a `group` key to `_s` (default none). `_steps_satisfied` treats consecutive entries sharing a group as a set: each member needs a log line after the last step before the group, in any order among themselves; the step after the group needs a line after the latest member. The `step` command's "needs X first" check (board.py:~1747) asks for "the earliest unmet predecessor outside the group". STAGE_FIRST is unchanged (stage 7 starts at `tests`). The superpowers `tests` appears twice, so the first slot is "a tests line after the build step and before `receiving-code-review`"; the second must follow `receiving-code-review`. The tests proof (`on <sha>` equals tip) is unchanged.

Flow text: SKILL.md step 7 and each flow's "7. Review" say: when the build is done, `board.py move <slug> review`, then dispatch the `final_review` role and the `tests` role in one message; both report; handle findings in one fix wave. The card stays in Review while both run; the `tests` role's report is a fact the fix wave may change, which is why item 2 exists. The Steps table row for the superpowers `tests` says "the tests role, in parallel with `requesting-code-review` (card in Review)".

## Item 2: one post-fix test run on the shipped sha
Approaches: (a) keep today's order (tests after fix wave, then rebase, then tests again, a third run); (b) rebase before the fix wave and run tests once after it, on the shipped sha. Chosen (b), as the card says. My call: the rebase step moves from Ship into the end of Review, before the fix wave, so the fixes are made on the sha that ships. If main moves after the fix wave, the lead rebases again and the tests role reruns (the existing refusal forces it). Superpowers still logs two `tests` entries (the parallel run, the post-fix run); the second now also serves as the Ship run, so SKILL.md step 8 and flows/superpowers.md section 8 drop the "rerun on the rebased branch" sentence and keep "log verification on that sha". Plain/speckit/bmad have one `tests` line (in the pair), so their post-fix run is the verification step's own `tests`-proof note; unchanged. The `tests` role is told: the final run is on the rebased tip, after the fix wave.

## Item 3: no fixed waits in the selftest
Waits found (board.py): 6 s pre-commit hook (:6400), 8 x 0.2 s pings (:5430), 0.1 s poll in `wait_setup` (:3544, a poll, keep), the `exec sleep 5` notify (:6133, killed at 0.3 s, free), `time.sleep(30)` child (:5097, killed at once, free), 0.2 s at :191 (inside the git retry; leave). Real savings come from the first two.
- Pings: set SETUP_IDLE to 0.5 as now, then replace the loop with a poll: ping every 0.05 s for 1.0 s measured by `time.monotonic()` (twice the idle limit), assert `worker.is_alive()` after; the proof "pings keep it alive past the idle limit" is kept with a smaller real wait. My call: 1.0 s total, not zero, because the proof is about time.
- Slow hook: the 6 s proves `pause` does not cut a slow commit short. Keep that proof, shorter but real: a hook that sleeps 1.5 s while the pause commit is timed (assert `time.monotonic()` elapsed >= 1.4 s, so the hook ran, and the commit finished: status clean, no `index.lock`). If board.py's git helper has a timeout shorter than 1.5 s on that path, the builder takes the hook length just above that timeout (the old 6 s was chosen to beat the 5 s timeouts at :1122-1295). My call: 1.5 s. Alternative the builder may take if a sleep is unwanted: a hook that waits for a marker file the test creates after it saw the commit start (a poll with a 5 s deadline); equally real, no fixed time.
- Any other `time.sleep` in a test body: replace with `wait_until(cond, deadline)` (poll every 0.02 s, fail at the deadline). My call: one small helper in the selftest.
- Acceptance: record `time ./board.py selftest` wall before (baseline 1:13.9) and after in the card story; the target is about 66 s, not 30-40 s.

## Item 5: fewer bookkeeping commits
Today SKILL.md:84 commits the scratchpad and the card at every step. New rule: commit the card and scratchpad on main only at checkpoints: intake (card written), pick (Doing + Scratchpad link), spec+plan (project), build done, review done, ship. Between them the lead edits the files only on disk. My call: build done = after step 6 and before `move review`; review done = after the fix wave and green tests, before `move qa`.
Why resume stays safe: `pause now` step 5 (SKILL.md:142-164) already commits the scratchpad and card, and `verify` (`gaps`, board.py:466-500) reads git state and refuses until committed, so a clean pause loses nothing. A crash leaves the uncommitted files in the main checkout on disk, and resume reads them as it does today; the worktree's own work is still committed by the builders per task. The step log lines are a file edit, not a commit. `move` and `approval` commits (the board's own) stay, since they change the board. Anti-goal check: a crash between checkpoints loses at most the lead's notes since the last checkpoint if the working tree itself is lost (not a pause or a crash); SKILL.md states "commit before any long wait (a subagent over 10 min, an approval)". My call.

## Item 6: batch review on project cards
Wording only, no new enforcement. In SKILL.md step 6 and flows/superpowers.md section 6, replace "each task gets one review" with: "for a project card, review small related plan tasks in batches of 2-3 with one `review` call (spec and quality together); a large or unrelated task is reviewed alone. At most one fix round per batch, no re-review; the tests role re-runs those tasks' tests. The final whole-branch review stays on every card." Small cards (one implementer) are unchanged. My call: "small related" means tasks that touch the same files or one module and each under about 100 changed lines; the lead decides and writes the grouping in the scratchpad's Decisions.

## Cards in flight with the old step log
Old logs have two `tests` entries with review after the first. They must stay valid, so the unordered pair accepts both orders, including old order tests, review. An old log with a post-fix `tests` plus the Ship rerun (three `tests` lines) also passes, since extra lines are never required to be absent. A log written before this change has no entry after the group boundary that the new code would not accept. Mid-card upgrade: a card that has already logged `requesting-code-review` and now needs a first-slot `tests` still gets it from the pair rules. The enforcement date constant stays 2026-11-28.

## Tests the builder must add (run by the `tests` role)
1. `_steps_satisfied` / `step` fixtures per framework: pair in both orders; only one member logged fails; the step after the pair needs both; old two-tests log with review in the middle passes; superpowers second `tests` needs `receiving-code-review` before it; speckit/bmad/plain pairs.
2. Real starting state: a scratchpad copied from a card made before this change (old log lines, notes with the old wording) run through `step`, `verify` and `evidence`.
3. Header control in each board state is unaffected: still run the board's existing pause/resume/verify tests in running, pausing, paused, idle and empty Doing, plus a paused board whose scratchpad was last committed at a checkpoint.
4. A resume test: edit the scratchpad between checkpoints, `pause now`, `verify` says "Nothing would be lost", resume restores it.
5. The shipped-sha check: a `tests` note on a sha before a rebase is refused at `evidence` and `approval ship`; after the rebase and a new run it passes; one card through the new flow logs a single post-fix run.
6. The shorter hook still proves pause waits; the ping poll still proves the idle limit.

## Left to the builder
The exact helper names, the `group` key shape in `_s`, the hook length chosen above (1.5 s or the marker poll), the exact wording of SKILL.md/flows beyond the quoted sentences, a CHANGELOG entry and version, and whether `analyze-final` joins the speckit pair (my call above: yes).

## Builder check: settled (2026-11-29)
1. my call: the 6 s hook beat an old 5 s default `git()` timeout. That default is gone (now None), and the pause commit uses `timeout=60` (board.py:184, :243). The test now has two parts:
   - a short slow hook (about 1.5 s), proving the commit waits for a slow hook;
   - an instant assertion that the pause commit path passes a timeout of at least 60 s, or none. A regression back to a short timeout is then caught without waiting.
   This saves about 4.5 s, which keeps item 3's target at about 66 s.
2. my call: every reader of the step tables must use the same pair-aware helper, never its own ordered walk. The builder greps all consumers of `STEPS`, `steps_expected`, `STAGE_FIRST` and `_steps_satisfied`:
   - `pane_data` `next_step`
   - the gate message
   - the ship check
   - `evidence`
   - `verify`
   - `/api/card` `steps_expected` and the modal
   - `brief`
   Each gets a selftest case with the pair logged in both orders.
