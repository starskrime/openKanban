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
Dispatch one Agent with the type on the first line of its brief (`subagent_type: openkanban:card`, or `openkanban:reviewer` in `Phase: review`) on the `orchestrator` model (`board.py config` `models.orchestrator.model`), description `card:<slug>: lead`, with the brief `board.py brief <slug>` prints plus the CLAUDE.md rules that apply and the accepted lessons. The agent preloads `openkanban:card-lead` (its Character line, loop and rules), invokes the other role skills itself, has no Agent, Task or Workflow tool, and compacts by size. Wait for its report and read nothing else of the card. N cards: one card agent each, in one message. Report says paused: print `board.py status`, stop. The reviewer reports: run `board.py reviewed <slug>` (a hook saved the report word for word; after a large rework a second review starts by setting `Phase: review` on the card). After that, or when a report says phase done: dispatch the agent a new `board.py brief <slug>` names, until ship, Blocked or pause. Died without a report: dispatch a fresh one. Failed with `Autocompact is thrashing`: dispatch a fresh one with `board.py brief <slug> --restart` (stricter context rules); a second thrash on the same card: split it into smaller cards, or move it to Blocked with `Waits on you: split <title>`.
- Stuck watch: the hook writes each card's last tool call to `<git common dir>/kanban-heartbeat/<slug>.json`; `board.py watch` reads it as ok, idle (`watch.idle_minutes`, default 10, after the call's timeout), looping (`watch.loop_count`, default 3, identical commands) or over SLE, and the web board shows last activity and a stuck badge.

## Steps 3 to 8
- Accept line: `  Accept: <a>; <b>; <c>` (1-3 checkable items), judged against the board's `Goal:` and `Run goal:` lines when present (`board.py brief` names them).
- Follow-up card: read the `Follow-up of:` story first.
- Isolate: from up-to-date main, `git worktree add -b <branch> .claude/worktrees/<slug> main`; `board.py move` writes the card's `Branch:` from the scratchpad's `## Branch`.
- Done lines: `- [x] <item> — <commit>` / `- [ ] <item>`; a project card's tasks go in with `board.py task <slug> "<name>"` and are ticked with `board.py task <slug> <n> done <commit>`, which the board counts as task k of N.
- `<slug>.json` beside the scratchpad holds the phase, tasks, Accept proofs and last test run; `board.py` writes it, so read it and leave it alone.
- Commit card+scratchpad on main only at: intake, pick, spec+plan, build done (before move review), review done (before move qa), ship, and before any long wait.
- Ship gates: `board.py approval <slug> dependency|migration|ship`.
- `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]`, one `--check` per Accept item; the proof says what you saw when you used it ("tests pass" is refused). No browser for a UI item: say so in the proof and name what you checked instead.
- `board.py retro <slug> --line "<fact>" [--candidate "<lesson>"]` (0-2 candidates; reuse a `board.py lessons` wording).
- Commit the scratchpad on main, then `board.py ship <slug>` in its own call.
- After `Shipped <slug> as vX.Y.Z`: check the merge on main and the card's Shipped entry (ship writes it from the story's `## Release` and pushes main), run `board.py cleanup <branch>` from the main checkout (must print Clean), commit, `board.py notify shipped "<title>" --detail "<version>" --slug <slug>`.
- With `graphify: true`: `graphify update .` after the merge.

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

## Blocked
Write "Waits on <who>: <action>." Examples: a deploy only the user can approve, a credential, a review by someone else. Then `board.py notify blocked "<title>" --detail "<what it waits for>" --slug <slug>` (approval gates already notify as `gate`), and pick the next card.

## Scratchpad template
Make it from this, with a `## Prompt` section after `## Card` when the card has a `Prompt:`. Every heading is filled in; write "none" where there is nothing. Facts come from git and command output, not memory.

```
# Scratchpad: <title>

## Card
<the user's words, verbatim; asked date, Size, spec and plan paths>

## Branch
<branch, or none>

## Worktree
<path, or none>

## Head
<full sha of the branch tip, the WIP commit included, or none>

## Step
<step number and name above; the plan task, e.g. "6 Build, task 3 of 5" (the board rewrites k of N from the ticked `Task <n>` lines in Done)>

## Steps
<only with `steps: true`: framework steps logged by `board.py step`; else none>

## Done
<live checklist: `- [x] <item> — <commit>` finished, `- [ ] <item>` pending>

## In flight
<each stopped card agent: its phase, how far it got, the files it had touched; say if the tip is the WIP commit>

## Next action
<exactly one line: the first thing to do on resume>

## Decisions
<each `my call: <decision> — why: <reason>`, and what was tried and dropped>

## Open findings
<review findings not handled yet, with file:line>

## Tests
<last command run, its result, and the commit it ran on>

## External state
<pushed? released? version or tag; anything else outside the repo>

## Notes
<facts found, with file:line; exact values; limits the user set>

## Release
<version, date, commit range `<first>..<last>`; filled at ship, else "none">

## Ledger
<verbatim copy of .superpowers/sdd/<plan>/progress.md: it is git-ignored (superpowers only; else "none"); last heading, always>
```
