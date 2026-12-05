# Scrum loop: Product Goal, run goal, run review, run retro — design

Card: "Scrum loop: Product Goal, run goal, run review, run retro" (asked 2026-12-05). The user is Product Owner and accountable Scrum Master; a run is the sprint. Out of scope: Daily Scrum, story points, velocity, burndown, calendar timeboxes.

## What the user gets
1. **Goal: line (Product Goal).** The user writes `Goal: <text>` under `Board:` in backlog.md. board.py reads it and never writes it. `board.py status` prints it under the Board line; `board.py brief <slug>` tells the card agent to judge the card against it; the intake drift check (ref § Intake) takes it as an input.
2. **Run goal.** `board.py resume --cards N --goal "<text>"` writes `Run goal: <text>` under the Board line (one commit). `resume --cards N` without `--goal` starts a new run and removes an old Run goal line. The web board's per-card Start keeps it. Route: `/kanban resume <N> <goal words>`.
3. **Run review** (`board.py run-review`, read-only): run start, Product Goal, Run goal, shipped this run (title, version, clause), not shipped and why (in-flight cards with column and Phase; Blocked cards with their "Waits on" text), age alerts, and a proposed Backlog order that changes nothing.
4. **Run retro** (`board.py run-retro`, read-only): adds up the archived Retro blocks of the cards shipped this run (fix waves, blocked waits) plus blocked time from the board history, finds repeated lesson candidates, and offers at most 2 improvements, each as something the user may do (accept a lesson candidate by its id in the Lessons panel or their terminal, or `board.py add "<text>"`). It runs nothing.
5. **Metrics: SLE and work item age.** `board.py metrics` adds a service level expectation line (85th percentile cycle time, all time) and the age of each in-flight card since it entered flight, with `ALERT: past the SLE` when older than it. `--json` gains `sle` and `age`.

## Design
- Run start = the newest commit to backlog.md with subject `backlog.md: board running` or `backlog.md: board runs N cards` (both written by `resume`); none → all history. No new state.
- Shipped this run = per-ship records of `flow_metrics` (returned as `cards`) with `ship >= run start`; title → slug and clause from the Shipped lines (`shipped_entries`).
- Retro numbers parse the `## Retro` block of `docs/superpowers/cards/<slug>.md` (`Fix waves: N`, `Blocked waits: N`, `Lesson candidate:` lines); repeated candidates come from `lessons_data` (count >= 2 and at least one card from this run).
- Proposed order: Backlog cards sharing a word (4+ letters) with Goal/Run goal first, the rest in place, HOLD cards and cards waiting on an unshipped `After:` last. Printed only when it differs from the current order.
- New code lives in `kanban/run.py`; metrics changes in `kanban/metrics.py`; Goal/Run goal reading in `kanban/model.py` (`Board.goal`, `Board.run_goal`); CLI wiring in `cli.py`; USAGE in `base.py`.
- Prose: SKILL.md Route row `resume <N> [<goal>]` and step 9 (run end: run-review and run-retro to the user); ref § Intake inputs and § Steps commands. Role skills keep their rule counts; the security rule is unchanged.

## My calls
- my call: Goal and Run goal are plain intro lines, not part of the `Board:` line — why: board.py owns and rewrites the Board line on every pause/pick; a goal there would be lost when the budget turns it to `pausing`.
- my call: `--goal` goes only with `--cards N` — why: the card says "/kanban resume N with an optional goal"; a run with a budget is the sprint.
- my call: SLE uses all-time p85 and alerts only when the SLE has 5+ cards — why: a 30-day window or n<5 gives a noisy line; `few` already marks small samples.
- my call: no web board change — why: the JSON alone shows nothing; rendering is UI work the card marked "only if cheap".
- my call: run review and run retro are two read-only commands, not files — why: proposals only, nothing changes without the user; the Lead prints them at a run's end.
- my call: a plain `resume` also starts a new run (its "board running" commit) — why: no extra state; a resume after a pause is a new sprint for the user.

## Tests (new selftest group `scrum`, written first)
Goal/Run goal read and written; resume `--goal` writes and a goal-less `--cards` clears; run start from commit subjects; run-review lists shipped/not-shipped and proposes an order without touching backlog.md; run-retro sums retros, caps improvements at 2 and changes nothing; metrics SLE/age/alert in text and JSON.
