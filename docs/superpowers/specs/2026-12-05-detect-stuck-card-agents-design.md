# Detect stuck card agents: heartbeat, board.py watch, Lead nudges and restarts — design

Card: "Detect stuck card agents: heartbeat, board.py watch, Lead nudges and restarts" (asked 2026-12-05). Approved by the user on 2026-12-05.

## What the user gets
1. **Heartbeat.** `board.py hook` (PreToolUse on Bash and dispatches) writes `<git common dir>/kanban-heartbeat/<slug>.json` for each call it can tie to an in-flight card: `t` (call time), `until` (t + the call's timeout, 120 s default, 0 for background), `hashes` (the last `loop_count` command hashes). Written with tmp + os.replace; any error is swallowed so a call is never blocked.
2. **`board.py watch [--json]`.** Per in-flight card: Phase, minutes since the last tool call, last commit on its branch, minutes since the scratchpad changed, and one verdict: `ok`, `idle` (no call for `idle_minutes` after the last call's timeout ended), `looping` (the last `loop_count` commands identical), `over SLE` (work item age past the SLE from `flow_metrics`).
3. **Lead rule** (SKILL.md Lead rules, ref § Card lead): while waiting on card agents run `board.py watch` every few minutes; 1st stuck verdict: SendMessage a nudge; 2nd: TaskStop and a fresh card agent from the scratchpad; 3rd: Blocked "Waits on you: stuck in <phase>."
4. **Web board.** The in-flight pane shows "Last activity N min ago" and a `Stuck: <verdict>` badge.
5. **Settings.** kanban.json `watch: {idle_minutes: 10, loop_count: 3}` (defaults in config DEFAULTS, validated by check_setup).

## My calls
- my call: a call belongs to a card by its cwd in `.claude/worktrees/<slug>`, a `.claude/worktrees/<slug>` path in the command, or a `card:<slug>` prefix — why: agents' cwd resets between Bash calls, so cwd alone misses most calls.
- my call: heartbeat only when `.claude/worktrees/<slug>` exists, no board parse — why: the hook runs on every Bash call and must stay cheap.
- my call: "still running" = within the call's timeout — why: PreToolUse sees no end event; the timeout is the upper bound.
- my call: "same failing test 3 times" = the same command 3 times — why: a rerun of a failing test is the same command; no output is seen by PreToolUse.
- my call: only hooked tools count (Bash and dispatches), not Edit/Read — why: the hook matcher is unchanged; a long edit spell can read idle at 10 min, and the Lead's nudge is cheap.

## Tests (new selftest group `watch`, written first)
Each verdict: ok, idle, not idle while a command still runs, looping, over SLE; heartbeat never raises on a bad path; the attribution rules; pane_data carries last_activity and stuck.
