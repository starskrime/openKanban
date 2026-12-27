# /kanban reference

Data only; read when SKILL.md points here. `board.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`.

## Route cells
- `setup`: read `${CLAUDE_PLUGIN_ROOT}/skills/kanban/setup.md` and follow it. That file is not templated, so use these resolved values in it: board.py = `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`; flows are in `${CLAUDE_PLUGIN_ROOT}/skills/kanban/flows/`. Ask first: "Continue here, or open the setup page in your browser?" It is interactive. Stop when it is done (skip step 0).
- `update`: read `${CLAUDE_PLUGIN_ROOT}/skills/kanban/update.md` and follow it. That file is not templated, so use this resolved value in it: board.py = `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`. Stop when done (skip step 0).
- `backlog add <task>`: print one line per card: board running: "Added: <title>. The running board will get to it."; board paused or pausing: "Added: <title>. `/kanban resume` to start." When nothing is in flight (Doing, Ready for review, QA empty) and the board is not RUNNING, ask once with AskUserQuestion "Start <title> now?" (Start / Not now); Start runs `board.py move "<title>" top`, then **Resume** with `--cards 1` and step 2, as the web card Start does; Not now changes nothing. A running board or a card in flight gets no ask. Then stop. If this session was already working the board, go back to exactly where it was; the new card waits its turn at the bottom.

## Intake
The user's words are everything after `backlog add`, as typed. Re-read `backlog.md`, then add at the bottom of `## Backlog`:

```
- **<short title>** (asked YYYY-MM-DD) — user: "<their words, verbatim>". Size: ?. Phase: intake.
```

Several tasks become several cards, each quoting its own part. Commit: `git commit -m "backlog.md: card — <title>" -- backlog.md`.

**Prompt optimizer**: only with `prompt_optimizer: true`, after the verbatim card commit, invoke the `openkanban:optimizer` skill per card in this session (it runs while paused too), then the `openkanban:researcher` skill for the drift check. Inputs: the verbatim words, the card's context, the board's `Goal:` line (the user's Product Goal), the last ~10 `user:` quotes on the board; for an `added follow-up` card (`Follow-up of:` and `Kind:` after `Phase: intake.`) also the shipped story's Card line, Done and Release. Add an indented `  Prompt: <one line>` under the card and commit it with the card; the verbatim quote stays the source of truth. No optimizer, no `Prompt:` line.

## Pick
- `Doing:`, `Ready for review:`, `QA:` → resume at its `Phase` via its Branch, Spec, Plan, Scratchpad links.
- `Next:` → step 3.
- `Release:` (config `release_per: "run"`) → run `board.py release` in its own call, check the tag on origin, then pick again; an error: do what it says.
- `Resume: "<title>" (Phase: <phase>)` → move back (`review`: `board.py move <slug> review`; `qa`: `board.py move <slug> qa`), resume at its Phase, no re-size or isolate; missing worktree: `git worktree add <path> <branch>`.
- Refuses → print `board.py status`, stop.

### Card lead
Dispatch one Agent with the type on the first line of its brief (`subagent_type: openkanban:card`, `openkanban:card-ui` with browser tools on a card marked `UI: yes.`, or `openkanban:reviewer` in `Phase: review`) on the `orchestrator` model (`board.py config` `models.orchestrator.model`), description `card:<slug>: lead`, with the brief `board.py brief <slug>` prints plus the CLAUDE.md rules that apply and the accepted lessons. The agent preloads `openkanban:card-lead` (its Character line, loop and rules), sees no installed skills and has no Skill, Agent, Task or Workflow tool: it reads the skill files the brief lists by path, so add one this card needs with `--skill <plugin:name>` (a design skill on a page, say), and compacts by size. Wait for its report and read nothing else of the card. N cards: one card agent each, in one message. Report says paused: print `board.py status`, stop. The reviewer reports: run `board.py reviewed <slug>` (a hook saved the report word for word; after a large rework a second review starts by setting `Phase: review` on the card). After that, or when a report says phase done: dispatch the agent a new `board.py brief <slug>` names, until ship, Blocked or pause. Died without a report: dispatch a fresh one. Failed with `Autocompact is thrashing`: dispatch a fresh one with `board.py brief <slug> --restart` (stricter context rules); a second thrash on the same card: do what § Limits says for a third stop, with `HOLD: thrashed 2 times in <phase>.`, asking nobody.
- Stuck watch: the hook writes each card's last tool call to `<git common dir>/kanban-heartbeat/<slug>.json`; `board.py watch` reads it as ok, idle (`watch.idle_minutes`, default 10, after the call's timeout), looping (`watch.loop_count`, default 3, identical commands) or over SLE, and the web board shows last activity and a stuck badge. Third stuck verdict: `TaskStop` the agent, then do what § Limits says for a third stop, with `HOLD: stuck 3 times in <phase>.`.

### Limits
- `limits` in kanban.json: `{"tokens": 20000000, "minutes": 240, "ui_minutes": 5}` per card, over all its agents, reviewers included; cached reads count, a gap in an agent's work counts at most 10 minutes, `0` is no limit. `board.py watch` shows each card's use. The sums are in `<git common dir>/kanban-spend/<slug>/`; only a new card or one that was on HOLD starts at zero, not one back from Blocked or an approval.
- At a limit the hook refuses the calls of every agent whose description names the card (and of a card agent that names none, when one card is in flight), except those that save its work (git, `board.py`, Edit, Write, .md files, not chained with a test run). A reviewer finishes, and a card in `Phase: ship` is not stopped.
- `ui_minutes` stops only the card's looks at the running app (what counts: `card.md` § UI checks); its agent goes on, ships with the unproven part named, and needs no direction from you. A second short sleep in a row is refused too, with the way to wait in one call.
- First stop, your choice: a fresh agent with a narrower Next action; a smaller slice, the rest added with `board.py add --after`; or ship what is proven, with the unproven part named in `## Release`. Second stop: only the last two. Each direction gives half a limit more.
- Third stop: no more agents, and nothing for the user to do. First commit what its worktree still holds uncommitted as `wip(kanban): limit — <title>` (maybe-secret files go in `.git/info/exclude` instead), or the smaller card does not get it. Move the card to the Backlog with `HOLD: stopped at its limit 3 times.` (a stuck or thrashed card: its own HOLD text, word for word) and add what is left as smaller cards with `board.py add`: the first one's words name the stopped card's branch, which its agent starts its own branch from, and the finished work there, which ships with it (nothing else would ship it), so do not give it an `After:` the stopped card. Point every `After:` that names the stopped card to that first one, commit, put it at the top with `board.py move "<title>" top`, go on with `board.py pick` (on a `--cards` run it gives the slot back, once, for a card at its third limit stop, or with the stuck or thrashed HOLD text, so the smaller card starts without the user), and name the stopped card in the run's report. A smaller card taken out for the same cause is not split again: leave it on HOLD, name the cause in the run's report and go on with the other cards.

## Pause now
- Acts on all cards in flight (steps 2 to 6 each).
- A stopped card agent will not come back: note its phase and progress.
- A maybe-secret file: `.git/info/exclude`, named under In flight.
- No branch: commit the draft spec/plan on main.
- Nothing in flight: steps 1 and 7 only.
- Another session may own the card: if `find <worktree> -mmin -10 -type f` lists files, steps 1 and 7 only.

## Resume
- Gaps named: fix the scratchpad from git, commit, `board.py resume --repaired`.
- Worktree gone: re-add from the branch. Ledger gone: restore from the scratchpad.
- Each in-flight card goes to a fresh agent, the one `board.py brief <slug>` names; its scratchpad carries the state.
- The scratchpad stays until ship.
